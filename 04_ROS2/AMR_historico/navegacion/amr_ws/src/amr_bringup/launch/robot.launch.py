"""Robot real: robot_state_publisher + puente serie.
   ros2 launch amr_bringup robot.launch.py
   ros2 launch amr_bringup robot.launch.py port:=/tmp/amr_mcu     (con MCU falso)
"""
import os

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    desc = get_package_share_directory('amr_description')
    cfg = os.path.join(get_package_share_directory('amr_bringup'), 'config', 'amr.yaml')
    urdf = xacro.process_file(os.path.join(desc, 'urdf', 'amr.urdf.xacro')).toxml()
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='/dev/amr_mcu'),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': urdf}]),
        Node(package='amr_bridge', executable='bridge', name='amr_bridge', output='screen',
             parameters=[cfg, {'port': LaunchConfiguration('port')}]),
    ])
