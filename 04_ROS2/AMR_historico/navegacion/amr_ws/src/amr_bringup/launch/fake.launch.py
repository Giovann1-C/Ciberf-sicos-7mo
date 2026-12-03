"""Todo sin hardware: MCU falso + puente + robot_state_publisher.
   ros2 launch amr_bringup fake.launch.py
   ros2 run teleop_twist_keyboard teleop_twist_keyboard
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    robot = os.path.join(get_package_share_directory('amr_bringup'), 'launch', 'robot.launch.py')
    return LaunchDescription([
        ExecuteProcess(cmd=['ros2', 'run', 'amr_bridge', 'fake_mcu', '--link', '/tmp/amr_mcu'],
                       output='screen'),
        TimerAction(period=1.0, actions=[
            IncludeLaunchDescription(PythonLaunchDescriptionSource(robot),
                                     launch_arguments={'port': '/tmp/amr_mcu'}.items())]),
    ])
