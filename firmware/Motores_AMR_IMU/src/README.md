# Fuentes de la NXP inferior

[Inicio](../../../README.md) · [Manual del workspace](../../../MOMA_FILI/README.md) · [Firmware](../../README.md)

19 fuentes y cabeceras de aplicación originales: protocolo, control, RoboClaw, IMU, HAL y main.

## Archivos y subsecciones

| Recurso | Función |
|---|---|
| [amr_app.c](amr_app.c) | Bucle de aplicación, cinemática y supervisión. |
| [amr_app.h](amr_app.h) | Cabecera de interfaz/configuración. |
| [amr_board.h](amr_board.h) | Cabecera de interfaz/configuración. |
| [amr_config.h](amr_config.h) | Parámetros de control, geometría, periodos y watchdog. |
| [amr_hal.h](amr_hal.h) | Cabecera de interfaz/configuración. |
| [amr_proto.c](amr_proto.c) | Codificación y parser de tramas binarias. |
| [amr_proto.h](amr_proto.h) | Tipos de mensajes y estructuras del protocolo. |
| [bringup.c](bringup.c) | Archivo del módulo. |
| [bringup.h](bringup.h) | Cabecera de interfaz/configuración. |
| [hal_i2c_s32k3.c](hal_i2c_s32k3.c) | Archivo del módulo. |
| [hal_i2c_s32k3.h](hal_i2c_s32k3.h) | Cabecera de interfaz/configuración. |
| [hal_s32k3.c](hal_s32k3.c) | Archivo del módulo. |
| [imu.c](imu.c) | Adquisición y tratamiento de datos inerciales. |
| [imu.h](imu.h) | Cabecera de interfaz/configuración. |
| [main.c](main.c) | Punto de entrada y ejecución de aplicación. |
| [roboclaw.c](roboclaw.c) | Driver Packet Serial. |
| [roboclaw.h](roboclaw.h) | Cabecera de interfaz/configuración. |
| [wheels.c](wheels.c) | Lectura de encoders y control PI con prealimentación. |
| [wheels.h](wheels.h) | Cabecera de interfaz/configuración. |

Para resultados y parámetros actuales, consultar [revisión de respaldos](../../../09_Documentation/actualizacion-respaldos-2026-12-05.md). No se modificó el código ni se ejecutaron ensayos en esta revisión documental.
