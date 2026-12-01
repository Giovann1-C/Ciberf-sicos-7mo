# ROS 2 de la base móvil: puente con Tláloc, URDF, Nav2 y misión

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude).
> **Código original:** [`proyecto-reto/08-software/navegacion/amr_ws/`](../proyecto-reto/08-software/navegacion/amr_ws/).
> **Guía completa:** [`guia-nuc-ros2.md`](../proyecto-reto/08-software/navegacion/guia-nuc-ros2.md).
> **Bitácora de fases:** [`seguimiento-fases.md`](../proyecto-reto/08-software/navegacion/seguimiento-fases.md).
>
> **Fuera de este documento:** MoveIt 2 y el manipulador. No hay trabajo mío sobre ellos; quedan PENDIENTES DE
> CONFIRMACIÓN con su responsable.

## 1. Objetivo
Navegación autónoma de la base holonómica con ROS 2 **Jazzy** sobre una Intel NUC con Ubuntu 24.04:
- Convertir `/cmd_vel` en comandos para el MCU.
- Publicar la odometría de las ruedas.
- Localizarse con AMCL omnidireccional.
- Planear y seguir trayectorias con Nav2 (controlador MPPI omnidireccional) [1], [2].
- Ejecutar una misión con acoplamiento por AprilTag.

## 2. Requisitos y decisiones
| Decisión | Justificación | Fuente |
|---|---|---|
| NUC7i3BNK prestada en lugar de una SBC clase Jetson (CC-004, 2026-10-27) | Evita $12,000 MXN y 5 semanas de lead time. El S32K344 no puede correr ROS 2. Riesgo: CPU de 2 núcleos justa | [PMBOK §cambios](../proyecto-reto/01-planeacion/pmi-plan-direccion-proyecto.md) |
| ROS 2 **Jazzy** en lugar de Humble | Ubuntu 24.04 implica Jazzy. El plan original decía Humble (CONFIGURACIÓN HISTÓRICA) | Guía de la NUC, §2 |
| Navegación clásica (mapa + AMCL + Nav2) | Es determinista y verificable. La red neuronal sería solo percepción opcional | Guía de la NUC, §1 |
| MPPI con `motion_model: Omni` y AMCL `OmniMotionModel` | Aprovecha el movimiento lateral de la base mecanum | `nav2.yaml` |

## 3. Arquitectura
```mermaid
flowchart LR
  NAV["Nav2 (bt_navigator, planner, MPPI omni)"] -- "/cmd_vel" --> BR["amr_bridge"]
  TEL["esp32_teleop.py (mando Xbox)"] -- "/cmd_vel" --> BR
  BR -- "CMD 0x01 por serie" --> MCU["Tláloc"]
  MCU -- "STATE 0x02 a 50 Hz" --> BR
  BR -- "/odom, TF odom→base_footprint" --> AMCL["AMCL omni"]
  BR -- "/joint_states (25 Hz)" --> RSP["robot_state_publisher (URDF)"]
  BR -- "/diagnostics" --> DIAG
  BR <-- "arm/can_tx, arm/can_rx" --> ARM["brazo (CAN por Tláloc)"]
  LIDAR["LiDAR (fake_lidar en simulación)"] -- "/scan" --> AMCL
  MIS["amr_mission (FSM + dock)"] --> NAV
```

### Paquetes
| Paquete | Contenido | Estado |
|---|---|---|
| `amr_description` | `amr.urdf.xacro` (geometría provisional) y `amr_cad.urdf.xacro` (mallas y masas del CAD, 2026-11-14) | IMPLEMENTADO; validado con `check_urdf` |
| `amr_bridge` | `bridge_node.py`, `protocol.py`, `kinematics.py`, `odometry.py`, `fake_mcu.py` | IMPLEMENTADO Y VALIDADO en simulación (19 pruebas). Contra la FRDM real: PENDIENTE DE CONFIRMACIÓN |
| `amr_bringup` | `robot.launch.py`, `fake.launch.py`, `config/amr.yaml` | IMPLEMENTADO |
| `amr_navigation` | `nav2.yaml` (generado por `tools/make_nav2_params.py`), mapa de prueba `room`, `sim.launch.py`, `nav.launch.py` | SIMULACIÓN |
| `amr_sim` | `fake_lidar.py` | SIMULACIÓN |
| `amr_mission` | `fsm.py` (10 pruebas), `dock_logic.py`, `go_to.py` | Lógica probada con pruebas unitarias; nodo de misión integrado: EN DESARROLLO |

