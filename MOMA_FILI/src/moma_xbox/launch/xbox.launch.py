"""Control de Xbox del MoMa, solo (sin el resto del robot).

  ros2 launch moma_xbox xbox.launch.py
      joy + xbox_teleop. Para usarlo con ./start.sh ... xbox:=false ya corriendo, o desde OTRA
      computadora en la misma red (mismo ROS_DOMAIN_ID) con el control conectado a esa computadora.

  ros2 launch moma_xbox xbox.launch.py wheel_port:=/dev/serial/by-id/...
      PRUEBA SOLO DE RUEDAS: ademas arranca el puente de ruedas (moma_wheels). No hace falta el brazo,
      MoveIt ni Nav2. LB + stick izq. = moverse, LB + stick der. = girar, LT/RT = turbo.

Argumentos:
  wheel_port:=     Tlaloc de ruedas (vacio = no arrancar el puente de ruedas)
  device_id:=0     cual control usar (ros2 run joy joy_enumerate_devices)
  params:=...      archivo de parametros (defecto: config/xbox.yaml del paquete)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, LogInfo, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

CONFIG = os.path.join(get_package_share_directory('moma_xbox'), 'config', 'xbox.yaml')


def configurar(context):
    arg = lambda n: LaunchConfiguration(n).perform(context).strip()  # noqa: E731
    params = arg('params')
    if not os.path.isfile(params):
        raise RuntimeError(f'No existe params = {params}')
    acciones = [
        Node(package='joy', executable='game_controller_node', name='joy', output='screen',
             parameters=[params, {'device_id': int(arg('device_id'))}]),
        Node(package='moma_xbox', executable='xbox_teleop', name='moma_xbox', output='screen',
             parameters=[params]),
    ]
    puerto = arg('wheel_port')
    if puerto:
        if not os.path.exists(puerto):
            raise RuntimeError(f'No existe wheel_port = {puerto}')
        ruedas = Node(package='moma_wheels', executable='wheel_bridge', name='wheel_bridge',
                      output='screen', parameters=[{'port': puerto}])
        acciones += [
            LogInfo(msg='PRUEBA DE RUEDAS: robot en el piso con espacio libre, paro fisico a la mano. '
                        'LB + stick izq. = moverse, LB + stick der. = girar, LT/RT = turbo, B = frenar'),
            ruedas,
            RegisterEventHandler(OnProcessExit(target_action=ruedas, on_exit=[
                LogInfo(msg='[SEGURIDAD] Se cerro el puente de ruedas: apagando'),
                EmitEvent(event=Shutdown(reason='puente de ruedas terminado'))])),
        ]
    return acciones


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('wheel_port', default_value='',
                              description='Tlaloc de ruedas; vacio = no arrancar el puente'),
        DeclareLaunchArgument('device_id', default_value='0', description='control a usar'),
        DeclareLaunchArgument('params', default_value=CONFIG, description='archivo de parametros'),
        OpaqueFunction(function=configurar),
    ])
