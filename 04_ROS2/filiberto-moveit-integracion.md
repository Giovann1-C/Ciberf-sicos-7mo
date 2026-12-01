# Filiberto — ROS 2 y MoveIt 2

Intel NUC Ubuntu 24.04, ROS 2 Jazzy, Python/rclpy, PySerial y colcon. MoveIt 2 planifica, RViz visualiza, puente Python controla exclusivamente el enlace serial al brazo y publica realimentación. Tarjeta de ruedas independiente.

```mermaid
flowchart LR
  RV[RViz / MoveIt 2] -->|FollowJointTrajectory| B[Puente ROS 2]
  B <-->|USB / UART| N[Tláloc brazo]
  N <-->|CAN| M[4 GIM8108]
  B -->|JointState| RV
  B --> S[Diagnóstico]
```

## Evolución
- ~/cobot_amr_ws: paquete nxp_bridge con receptor_angulos, nxp_serial, validador_referencias, prueba_mov_ros y control_cobot_ros. /cobot/test_move y /nxp/motor_status fueron interfaces de ensayo.
- 12/11: cobot_sw_moveit_config con Plan/Execute en ROS, corrección de tipos de joint_limits.yaml.
- 16/11: URDF completo con gripper fijo y orientación corregida en RViz.
- 21/11: ruta reportada ~/moma_final_ws/filiVS/moma_moveit_bridge.py (771 líneas). Paquetes compa_fili_moveit_config, compa_fili_pc, moma_description, moma_moveit_config y moma_navigation. Hay otras copias: recuperar la ejecutada realmente.
- 29/11: /joint_states y /dynamic_joint_states visibles con cuatro valores cero. No prueba movimiento ni posición física real.

## Interfaces
Acción /cobot_arm_controller/follow_joint_trajectory (FollowJointTrajectory). Publicación /joint_states (JointState, radianes), /nxp/status_raw. Servicios /cobot/stop y /cobot/nxp_recover (Trigger).

| Parámetro descrito para 21/11 | Valor reportado |
|---|---|
| joint_names | Joint_0…Joint_3 |
| joint_signs | [1,1,1,1] |
| single_segment | true |
| sync_rpm | 2.0 |
| max_step_deg | [180,200,220,220] |
| waypoint_step_deg | 10 |
| clamp_tol_deg | 0.5 |
| TOL_POS_DEG / TOL_OBJ_DEG | 0.8 / 0.3 |
| TOL_RPM100 | 80 |
| ACK_TIMEOUT_S / ACEPTACION_TIMEOUT_S | 5 / 12 |
| MAX_DURACION_S / COOLDOWN_S | 60 / 2 |

Límites reportados del puente: inferior [-200.5,-107.91,-157.74,-127.07]°, superior [200.5,106.15,152.97,125.5]°. Contrastar parámetros contra archivo real y no cambiar límites físicos. En single_segment, distinguir plan de MoveIt de movimiento coordinado hacia destino; no afirmar seguimiento exacto de waypoints ni temporización, ni prevención demostrada de colisiones físicas.

## Diagnóstico sin movimiento
```bash
source /opt/ros/jazzy/setup.bash
cd ~/moma_final_ws/filiVS
source install/setup.bash
ros2 topic info /joint_states --verbose
ros2 action list -t
ros2 service list
ros2 node list
ls -l /dev/serial/by-id/
```
Verificar publicador de JointState, puerto y configuración. No ejecutar movimiento ni abrir serial simultáneamente con otro proceso. El lanzamiento físico debe seguir la versión validada, no la experimental.

## Pendientes
URDF, SRDF, mallas, YAML, lanzador y puente real, dependencias, algoritmo IK/planificador, escena y trazas. Validar sincronización, seguimiento temporal, calibración y colisiones.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
