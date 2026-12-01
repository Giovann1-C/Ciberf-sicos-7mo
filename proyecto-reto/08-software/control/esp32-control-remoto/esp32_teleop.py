#!/usr/bin/env python3
"""Puente ESP32 (mando Xbox) -> /cmd_vel.   Corre en la NUC, SIN modificar ningun paquete.

    python3 esp32_teleop.py                      # busca /dev/ttyUSB0
    python3 esp32_teleop.py --port /dev/ttyACM0

Lee lineas "J,seq,armado,vx,vy,wz" del ESP32 y publica geometry_msgs/Twist en /cmd_vel.
- Solo publica mientras el mando esta ARMADO (LB mantenido). Al soltar manda unos ceros y calla,
  asi no pelea con Nav2 ni con otro teleop cuando no lo usas.
- Si el ESP32 deja de mandar (cable, caida), manda ceros y calla; ademas amr_bridge tiene su
  cmd_timeout de 0.5 s y la NXP su watchdog de 250 ms.
- Recorta a --max-vx/--max-vy/--max-wz por si el sketch se cambia (por defecto igual al puente).
Requiere: ROS 2 sourced y `pip install pyserial` (el puente ya lo usa).
"""
import argparse
import threading
import time

import rclpy
import serial
from geometry_msgs.msg import Twist
from rclpy.node import Node


class Esp32Teleop(Node):
    def __init__(self, a):
        super().__init__("esp32_teleop")
        self.pub = self.create_publisher(Twist, "cmd_vel", 10)
        self.a = a
        self.lock = threading.Lock()
        self.cmd = (0.0, 0.0, 0.0)
        self.armed = False
        self.last_rx = 0.0
        self.zeros_left = 0
        self.ser = None
        threading.Thread(target=self._reader, daemon=True).start()
        self.create_timer(0.02, self._tick)          # 50 Hz
        self.create_timer(2.0, self._status)

    def _reader(self):
        while rclpy.ok():
            try:
                if self.ser is None:
                    self.ser = serial.Serial(self.a.port, self.a.baud, timeout=0.2)
                    self.get_logger().info(f"ESP32 abierto en {self.a.port}")
                line = self.ser.readline().decode("ascii", "ignore").strip()
            except (serial.SerialException, OSError) as e:
                self.get_logger().warn(f"serie: {e}; reintento", throttle_duration_sec=5.0)
                self.ser = None
                time.sleep(1.0)
                continue
            if line.startswith("#") and line:
                self.get_logger().info(line)
                continue
            p = line.split(",")
            if len(p) != 6 or p[0] != "J":
                continue
            try:
                armed = p[2] == "1"
                v = tuple(float(x) for x in p[3:6])
            except ValueError:
                continue
            with self.lock:
                self.armed, self.cmd, self.last_rx = armed, v, time.monotonic()

    def _tick(self):
        with self.lock:
            armed, (vx, vy, wz), age = self.armed, self.cmd, time.monotonic() - self.last_rx
        live = armed and age < 0.3
        m = Twist()
        if live:
            c = lambda x, l: max(-l, min(l, x))
            m.linear.x, m.linear.y = c(vx, self.a.max_vx), c(vy, self.a.max_vy)
            m.angular.z = c(wz, self.a.max_wz)
            self.zeros_left = 5
            self.pub.publish(m)
        elif self.zeros_left > 0:                     # frenada limpia al soltar, luego silencio
            self.zeros_left -= 1
            self.pub.publish(m)

    def _status(self):
        with self.lock:
            age = time.monotonic() - self.last_rx
        if age > 1.0:
            self.get_logger().warn("sin datos del ESP32", throttle_duration_sec=10.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--max-vx", type=float, default=0.5)
    ap.add_argument("--max-vy", type=float, default=0.5)
    ap.add_argument("--max-wz", type=float, default=1.0)
    a = ap.parse_args()
    rclpy.init()
    node = Esp32Teleop(a)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.pub.publish(Twist())
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
