# Firmware del brazo — Tlaloc V3.1-NC

NXP **FRDM-A-S32K344**, proyecto de S32 Design Studio. Controla los 4 motores del brazo (CAN), el gripper
(servo + sensor de fuerza) y el paro de emergencia, y habla con la NUC por UART.

## Grabar

- **Opción A:** grabar `Tlaloc_V3.1-NC.elf` directo.
- **Opción B:** S32DS → File › Import › Existing Projects into Workspace → carpeta `Tlaloc_Cobot`, marcar
  *Copy projects into workspace* → Build → grabar con `Tlaloc_Cobot_Debug_FLASH_PNE`.

No hace falta abrir Config Tools: la configuración generada ya trae CAN, UART, PWM y ADC.

Al arrancar, la terminal debe decir:

```
TLALOC V3.1: BRAZO TRJ + GRIPPER (PARO NC EN PTA17, RECOVER EN PTB20)
```

## Conexiones

| Señal | Pin | Nota |
|---|---|---|
| CAN0 | PTA6 / PTA7 | transceptor habilitado con PTC20/PTC21 |
| UART6 | USB de la tarjeta | 115200 |
| Paro de emergencia | PTA17 | **NC a GND**: con GND = normal; sin GND (botón, cable cortado o suelto) = PARO |
| Botón RECOVER | PTB20 | NA a GND, pull-up interno, antirrebote 50 ms |
| Servo del gripper | PTB13 (eMIOS0 ch1) | alimentación 5–6 V aparte, GND común |
| Sensor de fuerza MF01 | PTD1 (ADC0 P0) | |

PTA17 y PTB20 no aparecen en el `.mex`: se configuran por registro (`EStop_Init`, `BtnRecover_Init`).

## Código

- `src/main.c` — brazo: CAN de motores, trayectorias `TRJ`, `STATUS`, `STOP`/`RECOVER`, paro físico, UART.
- `src/gripper.c/.h` — gripper: `GRIP_ABRIR`, `GRIP_CERRAR`, `GRIP_ANG=`, `GRIP_FUERZA`, `GRIP_TARA`,
  `GRIP_UMBRAL=`, `GRIP_HIST=`, `GRIP_ESTADO`. Cierra hasta sentir la pieza (umbral con histéresis, 3 lecturas
  seguidas) y avisa `PIEZA_PERDIDA`. Sus errores salen como `GRIP_ERR` para no abortar una trayectoria.
- El paro físico congela el gripper y bloquea sus órdenes; el STOP por software no.

Historial del firmware (rutas originales, consultar la [trazabilidad](../09_Documentation/filiberto-trazabilidad-versiones.md)): V2.2 (`versiones/V3_…`), V2.3 (`versiones/V4_…`), V3.0/V3.1 (`versiones/V5_…`),
V3.1-NC (`versiones/V7_…`, igual a esta carpeta).

## Revisión de los respaldos (5/12/2026)

El COBOT.zip contiene tres fuentes nuevos (main.c, gripper.c, gripper.h); deben incorporarse juntos. El ELF publicado es de la versión anterior y no se ha comprobado que corresponda al respaldo. LLANTAS.zip contiene Motores_AMR_IMU (RTD 7.0.0), con 19 fuentes/cabeceras de aplicación; el código de banco publicado permanece en [03_Embedded/AMR](../03_Embedded/AMR/). El firmware de ruedas usa 230400 nominal con la NUC según configuración generada y puente ROS. Conservar el respaldo completo en almacenamiento autorizado y no redistribuir RTD, claves o artefactos sin autorización. [Detalle](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
