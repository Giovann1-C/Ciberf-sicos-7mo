"""LiDAR 2D falso: lanza rayos contra el mapa (room.yaml) desde la pose real del robot.

La pose real = pose inicial en el mapa (params x0,y0,yaw0) compuesta con la odometria
del MCU falso (ideal, sin deslizamiento). Sirve para probar Nav2 en lazo cerrado sin
Gazebo ni hardware. NO sirve para evaluar la calidad de la odometria real.
"""
import math
import os

import numpy as np
import rclpy
import yaml
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener


def load_map(yaml_path):
    meta = yaml.safe_load(open(yaml_path))
    pgm = os.path.join(os.path.dirname(yaml_path), meta["image"])
    with open(pgm, "rb") as f:
        assert f.readline().strip() == b"P5"
        w, h = map(int, f.readline().split())
        f.readline()
        img = np.frombuffer(f.read(), np.uint8).reshape(h, w)
    occ = img < int(255 * (1.0 - meta["occupied_thresh"]))     # negate: 0
    return occ, meta["resolution"], meta["origin"]


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class FakeLidar(Node):
    def __init__(self):
        super().__init__("fake_lidar")
        self.declare_parameter("map_yaml", "")
        self.declare_parameter("x0", 1.0)
        self.declare_parameter("y0", 1.0)
        self.declare_parameter("yaw0", 0.0)
        self.declare_parameter("rate", 10.0)
        self.declare_parameter("beams", 360)
        self.declare_parameter("range_max", 8.0)
        self.occ, self.res, self.origin = load_map(self.get_parameter("map_yaml").value)
        self.h = self.occ.shape[0]
        self.beams = self.get_parameter("beams").value
        self.rmax = self.get_parameter("range_max").value
        self.angles = np.linspace(-math.pi, math.pi, self.beams, endpoint=False)
        self.steps = np.arange(0.1, self.rmax, self.res * 0.5)
        self.buf = Buffer()
        self.listener = TransformListener(self.buf, self)
        self.pub = self.create_publisher(LaserScan, "scan", 5)
        self.create_timer(1.0 / self.get_parameter("rate").value, self.tick)

    def tick(self):
        try:
            t = self.buf.lookup_transform("odom", "laser", Time())
        except Exception:
            return
        x0, y0, yaw0 = (self.get_parameter(n).value for n in ("x0", "y0", "yaw0"))
        ox, oy = t.transform.translation.x, t.transform.translation.y
        oyaw = yaw_of(t.transform.rotation)
        c, s = math.cos(yaw0), math.sin(yaw0)
        mx, my = x0 + c * ox - s * oy, y0 + s * ox + c * oy      # laser en el mapa
        myaw = yaw0 + oyaw

        a = self.angles + myaw
        px = mx + np.outer(np.cos(a), self.steps)
        py = my + np.outer(np.sin(a), self.steps)
        col = ((px - self.origin[0]) / self.res).astype(int)
        row = self.h - 1 - ((py - self.origin[1]) / self.res).astype(int)
        ok = (row >= 0) & (row < self.h) & (col >= 0) & (col < self.occ.shape[1])
        hit = np.zeros_like(ok)
        hit[ok] = self.occ[row[ok], col[ok]]
        first = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
        ranges = np.where(first >= 0, self.steps[np.maximum(first, 0)], float("inf"))
        ranges += np.random.normal(0.0, 0.005, ranges.shape)         # ruido 5 mm

        m = LaserScan()
        m.header.stamp = self.get_clock().now().to_msg()
        m.header.frame_id = "laser"
        m.angle_min, m.angle_max = -math.pi, math.pi - 2 * math.pi / self.beams
        m.angle_increment = 2 * math.pi / self.beams
        m.range_min, m.range_max = 0.1, float(self.rmax)
        m.ranges = [float(r) for r in ranges]
        self.pub.publish(m)


def main():
    rclpy.init()
    n = FakeLidar()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()
