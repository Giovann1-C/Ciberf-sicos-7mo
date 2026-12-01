"""Abre la Logitech C270 con los ajustes aprobados y su calibracion.

  ros2 launch moma_camera camera.launch.py [video_device:=/dev/videoN]

Ajustes: 640x480, YUYV, 30 fps, brillo 128, topicos bajo /camara, camera_name c270.
Calibracion: config/c270.yaml (2026-11-21, 73 imagenes, error de reproyeccion ~0.35 px).
Si se cambia la resolucion, la calibracion deja de valer: hay que recalibrar.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    calibracion = os.path.join(get_package_share_directory('moma_camera'), 'config', 'c270.yaml')
    return LaunchDescription([
        DeclareLaunchArgument('video_device', default_value='/dev/video2',
                              description='Dispositivo de la C270 (el numero puede cambiar)'),
        Node(package='usb_cam', executable='usb_cam_node_exe', namespace='camara', output='screen',
             parameters=[{
                 'video_device': LaunchConfiguration('video_device'),
                 'image_width': 640,
                 'image_height': 480,
                 'pixel_format': 'yuyv2rgb',
                 'framerate': 30.0,
                 'camera_name': 'c270',
                 'frame_id': 'camera_optical_frame',   # frame del lente en el URDF unido (moma_description)
                 'brightness': 128,
                 'camera_info_url': 'file://' + calibracion,
             }]),
    ])
