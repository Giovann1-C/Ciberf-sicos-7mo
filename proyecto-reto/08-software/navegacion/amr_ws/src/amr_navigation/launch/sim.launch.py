"""Simulacion completa sin hardware: MCU falso + puente + LiDAR falso + Nav2.
   ros2 launch amr_navigation sim.launch.py
Despues manda una meta con amr_mission o con:
   ros2 run amr_mission go_to --x 5.0 --y 3.0 --yaw 0.0
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    nav = get_package_share_directory('amr_navigation')
    amr = get_package_share_directory('amr_bringup')
    return LaunchDescription([
        IncludeLaunchDescription(PythonLaunchDescriptionSource(
            os.path.join(amr, 'launch', 'fake.launch.py'))),
        Node(package='amr_sim', executable='fake_lidar', output='screen',
             parameters=[{'map_yaml': os.path.join(nav, 'maps', 'room.yaml'),
                          'x0': 1.0, 'y0': 1.0, 'yaw0': 0.0}]),
        TimerAction(period=4.0, actions=[IncludeLaunchDescription(PythonLaunchDescriptionSource(
            os.path.join(nav, 'launch', 'nav.launch.py')))]),
    ])
