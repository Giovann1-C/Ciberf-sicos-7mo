"""Nav2 sobre el robot (real o falso). Requiere que ya corra el bringup y haya /scan.
   ros2 launch amr_navigation nav.launch.py map:=/ruta/mapa.yaml
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    nav = get_package_share_directory('amr_navigation')
    bringup = get_package_share_directory('nav2_bringup')
    return LaunchDescription([
        DeclareLaunchArgument('map', default_value=os.path.join(nav, 'maps', 'room.yaml')),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(bringup, 'launch', 'bringup_launch.py')),
            launch_arguments={
                'map': LaunchConfiguration('map'),
                'params_file': os.path.join(nav, 'config', 'nav2.yaml'),
                'use_sim_time': 'false',
                'autostart': 'true',
                'use_composition': 'False',
            }.items()),
    ])
