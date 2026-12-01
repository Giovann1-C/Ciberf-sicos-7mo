# Estado de la base móvil, configuraciones históricas y contradicciones detectadas

> Revisión del 2026-11-30 (Rodrigo Herrera, con asistencia de Claude). Sirve para que nadie use un dato viejo en el artículo.

## 1. Arquitectura general (parte de la base móvil)
```mermaid
flowchart TB
  subgraph Supervisor["Intel NUC · Ubuntu 24.04 · ROS 2 Jazzy"]
    NAV2["Nav2 + AMCL omni"] --- BR["amr_bridge"]
    MIS["Misión (FSM, docking)"] --- NAV2
  end
  BR <-- "UART 115200, tramas CRC16" --> T["Tláloc · S32K344<br/>PI 100 Hz por rueda"]
  T <-- "Packet Serial" --> RC["2× RoboClaw 2x45A"] --> MOT["4× CHP 42GP-775 + encoders"]
  T -- I2C --> IMU["MPU-6050"]
  T <-- "CAN 500k" --> ARM["Brazo 4 GDL (otro responsable)"]
  LIDAR["LiDAR 2D"] --> Supervisor
  CELDA["PLC Allen-Bradley · Optix · UR3 · Kinova · MQTT<br/>(otros responsables; no documentado aquí)"] -.-> Supervisor
```

## 2. Estado por subsistema
| Subsistema | Estado |
|---|---|
| Chasis soldado | IMPLEMENTADO; inspección pendiente |
| Rueda mecanum v7 | DISEÑO vigente; fabricación EN DESARROLLO; FEA solo de la V6 |
| Motores + RoboClaw + PI | IMPLEMENTADO Y VALIDADO en banco sin carga |
| 4 ruedas en el chasis | IMPLEMENTADO, PENDIENTE DE VALIDACIÓN (sin datos crudos) |
| IMU | IMPLEMENTADO, PENDIENTE DE VALIDACIÓN |
| CAN hacia el brazo | Validado solo en simulación |
| Puente ROS 2 + Nav2 | SIMULACIÓN |
| Odometría real, LiDAR y SLAM | PENDIENTE |
| Docking AprilTag + misión | EN DESARROLLO |
| MQTT, PLC, Optix, UR3, Kinova, visión, MoveIt 2, gripper, sensor de presión | **Sin información de mi parte: PENDIENTE DE CONFIRMACIÓN** con sus responsables |

## 3. Contradicciones y configuraciones antiguas
| # | Dónde | Dice | Vigente |
|---|---|---|---|
| 1 | [README raíz](../README.md) | "AGV", CNC Haas por MTConnect, S32K312, compras críticas de septiembre | AMR/MoMA (2026-10-15). CNC fuera de alcance (CC-001). S32K344 (2026-11-05). Proceso: inspección UR3 + clasificación Kinova |
| 2 | Firmware `amr_config.h`, `amr.yaml`, `amr.urdf.xacro` | r = 0.0747, l_x = 0.25, l_y = 0.28 | CAD v7: r = 0.0845, l_x = 0.2576, l_y = 0.1993. **Sin adoptar** |
| 3 | [`control/README.md`](../proyecto-reto/08-software/control/README.md) (CC-002) | S32K312, comandos 18/32 | S32K344, comandos 16/17/34 |
| 4 | [`guia-nuc-ros2.md`](../proyecto-reto/08-software/navegacion/guia-nuc-ros2.md) §5 | Protocolo "propuesta" para el S32K312 | `amr_proto.h` |
| 5 | [`seguimiento-fases.md`](../proyecto-reto/08-software/navegacion/seguimiento-fases.md) | "⛔ Firmware del S32K312 que hable el protocolo" (2026-11-04) | El firmware del S32K344 ya habla el protocolo (simulador y placa a 115 200) |
| 6 | `catalogo-materiales.csv` | IMU "9DOF Bosch/InvenSense"; rueda "100 mm, 20 kg" | MPU-6050 (6 ejes); rueda propia de Ø169 |
| 7 | `catalogo-materiales.csv`, `INT-MCU-S32K312` | MCU del lazo de control | Reemplazado por la FRDM-A-S32K344 |
| 8 | `plan-de-trabajo.md` / carta | ROS 2 Humble, Jetson | Jazzy, NUC (CC-004) |
| 9 | `fsm.py` | Misión con "estación" y "destino" pensada para el CNC | Adaptar al flujo de inspección y clasificación |
| 10 | Modelo de motor del 2026-09-25 contra el de noviembre | τ = 104 ms contra 12 ms | No comparables (ver [08_Experimental_Data](../08_Experimental_Data/ensayos-control-ruedas.md)); diferencia sin explicar |
| 11 | Masa | Memoria de cargas: 35 kg; URDF viejo: 15 kg de chasis; CAD: 22.3 kg | Ninguna es medición; pesar |
| 12 | Enlace NUC | LPUART13 como destino | LPUART6 en uso (temporal) |
| 13 | IDs de fabricación | `OF-2026-AGV-00x` | Se conservan por trazabilidad aunque el robot es AMR |
| 14 | Copias del firmware en `paquete-amr-linux/` y `paquete-motores-equipo/` | Copias para el equipo | La fuente es `control/firmware-frdm-s32k344/`. La versión validada en hardware (`Motores_AMR`, 2026-11-16) no está en el repo |
| 15 | Cálculos, FEA, `impresion-rodillos-tpu.md`, catálogo ("PETG + TPU 95A") | Rodillos de TPU 95A sobre eje de acero Ø6.35 | **Rodillos de PETG con termofit texturizado sobre tubo de aluminio** (aclaración de Rodrigo, 2026-11-30). Recalcular |

## 4. Información a la que no tuve acceso
- Las conversaciones anteriores no se conservan como tales: reconstruí todo desde los archivos del repositorio, el CAD
  y las notas del sistema de Rodrigo.
- No tengo los datos crudos de la Act. 7.2 de M7 (2026-09-25) ni de la prueba de 4 ruedas (2026-11-16).
- Fotos, videos y fichas técnicas de los motores, RoboClaw y batería: no existen en el repo.
- Nada de lo que hicieron otros integrantes fuera del repositorio.
