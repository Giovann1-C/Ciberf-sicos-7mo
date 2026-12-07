# FiLi — guía técnica y declaración de uso de IA

[Inicio](README.md) · [Workspace](MOMA_FILI/README.md) · [Firmware](firmware/README.md) · [Documentación IEEE](09_Documentation/README.md) · [Video demostrativo](https://youtu.be/Q15CuhS-AMk)

Equipo FiLi · Sistemas Ciberfísicos MR3005C.601 · Tecnológico de Monterrey, Campus Guadalajara · agosto–diciembre de 2026.

Esta edición pública resume y actualiza el README_AI.md de Team_MOMA_Final_Project.zip (documentación del 4 de diciembre de 2026), consultado nuevamente para el cierre. El original permanece en el respaldo del equipo. Se omiten identificadores locales de dispositivos y se remite a las instrucciones y configuraciones vigentes para evitar duplicar comandos antiguos. FiLi designa el robot completo; MoMa, la categoría de manipulador móvil.

## 1. Propósito y arquitectura

FiLi recoge una pieza cilíndrica mediante visión artificial, la transporta entre estaciones con una base mecanum y confirma su depósito a FactoryTalk Optix. Intel NUC con Ubuntu 24.04 y ROS 2 Jazzy ejecuta planificación, percepción y gestión de misiones. Dos FRDM-A-S32K344 separan la actuación del brazo y la base: UART de texto 115200 y CAN con cuatro GIM8108 para el brazo; UART binario 230400 y RoboClaw para las ruedas. El gripper utiliza PWM y realimentación de contacto por ADC. La celda contempla PLC Allen-Bradley, UR3/Cognex y Kinova sobre riel; sus programas externos no forman parte de esta publicación.

| Paquete ROS 2 | Función |
|---|---|
| [moma_arm_description](MOMA_FILI/src/moma_arm_description) | URDF y mallas del brazo |
| [moma_chassis_description](MOMA_FILI/src/moma_chassis_description) | Chasis, LiDAR e IMU |
| [moma_description](MOMA_FILI/src/moma_description) | Modelo integrado |
| [moma_moveit_config](MOMA_FILI/src/moma_moveit_config) | SRDF, cinemática, límites y planificación |
| [moma_bringup](MOMA_FILI/src/moma_bringup) | Nav2, AMCL, SLAM Toolbox, EKF, filtros y arranque |
| [moma_wheels](MOMA_FILI/src/moma_wheels) | Puente serial de ruedas, odometría e IMU |
| [moma_camera](MOMA_FILI/src/moma_camera) | Logitech C270 y calibración |
| [moma_vision](MOMA_FILI/src/moma_vision) | YOLO11n ONNX y servicio de localización |
| [moma_xbox](MOMA_FILI/src/moma_xbox) | Control manual supervisado |

Los nodos de [nodes](MOMA_FILI/nodes) implementan el puente TRJ y el objetivo horizontal; [tools](MOMA_FILI/tools) contiene la misión, visión, MQTT y herramientas de operación. MoveIt 2 planifica frente a la escena de colisión representada. Nav2 emplea NavFn y MPPI Omni, con odometría e IMU fusionadas y localización LiDAR. YOLO11n estima la posición mediante tamaño conocido, calibración y TF2. RViz visualiza estados del hardware; no se afirma simulación dinámica en Gazebo.

## 2. Flujo operativo e interfaces

La rutina lleva el brazo a guardado, navega a recoger, localiza la pieza, abre y aproxima el gripper, confirma contacto, eleva y pasa a transporte. Después navega a dejar, deposita, retira el brazo a transporte, emite la confirmación de entrega y regresa a inicio. Los puntos vigentes están en [estaciones.yaml](MOMA_FILI/estaciones.yaml) y [demo_poses.yaml](MOMA_FILI/demo_poses.yaml).

| Interfaz | Función |
|---|---|
| /cmd_vel, /odom, /imu | Base y estimación local |
| /scan, /scan_filtered | LiDAR y filtrado del propio chasis |
| /camara/image_raw, /camara/camera_info | Cámara y calibración |
| /part/locate, /part/point | Localización de pieza en amr_base_link |
| /joint_states | Realimentación articular y visualización |
| /cobot_arm_controller/follow_joint_trajectory | Ejecución física de trayectorias |
| /navigate_to_pose | Navegación |
| /gripper/abrir, /gripper/cerrar, /gripper/estado | Servicios de pinza |
| /cobot/stop, /cobot/nxp_recover | Paro y recuperación |

El puente [optix_rutina.py](MOMA_FILI/tools/optix_rutina.py) recibe órdenes en amr1/comando, publica amr1/estado, amr1/rutina y amr1/pieza_entregada, usa JSON Timestamp/Records/TagName/Value y QoS 1. Evita relanzar una misión por órdenes repetidas y exige reconocimiento de fallas. QoS 1 no garantiza ejecución exactamente una vez. Consultar el [contrato](06_Communications/contrato-interfaces-moma.md) para distinguir los tópicos de aplicación de la topología de brokers reportada. Las credenciales permanecen fuera de Git.

## 3. Datos y resultados

- El detector fue entrenado con 167 imágenes y validado con 35; mAP@0.5:0.95 de 0.88688 en la época 81, inferencia reportada de 86 ms/imagen en la NUC. No hay prueba independiente publicada. [Entrenamiento](07_Perception/Entrenamiento_YOLO/README.md).
- La calibración de odometría empleó radio efectivo 0.0959 m y k=0.459 m; el ensayo posterior de giro no cuenta con medición angular física exacta. [Calibración](08_Experimental_Data/Ensayos_AMR/2026-11-28-calibracion-odometria/README.md).
- El filtro LiDAR redujo los retornos medios internos de 45.8 a 0 y mantuvo 527.4 fuera del contorno en una prueba estática. [Filtro](08_Experimental_Data/Ensayos_AMR/2026-11-28-filtro-lidar/README.md).
- Se reporta ejecución física de trayectorias, paro y recuperación; el equipo realizó la demostración de la rutina integrada. Los registros disponibles no constituyen series de repetibilidad, autonomía o seguridad certificada. [Validación](08_Experimental_Data/fili-validacion-preliminar.md).
- La versión final reportada del brazo es V3.1–V8, con 44 µs adicionales de cierre (~4°). Se publican las fuentes; el ELF V8 no está disponible en esta revisión. [Firmware](firmware/README.md).

## 4. Reproducción y seguridad

La guía de arranque y compilación está en [MOMA_FILI/README.md](MOMA_FILI/README.md), con los scripts start.sh, ruta.sh, vision.sh, optix.sh, cobot.sh, demo.sh, web.sh y teclado.sh. Los firmwares requieren S32 Design Studio y RTD autorizado. Identificar los puertos locales, colocar el brazo en guardado sobre topes antes de reiniciar, dejar la base inmóvil para calibrar IMU y verificar las estaciones en el entorno real. No ejecutar navegación y teleoperación simultáneamente ni operar sin supervisión presencial y área despejada. El paro NC y el watchdog son medidas de protección del prototipo, no certificación de seguridad.

## 5. AI Usage Note / Declaración de uso de inteligencia artificial

El README_AI original registra el uso de ChatGPT (OpenAI) y Claude (Anthropic) como apoyo en exploración de arquitectura, redacción y revisión de código Python/C, depuración de ROS 2, integración serial/CAN, diseño de procedimientos de prueba y documentación. La IA fue una herramienta de apoyo, no una fuente de resultados experimentales. El equipo tomó las decisiones técnicas, ensambló y programó el hardware, comprobó los movimientos e integró los subsistemas, y asume la responsabilidad del código entregado. Esta declaración conserva la atribución del respaldo original; el equipo debe confirmar que refleja las herramientas realmente utilizadas antes de la entrega académica.

[Estado de cierre y materiales pendientes](11_PMI/08-cierre/estado-entrega-2026-12-06.md).
