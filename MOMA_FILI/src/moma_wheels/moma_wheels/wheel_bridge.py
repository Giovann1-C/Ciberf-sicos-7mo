"""Puente ROS 2 <-> Tlaloc de ruedas (firmware Motores_AMR_IMU en modo RUN, protocolo binario, 230400 baud).

  - Escucha /cmd_vel y manda CMD (vx, vy, wz) a 'cmd_rate' Hz, tambien en cero: la placa
    frena sola si pasan 250 ms sin CMD. Si no llega /cmd_vel en 'cmd_timeout' s, manda cero.
  - Recorta la velocidad a max_vx / max_vy / max_wz.
  - De cada STATE (50 Hz): odometria con las DIFERENCIAS de ticks y la cinematica inversa del
    firmware; publica /odom y /joint_states de las 4 ruedas (solo esos joints: no choca con el
    /joint_states del brazo). La TF odom -> base_footprint NO la publica este nodo: la publica el EKF
    (moma_bringup/config/ekf.yaml), que combina /odom con el giro de /imu.
  - /odom lleva covarianzas en la velocidad (las usa el EKF para decidir cuanto confiar):
    vx y vy +-2 cm/s, giro +-0.2 rad/s (las mecanum patinan al girar; el giro lo decide la IMU).
  - Avisa en la terminal cuando cambian las banderas (WATCHDOG, PARO, FALLA, CAN_ERR) y la bateria.
  - Al cerrar manda ceros medio segundo.
  - Si no puede abrir el puerto, o se pierde la conexion, termina con un mensaje de error
    (la placa frena sola por su watchdog). Se vuelve a arrancar cuando la placa este conectada.
  - IMU (firmware Motores_AMR_IMU, trama 0x03 despues de cada STATE): publica /imu (sensor_msgs/Imu,
    frame imu_link) con velocidad angular (ya sin desfase) y aceleracion (con gravedad). Sin orientacion.
    No publica mientras la IMU calibra (primeros 5 s, ruedas bloqueadas) ni con ERROR; con NO_BIAS si
    publica pero avisa (mientras calibra no avisa NO_BIAS: el firmware lo manda junto con CALIBRANDO).

Protocolo (amr_proto.h): AA 55 | len | tipo | payload | CRC16-CCITT-FALSE (sobre len, tipo, payload), little-endian.
  0x01 CMD    -> placa : seq u16, vx f32, vy f32, wz f32
  0x02 STATE  <- placa : t_ms u32, w[4] f32, ticks[4] i32, flags u16, vbat_mv u16   (orden FL, FR, RL, RR)
  0x03 IMU    <- placa : t_ms u32, acc[3] f32 [m/s2], gyro[3] f32 [rad/s], temp f32 [C], flags u16
La geometria (wheel_radius, lx, ly, ticks_per_rev) DEBE ser la misma que la del firmware (amr_config.h).
'port' debe ser la ruta fija por numero de serie (/dev/serial/by-id/...), nunca /dev/ttyACM0 (es del brazo).
"""
import math
import struct
import time

import rclpy
import serial
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import Imu, JointState

BAUD = 230400   # firmware Motores_AMR_IMU (el firmware sin IMU, Motores_AMR, usaba 115200)

T_CMD = 0x01
T_STATE = 0x02
STATE_SIZE = 40
BANDERAS = {1: 'WATCHDOG', 2: 'PARO', 4: 'FALLA', 8: 'CAN_ERR'}
T_IMU = 0x03
IMU_SIZE = 34
IMU_CALIBRANDO, IMU_ERROR, IMU_NO_BIAS = 1, 2, 4
# Varianzas con el ruido medido con la IMU quieta (2026-11-24): giro +-0.0012 rad/s, aceleracion +-0.1 m/s2
VAR_GIRO = 0.0012 ** 2
VAR_ACEL = 0.1 ** 2
# Varianzas de la velocidad de las ruedas en /odom (iniciales; se ajustan con la prueba en el piso)
VAR_VXY = 0.02 ** 2       # +-2 cm/s
VAR_GIRO_RUEDAS = 0.2 ** 2  # +-0.2 rad/s: patinan al girar


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def trama(tipo, payload):
    cuerpo = bytes([1 + len(payload), tipo]) + payload
    return b'\xAA\x55' + cuerpo + struct.pack('<H', crc16(cuerpo))


