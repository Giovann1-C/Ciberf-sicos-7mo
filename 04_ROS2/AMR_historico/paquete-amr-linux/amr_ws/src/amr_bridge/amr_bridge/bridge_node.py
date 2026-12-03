"""Nodo puente ROS 2 <-> S32K312 por puerto serie.

Suscribe  /cmd_vel (Twist, marco del robot)  -> trama CMD a 50 Hz
Publica   /odom, TF odom->base_footprint, /joint_states, /diagnostics

La lectura serie corre en un hilo que se bloquea en read() hasta que llegan datos,
en lugar de un timer de alta frecuencia (medido en la NUC: 40 % de un nucleo con
el timer de 200 Hz).
"""
import math
import os
import threading

import rclpy
import serial
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry as OdomMsg
from rclpy.node import Node
from sensor_msgs.msg import JointState
from tf2_ros import TransformBroadcaster

from . import protocol
from .odometry import Odometry

try:                                    # puerta CAN del brazo (sudo apt install ros-jazzy-can-msgs)
    from can_msgs.msg import Frame as CanMsg
except ImportError:
    CanMsg = None

WHEEL_JOINTS = ["wheel_fl_joint", "wheel_fr_joint", "wheel_rl_joint", "wheel_rr_joint"]


def clamp(v, lim):
    return max(-lim, min(lim, v))


