"""Manda una meta a Nav2 y espera el resultado.
   ros2 run amr_mission go_to --x 5.0 --y 3.0 --yaw 0.0 [--timeout 120] [--init X Y YAW]
--init publica la pose inicial de AMCL (en el robot real se hace en rviz).
Codigo de salida: 0 llego, 1 fallo/cancelado, 2 timeout.
"""
import argparse
import math
import sys
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def pose(nav, x, y, yaw):
    p = PoseStamped()
    p.header.frame_id = "map"
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = x, y
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--x", type=float, required=True)
    ap.add_argument("--y", type=float, required=True)
    ap.add_argument("--yaw", type=float, default=0.0)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--init", type=float, nargs=3, metavar=("X", "Y", "YAW"))
    a = ap.parse_args(argv)

    rclpy.init()
    nav = BasicNavigator()
    if a.init:
        nav.setInitialPose(pose(nav, *a.init))
    nav.waitUntilNav2Active()
    nav.goToPose(pose(nav, a.x, a.y, a.yaw))
    t0 = time.time()
    while not nav.isTaskComplete():
        if time.time() - t0 > a.timeout:
            nav.cancelTask()
            print("TIMEOUT")
            rclpy.shutdown()
            sys.exit(2)
        time.sleep(0.5)
    r = nav.getResult()
    print("RESULTADO:", r)
    rclpy.shutdown()
    sys.exit(0 if r == TaskResult.SUCCEEDED else 1)


if __name__ == "__main__":
    main()
