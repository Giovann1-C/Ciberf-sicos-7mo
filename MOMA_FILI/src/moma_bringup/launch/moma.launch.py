"""MoMa completo: brazo + gripper + ruedas + IMU + EKF + Nav2 + LiDAR + camara + vision + MoveIt + RViz
(+ mapeo o mapa).

Normalmente se arranca con ./start.sh (revisa los puertos, compila si hace falta y filtra la salida).
Argumentos:
  arm_port:=/dev/...       Tlaloc del brazo y gripper (NXP, 115200)                 obligatorio
  wheel_port:=/dev/...     Tlaloc de ruedas (firmware Motores_AMR_IMU, 230400)        obligatorio
  lidar_port:=/dev/...     LiDAR RPLIDAR A1 (defecto: su ruta fija /dev/serial/by-id/..._CP2102_..._0001-...)
  camera_device:=/dev/...  camara Logitech C270 (/dev/videoN)                         obligatorio
  latch_final:=false       true = STOP + ./cobot.sh recover al terminar cada trayectoria del brazo
  vel:=18.0                deg/s maximo por articulacion del brazo (tope 20)
  err_max:=1.2             deg, error de seguimiento maximo PREDICHO del brazo (la NXP para en 2.5)
  collision:=true          revisar la curva real del brazo contra la escena de MoveIt
  xbox:=true               control de Xbox (paquete moma_xbox: joy + xbox_teleop); false = sin control
  slam:=false              true = ademas slam_toolbox (mapeo); guardar con ./save_map.sh nombre
  map_name:=               nombre de un mapa de maps/ (o ruta a su .yaml): AMCL ubica al robot en el y Nav2
                           trabaja sobre el mapa. No se combina con slam:=true

Seguridad: si el puente del brazo o el de las ruedas se cierra, se apaga todo.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent, ExecuteProcess, IncludeLaunchDescription,
                            LogInfo, OpaqueFunction, RegisterEventHandler, TimerAction)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_move_group_launch, generate_rsp_launch

BRINGUP = get_package_share_directory('moma_bringup')
# Raiz del workspace (aqui estan nodes/): este archivo se instala con --symlink-install,
# asi que su ruta real es <raiz>/src/moma_bringup/launch/moma.launch.py
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))
NODES = os.path.join(RAIZ, 'nodes')
NAV2 = ['planner_server', 'controller_server', 'behavior_server', 'bt_navigator']
NAV2_PKG = {'planner_server': 'nav2_planner', 'controller_server': 'nav2_controller',
            'behavior_server': 'nav2_behaviors', 'bt_navigator': 'nav2_bt_navigator'}


def arg(context, nombre):
    return LaunchConfiguration(nombre).perform(context).strip()


def booleano(context, nombre):
    v = arg(context, nombre).lower()
    if v not in ('true', 'false'):
        raise RuntimeError(f'{nombre} debe ser true o false (recibido: {v})')
    return v


def apagar_si_termina(proceso, nombre):
    return RegisterEventHandler(OnProcessExit(target_action=proceso, on_exit=[
        LogInfo(msg=f'[SEGURIDAD] Se cerro el {nombre}: apagando MoMa'),
        EmitEvent(event=Shutdown(reason=f'{nombre} terminado'))]))


def configurar(context):
    puertos = {n: arg(context, n) for n in ('arm_port', 'wheel_port', 'lidar_port', 'camera_device')}
    for n, p in puertos.items():
        if not p:
            raise RuntimeError(f'Falta {n}:=/dev/...')
        if not os.path.exists(p):
            raise RuntimeError(f'No existe {n} = {p}')
    for archivo in ('arm_bridge.py', 'arm_bridge_base.py', 'moma_horizontal.py'):
        if not os.path.isfile(os.path.join(NODES, archivo)):
            raise RuntimeError(f'Falta nodes/{archivo} (se busco en {NODES})')

    moveit = MoveItConfigsBuilder('moma', package_name='moma_moveit_config').to_moveit_configs()

    # Brazo + gripper (puente V5 del equipo, en modo real)
    brazo = ExecuteProcess(
        cmd=['python3', '-u', os.path.join(NODES, 'arm_bridge.py'), '--ros-args',
             '-p', f'port:={puertos["arm_port"]}',
             '-p', 'trj_real:=true',
             '-p', 'dry_run:=false',
             '-p', f'trj_latch_final:={booleano(context, "latch_final")}',
             '-p', f'trj_check_colision:={booleano(context, "collision")}',
             '-p', f'trj_vel_deg_s:={float(arg(context, "vel"))}',
             '-p', f'trj_err_max_deg:={float(arg(context, "err_max"))}',
             '-p', 'planning_group:=brazo',
             '-p', 'auto_recover_estop:=false',
             '-p', 'stop_on_cancel:=true'],
        name='arm_bridge', output='screen')

    # Ruedas: /cmd_vel -> Tlaloc; /odom, /joint_states de las ruedas, /imu
    ruedas = Node(package='moma_wheels', executable='wheel_bridge', name='wheel_bridge', output='screen',
                  parameters=[{'port': puertos['wheel_port']}])

    # EKF: /odom + giro de /imu -> TF odom -> base_footprint y /odometry/filtered (config/ekf.yaml)
    ekf = Node(package='robot_localization', executable='ekf_node', name='ekf_filter_node', output='screen',
               parameters=[os.path.join(BRINGUP, 'config', 'ekf.yaml')])

    # Mapa guardado (map_name:=nombre): map_server + AMCL; Nav2 pasa al marco 'map' (config/nav2_map.yaml)
    mapa = arg(context, 'map_name')
    localizacion = []
    nav2_params = [os.path.join(BRINGUP, 'config', 'nav2_params.yaml')]
    if mapa:
        if booleano(context, 'slam') == 'true':
            raise RuntimeError('map_name:= y slam:=true no se combinan (o se mapea o se usa un mapa)')
        yaml_mapa = mapa if mapa.endswith('.yaml') else os.path.join(RAIZ, 'maps', mapa + '.yaml')
        if not os.path.isfile(yaml_mapa):
            raise RuntimeError(f'No existe el mapa {yaml_mapa}')
        nav2_params.append(os.path.join(BRINGUP, 'config', 'nav2_map.yaml'))
        localizacion = [
            Node(package='nav2_map_server', executable='map_server', name='map_server', output='screen',
                 parameters=[{'yaml_filename': yaml_mapa}]),
            Node(package='nav2_amcl', executable='amcl', name='amcl', output='screen',
                 parameters=[os.path.join(BRINGUP, 'config', 'amcl.yaml')]),
            Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                 name='lifecycle_manager_localization', output='screen',
                 parameters=[{'autostart': True, 'node_names': ['map_server', 'amcl']}])]
    nav2 = [Node(package=NAV2_PKG[n], executable=n, name=n, output='screen', parameters=nav2_params)
            for n in NAV2]
    nav2.append(Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                     name='lifecycle_manager_navigation', output='screen',
                     parameters=[{'autostart': True, 'node_names': NAV2}]))

    lidar = Node(package='rplidar_ros', executable='rplidar_composition', name='rplidar', output='screen',
                 parameters=[{'serial_port': puertos['lidar_port'], 'serial_baudrate': 115200,
                              'frame_id': 'laser', 'inverted': False, 'angle_compensate': True}])

    # /scan -> /scan_filtered sin los puntos del propio robot (config/laser_filter.yaml); lo usan Nav2 y slam_toolbox
    filtro = Node(package='laser_filters', executable='scan_to_scan_filter_chain', name='scan_to_scan_filter_chain',
                  output='screen', parameters=[os.path.join(BRINGUP, 'config', 'laser_filter.yaml')],
                  remappings=[('scan', '/scan'), ('scan_filtered', '/scan_filtered')])

    # Mapeo (slam:=true): slam_toolbox con su launch oficial y config/slam_toolbox.yaml; publica map -> odom y /map
    mapeo = []
    if booleano(context, 'slam') == 'true':
        mapeo = [IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('slam_toolbox'),
                                                       'launch', 'online_async_launch.py')),
            launch_arguments={'slam_params_file': os.path.join(BRINGUP, 'config', 'slam_toolbox.yaml'),
                              'use_sim_time': 'false'}.items())]

    camara = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('moma_camera'),
                                                   'launch', 'camera.launch.py')),
        launch_arguments={'video_device': puertos['camera_device']}.items())

    horizontal = ExecuteProcess(cmd=['python3', '-u', os.path.join(NODES, 'moma_horizontal.py')],
                                name='moma_horizontal', output='screen')

    # Detector de la pieza (solo trabaja con /part/locate). Usa el python de vision_env/ (tiene onnxruntime).
    python_vision = os.path.join(RAIZ, 'vision_env', 'bin', 'python')
    if not os.path.isfile(python_vision):
        raise RuntimeError(f'Falta el entorno {os.path.dirname(os.path.dirname(python_vision))} con onnxruntime '
                           '(ver README, seccion Vision)')
    detector = Node(package='moma_vision', executable='part_detector', name='part_detector',
                    output='screen', prefix=python_vision)

    # Control de Xbox (paquete moma_xbox): joy -> /joy -> xbox_teleop (ruedas, brazo, gripper).
    # Solo manda /cmd_vel mientras se mantiene LB, asi que no estorba al teclado ni a Nav2.
    # Si se cierra no apaga nada: sin /joy las ruedas reciben cero.
    xbox = []
    if booleano(context, 'xbox') == 'true':
        xbox_params = os.path.join(get_package_share_directory('moma_xbox'), 'config', 'xbox.yaml')
        xbox = [Node(package='joy', executable='game_controller_node', name='joy', output='screen',
                     parameters=[xbox_params]),
                Node(package='moma_xbox', executable='xbox_teleop', name='moma_xbox', output='screen',
                     parameters=[xbox_params, {'nodes_dir': NODES}])]

    rviz = Node(package='rviz2', executable='rviz2', output='log',
                arguments=['-d', os.path.join(BRINGUP, 'rviz', 'moma.rviz')],
                parameters=[moveit.robot_description, moveit.robot_description_semantic,
                            moveit.robot_description_kinematics, moveit.planning_pipelines,
                            moveit.joint_limits])

    return [
        brazo, apagar_si_termina(brazo, 'puente del brazo'),
        TimerAction(period=2.0, actions=[
            generate_rsp_launch(moveit),
            ruedas, apagar_si_termina(ruedas, 'puente de ruedas'), ekf,
            lidar, filtro, camara, *localizacion, *nav2, *mapeo]),
        TimerAction(period=5.0, actions=[generate_move_group_launch(moveit), horizontal, detector, *xbox]),
        TimerAction(period=9.0, actions=[rviz]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('arm_port', default_value='', description='Tlaloc del brazo (obligatorio)'),
        DeclareLaunchArgument('wheel_port', default_value='', description='Tlaloc de ruedas (obligatorio)'),
        DeclareLaunchArgument('lidar_port', default_value='/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0',
                              description='LiDAR RPLIDAR A1 (ruta fija del adaptador CP2102)'),
        DeclareLaunchArgument('camera_device', default_value='', description='Camara C270 (obligatorio)'),
        DeclareLaunchArgument('latch_final', default_value='false'),
        DeclareLaunchArgument('vel', default_value='18.0'),
        DeclareLaunchArgument('err_max', default_value='1.2'),
        DeclareLaunchArgument('collision', default_value='true'),
        DeclareLaunchArgument('xbox', default_value='true', description='control de Xbox'),
        DeclareLaunchArgument('slam', default_value='false', description='true = mapeo con slam_toolbox'),
        DeclareLaunchArgument('map_name', default_value='', description='mapa de maps/ para localizarse (AMCL)'),
        OpaqueFunction(function=configurar),
    ])