### Parámetros del puente (`amr_bringup/config/amr.yaml`)
| Parámetro | Valor | Nota |
|---|---|---|
| `port`, `baud` | `/dev/amr_mcu`, 115200 | El enlace udev lo crea `nuc/03-udev-mcu.sh` |
| `wheel_radius`, `lx`, `ly` | 0.0747, 0.25, 0.28 m | **PROVISIONALES**. El CAD v7 da 0.0845, 0.2576 y 0.1993 m. Deben cambiarse a la vez en el yaml, el xacro y el firmware |
| `max_vx`, `max_vy`, `max_wz` | 0.5 m/s, 0.5 m/s, 1.0 rad/s | — |
| `cmd_timeout`, `state_timeout` | 0.5 s, 0.2 s | — |

### Configuración de Nav2 (extracto de `nav2.yaml`)
- **AMCL:** `nav2_amcl::OmniMotionModel`.
- **Controlador:** MPPI a 20 Hz, `time_steps` = 56, `batch_size` = 1000, `motion_model` = Omni, v_x y v_y máx. = 0.5 m/s, ω_z máx. = 1.0 rad/s.
- **Costmaps:** resolución de 0.05 m, `inflation_radius` = 0.7 m, huella cuadrada de 0.64 × 0.64 m.
- **Valores de ajuste:** `consider_footprint: true` y `bt_navigator.default_server_timeout` = 500 ms (ver §6).

## 4. Fundamentos
- **Cinemática y odometría:** ver [03_Embedded §4.1](../03_Embedded/firmware-tlaloc-control-ruedas.md). La odometría
  integra $(v_x, v_y, \omega_z)$ de la cinemática directa en el marco `odom`.
- **Acoplamiento holonómico** (`dock_logic.py`): control proporcional sobre la pose del AprilTag en el marco del robot.

  $$v_x = k_x (x - x^*), \quad v_y = k_y\, y, \quad \omega_z = k_\psi\, \psi$$

  - Ganancias: $k_x = 0.8$, $k_y = 1.5$, $k_\psi = 1.5$.
  - Saturaciones: 0.15 m/s y 0.4 rad/s.
  - Distancia objetivo: $x^* = 0.30$ m.
  - Compuertas: solo avanza si $|y| < 0.05$ m y $|\psi| < 0.10$ rad (primero alinea y luego entra).
  - Tolerancias finales: 15 mm, 10 mm y 0.02 rad.

  **SIMULACIÓN / lógica probada.** La detección del AprilTag no está implementada.
- **Misión** (`fsm.py`): IDLE → A_ESTACION → ACOPLAR → ESPERAR_PIEZA → A_DESTINO → REGRESAR → IDLE.
  - Las fallas (`fallo_nav`, `fallo_dock`, `timeout`, `paro`) llevan a ERROR.
  - Hay un reintento de navegación antes de rendirse.
  - De ERROR solo se sale con `reiniciar`.

  Esta FSM se escribió cuando el destino era el CNC. **Hay que adaptarla al proceso actual** (inspección por UR3 y
  clasificación por Kinova): PENDIENTE.

## 5. Instalación y ejecución
1. Preparar la NUC con los scripts `nuc/00`…`06`: diagnóstico, base, ROS Jazzy, regla udev del MCU, servicio systemd
   (sin activar), xrdp bajo demanda y red. **No incluyen credenciales**; la contraseña de sudo la escribe el usuario.
2. `colcon build` en `amr_ws`.
3. Simulación de lazo cerrado: `ros2 launch amr_navigation sim.launch.py`.
4. Robot real: `ros2 launch amr_bringup robot.launch.py`, y después `ros2 topic echo /diagnostics --field status` (debe decir `ok`).
5. URDF del CAD: `ros2 launch amr_description display_cad.launch.py`.