class Bridge(Node):
    def __init__(self):
        super().__init__("amr_bridge")
        p = self.declare_parameter
        p("port", "/dev/amr_mcu")
        p("baud", 115200)
        p("wheel_radius", 0.0747)
        p("lx", 0.25)               # semi-distancia entre ejes [m] (provisional)
        p("ly", 0.28)               # semi-via [m] (provisional)
        p("max_vx", 0.5)
        p("max_vy", 0.5)
        p("max_wz", 1.0)
        p("cmd_timeout", 0.5)       # sin /cmd_vel por este tiempo -> manda ceros
        p("state_timeout", 0.2)     # sin STATE por este tiempo -> diagnostico en ERROR
        p("odom_frame", "odom")
        p("base_frame", "base_footprint")
        p("publish_tf", True)
        p("joint_states_every", 2)  # publica /joint_states 1 de cada N tramas (50 Hz / 2 = 25 Hz)

        g = lambda n: self.get_parameter(n).value
        self.r = g("wheel_radius")
        self.k = g("lx") + g("ly")
        self.lim = (g("max_vx"), g("max_vy"), g("max_wz"))
        self.cmd_timeout = g("cmd_timeout")
        self.state_timeout = g("state_timeout")
        self.odom_frame, self.base_frame = g("odom_frame"), g("base_frame")
        self.publish_tf = g("publish_tf")
        self.js_every = max(1, int(g("joint_states_every")))

        self.odom = Odometry(self.r, self.k)
        self.parser = protocol.FrameParser()
        self.ser = None
        self.seq = 0
        self.cmd = (0.0, 0.0, 0.0)
        self.cmd_stamp = self.get_clock().now()
        self.last_state = None
        self.last_state_stamp = None
        self.state_count = 0
        self.last_open_try = 0.0
        self.ser_lock = threading.Lock()
        self.stop = threading.Event()
        # covarianzas constantes: se arman una sola vez
        self.pose_cov = [0.0] * 36
        self.twist_cov = [0.0] * 36
        for i, v in ((0, 0.01), (7, 0.01), (14, 1e6), (21, 1e6), (28, 1e6), (35, 0.05)):
            self.pose_cov[i] = v
        for i, v in ((0, 0.005), (7, 0.005), (14, 1e6), (21, 1e6), (28, 1e6), (35, 0.02)):
            self.twist_cov[i] = v

        self.create_subscription(Twist, "cmd_vel", self.on_cmd, 10)
        # Puerta CAN: lo que llega a arm/can_tx sale al bus por la FRDM; lo del bus sale en arm/can_rx
        self.pub_can = None
        if CanMsg is not None:
            self.create_subscription(CanMsg, "arm/can_tx", self.on_can_tx, 50)
            self.pub_can = self.create_publisher(CanMsg, "arm/can_rx", 50)
        else:
            self.get_logger().warning("can_msgs no instalado: puerta CAN desactivada")
        self.can_tx = self.can_rx = 0
        self.pub_odom = self.create_publisher(OdomMsg, "odom", 20)
        self.pub_js = self.create_publisher(JointState, "joint_states", 20)
        self.pub_diag = self.create_publisher(DiagnosticArray, "diagnostics", 5)
        self.tf = TransformBroadcaster(self)

        self.create_timer(0.02, self.tick_tx)     # 50 Hz
        self.create_timer(1.0, self.tick_diag)
        self.rx_thread = threading.Thread(target=self.rx_loop, daemon=True)
        self.rx_thread.start()

    # ---- entrada ----
    def on_cmd(self, m: Twist):
        self.cmd = (clamp(m.linear.x, self.lim[0]),
                    clamp(m.linear.y, self.lim[1]),
                    clamp(m.angular.z, self.lim[2]))
        self.cmd_stamp = self.get_clock().now()

    def on_can_tx(self, m):
        if self.ser is None:
            return
        f = protocol.CanFrame(m.id, m.is_extended, bytes(m.data[:min(m.dlc, 8)]))
        try:
            self.ser.write(protocol.encode_can(f))
            self.can_tx += 1
        except (serial.SerialException, OSError) as e:
            self._drop(e)

    # ---- serie ----
    def _open(self):
        now = self.get_clock().now().nanoseconds * 1e-9
        if now - self.last_open_try < 1.0:
            return False
        self.last_open_try = now
        try:
            self.ser = serial.Serial(self.get_parameter("port").value,
                                     self.get_parameter("baud").value, timeout=0.05,
                                     write_timeout=0.05)
            self.get_logger().info("Puerto %s abierto" % self.ser.port)
            return True
        except (serial.SerialException, OSError) as e:
            self.get_logger().warning("No pude abrir el puerto: %s" % e, throttle_duration_sec=5.0)
            return False

    def _drop(self, why):
        with self.ser_lock:
            if self.ser is None:
                return
            self.get_logger().error("Puerto serie perdido: %s" % why)
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

    def tick_tx(self):
        if self.ser is None and not self._open():
            return
        age = (self.get_clock().now() - self.cmd_stamp).nanoseconds * 1e-9
        vx, vy, wz = self.cmd if age <= self.cmd_timeout else (0.0, 0.0, 0.0)
        frame = protocol.encode_cmd(protocol.Cmd(self.seq, vx, vy, wz))
        self.seq = (self.seq + 1) & 0xFFFF
        try:
            self.ser.write(frame)
        except (serial.SerialException, OSError) as e:
            self._drop(e)

    def rx_loop(self):
        """Hilo de lectura: read() bloquea hasta 50 ms, asi no gasta CPU esperando."""
        empty_reads = 0
        while not self.stop.is_set():
            ser = self.ser
            if ser is None:
                self.stop.wait(0.1)
                continue
            try:
                data = ser.read(max(1, ser.in_waiting))
                empty_reads = 0
            except serial.SerialException as e:
                # pyserial lanza "readiness to read but returned no data" cuando select()
                # despierta y read() sale vacio. Pasa a veces en USB-CDC y en pty sin que
                # el puerto se haya perdido: solo se declara perdido si el dispositivo ya
                # no existe o si se repite sin parar (~1 s).
                empty_reads += 1
                if not os.path.exists(ser.port) or empty_reads > 200:
                    self._drop(e)
                    empty_reads = 0
                else:
                    self.stop.wait(0.005)
                continue
            except (OSError, TypeError) as e:
                self._drop(e)
                continue
            if not data:
                continue
            for msg in self.parser.feed(data):
                if isinstance(msg, protocol.State):
                    self.on_state(msg)
                elif isinstance(msg, protocol.CanFrame) and self.pub_can is not None:
                    out = CanMsg()
                    out.header.stamp = self.get_clock().now().to_msg()
                    out.id = msg.id
                    out.is_extended = msg.extended
                    out.dlc = len(msg.data)
                    out.data = list(msg.data.ljust(8, b"\x00"))
                    self.pub_can.publish(out)
                    self.can_rx += 1

    # ---- salida ----
    def on_state(self, s: protocol.State):
        self.last_state = s
        self.last_state_stamp = self.get_clock().now()
        self.state_count += 1
        self.odom.update(s.t_ms, s.w)
        o = self.odom
        stamp = self.last_state_stamp.to_msg()

        msg = OdomMsg()
        msg.header.stamp = stamp
        msg.header.frame_id = self.odom_frame
        msg.child_frame_id = self.base_frame
        msg.pose.pose.position.x = o.x
        msg.pose.pose.position.y = o.y
        msg.pose.pose.orientation.z = math.sin(o.yaw / 2.0)
        msg.pose.pose.orientation.w = math.cos(o.yaw / 2.0)
        msg.twist.twist.linear.x = o.vx
        msg.twist.twist.linear.y = o.vy
        msg.twist.twist.angular.z = o.wz
        msg.pose.covariance = self.pose_cov
        msg.twist.covariance = self.twist_cov
        self.pub_odom.publish(msg)

        if self.publish_tf:
            t = TransformStamped()
            t.header.stamp = stamp
            t.header.frame_id = self.odom_frame
            t.child_frame_id = self.base_frame
            t.transform.translation.x = o.x
            t.transform.translation.y = o.y
            t.transform.rotation.z = msg.pose.pose.orientation.z
            t.transform.rotation.w = msg.pose.pose.orientation.w
            self.tf.sendTransform(t)

        if self.state_count % self.js_every:
            return
        js = JointState()
        js.header.stamp = stamp
        js.name = WHEEL_JOINTS
        js.position = list(o.wheel_pos)
        js.velocity = [float(x) for x in s.w]
        self.pub_js.publish(js)

    def tick_diag(self):
        st = DiagnosticStatus(name="amr_bridge/mcu", hardware_id="s32k312")
        now = self.get_clock().now()
        if self.ser is None:
            st.level, st.message = DiagnosticStatus.ERROR, "puerto serie cerrado"
        elif self.last_state_stamp is None or \
                (now - self.last_state_stamp).nanoseconds * 1e-9 > self.state_timeout:
            st.level, st.message = DiagnosticStatus.ERROR, "sin STATE del MCU"
        elif self.last_state.flags & (protocol.FLAG_ESTOP | protocol.FLAG_FAULT):
            st.level, st.message = DiagnosticStatus.ERROR, "MCU reporta paro o falla"
        elif self.last_state.flags & protocol.FLAG_CAN_ERR:
            st.level, st.message = DiagnosticStatus.WARN, "MCU reporta error CAN"
        elif self.last_state.flags & protocol.FLAG_WATCHDOG:
            st.level, st.message = DiagnosticStatus.WARN, "watchdog del MCU activo"
        else:
            st.level, st.message = DiagnosticStatus.OK, "ok"
        kv = {"crc_errors": self.parser.crc_errors,
              "length_errors": self.parser.length_errors,
              "frames_ok": self.parser.frames_ok,
              "can_tx": self.can_tx, "can_rx": self.can_rx}
        if self.last_state:
            kv.update(flags=self.last_state.flags, vbat_mV=self.last_state.vbat_mv)
        st.values = [KeyValue(key=k, value=str(v)) for k, v in kv.items()]
        arr = DiagnosticArray()
        arr.header.stamp = now.to_msg()
        arr.status = [st]
        self.pub_diag.publish(arr)


def main():
    rclpy.init()
    node = Bridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop.set()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
