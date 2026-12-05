# Nodos propios de manipulación

[Inicio](../../README.md) · [Manual del workspace](../README.md) · [Firmware](../../firmware/README.md)

Puente ROS 2–NXP, telemetría y solución de objetivos horizontales. La placa superior utiliza UART 115200 con texto.

## Archivos y subsecciones

| Recurso | Función |
|---|---|
| [arm_bridge_base.py](arm_bridge_base.py) | Telemetría, estado y STOP/RECOVER. |
| [arm_bridge.py](arm_bridge.py) | Acción FollowJointTrajectory y protocolo TRJ. |
| [moma_horizontal.py](moma_horizontal.py) | Cinemática inversa para posición y orientación horizontal. |

Para resultados y parámetros actuales, consultar [revisión de respaldos](../../09_Documentation/actualizacion-respaldos-2026-12-05.md). No se modificó el código ni se ejecutaron ensayos en esta revisión documental.
