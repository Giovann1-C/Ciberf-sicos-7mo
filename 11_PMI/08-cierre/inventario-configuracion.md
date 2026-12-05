# Inventario de configuración técnica al cierre

Inventario funcional, no inventario de almacén ni BOM valorizado. No altera el [catálogo ERP histórico](../02-proveeduria/catalogo-materiales.csv).

| Subsistema | Configuración descrita en fuentes | Procedencia |
|---|---|---|
| Supervisión | Intel NUC, Ubuntu 24.04, ROS 2 Jazzy | CC-004 y respaldo NUC |
| Control bajo nivel | 2 FRDM-A-S32K344 | Firmware brazo y ruedas |
| Brazo | 4 GIM8108-48, transmisión directa; eslabones Al 6061-T6 | CAD y documentación técnica |
| Herramienta | MG996/MG996R, sensor MF01, PWM/ADC | Firmware Tláloc |
| Base | 4 CHP 42GP-775, 2 RoboClaw 2×45 A | BOM y firmware AMR |
| Ruedas | Cubiertas y rodillos PETG; ejes y flechas aluminio | Confirmación del equipo 30/11 |
| Energía | LiFePO4 24 V/20 Ah nominal | Catálogo y documentación |
| Sensores | RPLIDAR A1, C270, firmware MPU-6500 (confirmar placa) | ROS y firmware |
| Software | Nav2/MPPI, SLAM/AMCL, EKF, MoveIt 2, YOLO11n ONNX | MOMA_FILI y respaldo |
| Interoperabilidad | MQTT/Optix en respaldo; PLC, UR3/Cognex, Kinova externos | README_AI; programas externos no aportados |

El alcance inicial proponía Jetson, S32K312, rodillos TPU, chasis de perfil y alimentación directa CNC. No son la configuración final. No inferir cantidades de compra o costos desde este inventario.

[Electrónica](../../02_Electronics/README.md) · [Mecánica](../../01_Mechanical/README.md) · [Revisión de ZIP](../../09_Documentation/actualizacion-respaldos-2026-12-05.md)