## 6. Resultados (SIMULACIÓN)
| Fecha | Prueba | Resultado |
|---|---|---|
| ≤ 2026-11-04 | Nav2 en la laptop, meta (5, 3) esquivando 2 pilares | **5 de 5** corridas limpias, ≈40 s |
| 2026-11-04 | La misma prueba en la NUC (i3-7100U, 8 GB, con sesiones gráficas abiertas) | **3 de 3** llegadas en 41–43 s; CPU ≈ 56 %; ≈3.2 GB libres; MPPI cae a ~14–16 Hz en algunos ciclos (objetivo 20 Hz), con 7–8 avisos por corrida |
| 2026-11-04 | Optimización del puente: hilo bloqueado en `read()` en lugar de un timer de 200 Hz, covarianzas precalculadas y `/joint_states` a 25 Hz | CPU de un núcleo: **40 % → 19 %** (medido con `/proc` durante 20 s). Sin pérdida de tramas: 49.99 STATE/s, `/odom` a 49.99 Hz |
| 2026-11-04 | Pruebas unitarias | 19 (puente) + 10 (FSM) pasan |

**Qué prueba la simulación:** que la configuración de Nav2 y el cableado de tópicos y TF son coherentes.
**Qué no prueba:** el deslizamiento de las ruedas, el ruido del LiDAR, la latencia serie real ni la dinámica (el MCU
falso es un filtro de primer orden).

### Lecciones (problemas → solución)
| Problema | Solución |
|---|---|
| Con `consider_footprint: false`, el robot se atascaba en 2 de 5 corridas | `true` (huella rectangular) |
| Con el `default_server_timeout` de 20 ms, las metas fallaban al azar | 500 ms |
| AMCL sin pose inicial | Fijarla explícitamente (`go_to --init` o rviz) |
| CPU alta del puente | Ver la optimización de la tabla anterior |

## 7. Estado y pendientes
| Fase | Estado |
|---|---|
| 0. NUC lista | IMPLEMENTADO Y VALIDADO |
| 1. Workspace y URDF | IMPLEMENTADO; geometría provisional en uso |
| 2. Puente serie | VALIDADO en simulación. Contra el firmware real: PENDIENTE DE CONFIRMACIÓN (el firmware en PC sí siguió `vy` = 0.201 m/s y `wz` = 0.502 rad/s) |
| 3. Odometría real | PENDIENTE (calibrar r y k) |
| 4. LiDAR y mapa (SLAM) | PENDIENTE (driver y SLAM sin configurar) |
| 5. Nav2 | SIMULACIÓN |
| 6. Docking y misión | EN DESARROLLO (falta la detección del AprilTag y el nodo integrado) |
| IMU en ROS (`/imu/data` desde la trama 0x12) | PENDIENTE |
| MQTT | **No implementado en este paquete** |
| MoveIt 2 | Sin información de mi parte; PENDIENTE DE CONFIRMACIÓN |

## 8. Referencias
[1] S. Macenski, F. Martín, R. White, and J. Ginés Clavero, "The Marathon 2: A navigation system," in *Proc. IEEE/RSJ Int. Conf. Intell. Robots Syst. (IROS)*, 2020, pp. 2718–2725.
[2] G. Williams, N. Wagener, B. Goldfain, P. Drews, J. M. Rehg, B. Boots, and E. A. Theodorou, "Information theoretic MPC for model-based reinforcement learning," in *Proc. IEEE Int. Conf. Robot. Autom. (ICRA)*, 2017, pp. 1714–1721.
[3] S. Thrun, W. Burgard, and D. Fox, *Probabilistic Robotics*. Cambridge, MA, USA: MIT Press, 2005.
[4] S. Macenski, T. Foote, B. Gerkey, C. Lalancette, and W. Woodall, "Robot Operating System 2: Design, architecture, and uses in the wild," *Science Robotics*, vol. 7, no. 66, 2022.