class Parser:
    """Igual que amr_parser_byte del firmware: devuelve (tipo, payload) de cada trama valida."""

    def __init__(self):
        self.buf = bytearray()
        self.crc_errores = 0

    def feed(self, data):
        salida = []
        for b in data:
            n = len(self.buf)
            if n == 0:
                if b == 0xAA:
                    self.buf.append(b)
                continue
            if n == 1:
                if b == 0x55:
                    self.buf.append(b)
                else:
                    self.buf = bytearray([b]) if b == 0xAA else bytearray()
                continue
            if n == 2 and not (1 <= b <= 65):
                self.buf = bytearray([b]) if b == 0xAA else bytearray()
                continue
            self.buf.append(b)
            ln = self.buf[2]
            if len(self.buf) < 2 + 1 + ln + 2:
                continue
            cuerpo = bytes(self.buf[2:3 + ln])
            rx = struct.unpack('<H', bytes(self.buf[3 + ln:5 + ln]))[0]
            self.buf = bytearray()
            if crc16(cuerpo) != rx:
                self.crc_errores += 1
                continue
            salida.append((cuerpo[1], cuerpo[2:]))
        return salida


class AmrBridge(Node):
    def __init__(self):
        super().__init__('wheel_bridge')
        p = self.declare_parameter
        self.port = p('port', '').value
        self.baud = BAUD
        self.cmd_rate = p('cmd_rate', 20.0).value
        self.cmd_timeout = p('cmd_timeout', 0.5).value
        self.max_vx = p('max_vx', 0.3).value
        self.max_vy = p('max_vy', 0.3).value
        self.max_wz = p('max_wz', 1.0).value
        # Rampa de velocidad (2026-11-30): los arranques de golpe jalan picos de corriente que bajan el voltaje
        # de la bateria y los RoboClaw marcan error. Con la rampa, 0 -> 0.15 m/s tarda 0.6 s.
        self.acc_lin = p('acc_lin', 0.25).value     # m/s^2 al acelerar
        self.dec_lin = p('dec_lin', 0.5).value      # m/s^2 al frenar
        self.acc_ang = p('acc_ang', 0.8).value      # rad/s^2 al acelerar
        self.dec_ang = p('dec_ang', 1.6).value      # rad/s^2 al frenar
        self.sal = [0.0, 0.0, 0.0]                  # ultima velocidad mandada a la placa
        # Geometria del FIRMWARE (amr_config.h). Cambiar junto con el firmware.
        # Calibrada en el piso el 2026-11-28 (calibracion_gui): adelante 1 m -> real 1.30 m (radio x1.284);
        # giro 360 -> real 540 grados (lx+ly = 0.459, igual al CAD 0.457). lx del CAD, ly = 0.459 - lx.
        # El radio "efectivo" (0.0959) sale mayor que la rueda real (0.0845): probablemente ticks_per_rev
        # (4096, provisional) no es el real; para la odometria da lo mismo corregir uno u otro.
        self.r = p('wheel_radius', 0.0959).value
        self.k = p('lx', 0.2576).value + p('ly', 0.2014).value
        self.tpr = p('ticks_per_rev', 4096.0).value
        self.odom_frame = p('odom_frame', 'odom').value
        self.base_frame = p('base_frame', 'base_footprint').value
        self.joints = list(p('wheel_joints', ['wheel_fl_joint', 'wheel_fr_joint',
                                              'wheel_rl_joint', 'wheel_rr_joint']).value)
        self.bat_period = p('battery_log_period', 5.0).value   # 2026-11-30: antes 30 s, para ver la caida
        self.imu_frame = p('imu_frame', 'imu_link').value

        if not self.port:
            raise RuntimeError("Falta el parametro 'port' (ruta /dev/serial/by-id/... de la Tlaloc de ruedas)")
        if self.port.startswith('/dev/ttyACM'):
            self.get_logger().warn(f"port={self.port}: el numero de ttyACM puede cambiar y "
                                   "/dev/ttyACM0 lo usa el puente del brazo. Mejor /dev/serial/by-id/...")

        self.ser = None
        self.parser = Parser()
        self.seq = 0
        self.cmd = (0.0, 0.0, 0.0)
        self.t_cmd = None

        # odometria
        self.x = self.y = self.th = 0.0
        self.ticks_prev = None
        self.ticks0 = None
        self.t_ms_prev = None
        self.flags_prev = None
        self.t_bat = 0.0
        self.imu_flags_prev = None

        self.pub_odom = self.create_publisher(Odometry, 'odom', 10)
        self.pub_js = self.create_publisher(JointState, 'joint_states', 10)
        self.pub_imu = self.create_publisher(Imu, 'imu', 10)
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd_vel, 10)
        self.create_timer(1.0 / self.cmd_rate, self.enviar_cmd)
        self.create_timer(0.005, self.leer)
        self.abrir()

    # ---------- serial ----------
    def abrir(self):
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=0, write_timeout=0.1)
        except (serial.SerialException, OSError) as e:
            raise RuntimeError(f'No se pudo abrir {self.port}: {e}') from e
        self.get_logger().info(f'Tlaloc de ruedas abierta: {self.port} @ {self.baud}')

    def cerrar(self, motivo):
        try:
            self.ser.close()
        except Exception:
            pass
        self.ser = None
        raise RuntimeError(f'Se perdio la conexion con la Tlaloc de ruedas: {motivo}')

    def escribir(self, vx, vy, wz):
        if self.ser is None:
            return
        try:
            self.ser.write(trama(T_CMD, struct.pack('<Hfff', self.seq & 0xFFFF, vx, vy, wz)))
            self.seq += 1
        except (serial.SerialException, OSError) as e:
            self.cerrar(e)

    # ---------- ordenes ----------
    def on_cmd_vel(self, msg):
        self.cmd = (max(-self.max_vx, min(self.max_vx, msg.linear.x)),
                    max(-self.max_vy, min(self.max_vy, msg.linear.y)),
                    max(-self.max_wz, min(self.max_wz, msg.angular.z)))
        self.t_cmd = time.monotonic()

    def enviar_cmd(self):
        if self.ser is None:
            return
        if self.t_cmd is None or time.monotonic() - self.t_cmd > self.cmd_timeout:
            vx = vy = wz = 0.0
        else:
            vx, vy, wz = self.cmd
        dt = 1.0 / self.cmd_rate
        limites = ((self.acc_lin, self.dec_lin), (self.acc_lin, self.dec_lin), (self.acc_ang, self.dec_ang))
        for i, (meta, (acc, dec)) in enumerate(zip((vx, vy, wz), limites)):
            actual = self.sal[i]
            # acelerar = alejarse de cero en el mismo sentido; todo lo demas es frenar
            acelera = abs(meta) > abs(actual) and meta * actual >= 0.0
            paso = (acc if acelera else dec) * dt
            self.sal[i] = actual + max(-paso, min(paso, meta - actual))
        self.escribir(*self.sal)

    # ---------- estado ----------
    def leer(self):
        if self.ser is None:
            return
        try:
            data = self.ser.read(self.ser.in_waiting or 1)
        except (serial.SerialException, OSError) as e:
            self.cerrar(e)
            return
        for tipo, payload in self.parser.feed(data):
            if tipo == T_STATE and len(payload) == STATE_SIZE:
                self.on_state(struct.unpack('<I4f4iHH', payload))
            elif tipo == T_IMU and len(payload) == IMU_SIZE:
                self.on_imu(struct.unpack('<I3f3ffH', payload))

    def on_state(self, s):
        t_ms, w, ticks, flags, vbat = s[0], s[1:5], s[5:9], s[9], s[10]
        ahora = self.get_clock().now()

        if flags != self.flags_prev:
            activas = [n for bit, n in BANDERAS.items() if flags & bit]
            texto = ', '.join(activas) if activas else 'ninguna'
            if activas:
                self.get_logger().warn(f'Banderas: {texto}')
            else:
                self.get_logger().info(f'Banderas: {texto}')
            self.flags_prev = flags
        if time.monotonic() - self.t_bat > self.bat_period:
            self.t_bat = time.monotonic()
            self.get_logger().info(f'Bateria: {vbat / 1000.0:.1f} V')

        # Primera trama, o la placa se reinicio (t_ms regreso): tomar los ticks actuales como base.
        if self.ticks_prev is None or self.t_ms_prev is None or t_ms < self.t_ms_prev:
            self.ticks_prev = ticks
            self.t_ms_prev = t_ms
            if self.ticks0 is None:
                self.ticks0 = ticks
            return
        dt = (t_ms - self.t_ms_prev) * 1e-3
        self.t_ms_prev = t_ms

        # Diferencias de ticks -> angulo de cada rueda. Un salto imposible (> 1/2 vuelta por trama) se descarta.
        d = [ticks[i] - self.ticks_prev[i] for i in range(4)]
        self.ticks_prev = ticks
        if any(abs(di) > self.tpr / 2 for di in d):
            self.get_logger().warn(f'Salto de ticks descartado: {d}')
            return
        a = [2.0 * math.pi * di / self.tpr for di in d]          # FL, FR, RL, RR [rad]

        # Cinematica inversa del firmware (amr_app.c), en el marco del robot
        dxr = self.r / 4.0 * (a[0] + a[1] + a[2] + a[3])
        dyr = self.r / 4.0 * (-a[0] + a[1] + a[2] - a[3])
        dth = self.r / (4.0 * self.k) * (-a[0] + a[1] - a[2] + a[3])

        th_medio = self.th + dth / 2.0
        c, sn = math.cos(th_medio), math.sin(th_medio)
        self.x += dxr * c - dyr * sn
        self.y += dxr * sn + dyr * c
        self.th = math.atan2(math.sin(self.th + dth), math.cos(self.th + dth))
        qz, qw = math.sin(self.th / 2.0), math.cos(self.th / 2.0)

        o = Odometry()
        o.header.stamp = ahora.to_msg()
        o.header.frame_id = self.odom_frame
        o.child_frame_id = self.base_frame
        o.pose.pose.position.x = self.x
        o.pose.pose.position.y = self.y
        o.pose.pose.orientation.z = qz
        o.pose.pose.orientation.w = qw
        if dt > 0.0:
            o.twist.twist.linear.x = dxr / dt
            o.twist.twist.linear.y = dyr / dt
            o.twist.twist.angular.z = dth / dt
        o.twist.covariance[0] = VAR_VXY            # vx
        o.twist.covariance[7] = VAR_VXY            # vy
        o.twist.covariance[35] = VAR_GIRO_RUEDAS   # giro en Z
        self.pub_odom.publish(o)

        js = JointState()
        js.header.stamp = o.header.stamp
        js.name = self.joints
        js.position = [2.0 * math.pi * (ticks[i] - self.ticks0[i]) / self.tpr for i in range(4)]
        js.velocity = list(w)
        self.pub_js.publish(js)

    def on_imu(self, s):
        acc, gyro, flags = s[1:4], s[4:7], s[8]

        if flags != self.imu_flags_prev:
            if flags & IMU_CALIBRANDO:
                self.get_logger().warn('IMU calibrando el giroscopio (5 s): robot quieto')
            if flags & IMU_ERROR:
                self.get_logger().error('IMU: ERROR (no contesta); no se publica /imu')
            if flags & IMU_NO_BIAS and not flags & IMU_CALIBRANDO:   # al calibrar, NO_BIAS es normal
                self.get_logger().warn('IMU: NO_BIAS (desfase sin medir): el giro va sin corregir')
            if not flags:
                self.get_logger().info('IMU: ok, publicando /imu')
            self.imu_flags_prev = flags
        if flags & (IMU_CALIBRANDO | IMU_ERROR):
            return

        m = Imu()
        m.header.stamp = self.get_clock().now().to_msg()
        m.header.frame_id = self.imu_frame
        m.orientation_covariance[0] = -1.0            # la placa no calcula orientacion
        m.angular_velocity.x, m.angular_velocity.y, m.angular_velocity.z = gyro
        m.linear_acceleration.x, m.linear_acceleration.y, m.linear_acceleration.z = acc
        for i in (0, 4, 8):
            m.angular_velocity_covariance[i] = VAR_GIRO
            m.linear_acceleration_covariance[i] = VAR_ACEL
        self.pub_imu.publish(m)

    def detener(self):
        """Ceros durante medio segundo al cerrar."""
        try:
            for _ in range(10):
                self.escribir(0.0, 0.0, 0.0)
                time.sleep(0.05)
        except RuntimeError:
            pass   # la conexion ya se perdio: la placa frena sola por su watchdog


def main():
    rclpy.init()
    nodo = None
    try:
        nodo = AmrBridge()
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    except RuntimeError as e:
        print(f'[amr_bridge] {e}')
    finally:
        if nodo is not None:
            nodo.detener()
            if nodo.ser is not None:
                nodo.ser.close()
            nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
