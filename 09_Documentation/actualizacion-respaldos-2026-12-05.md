# FiLi — revisión de los respaldos finales (2026-12-05)

## Procedencia y alcance

Se inspeccionaron los tres ZIP proporcionados por el equipo: `Team_MOMA_Final_Project.zip` (420 archivos), `COBOT.zip` (3) y `LLANTAS.zip` (293). Los tres archivos del COBOT son idénticos byte por byte a `firmware/cobot/` del respaldo de la NUC; los 293 archivos de LLANTAS son idénticos a `firmware/llantas/` de ese mismo respaldo. Por tanto, no deben almacenarse tres copias. La comparación se realizó contra main en el commit 950410a2220829751b64bfe22ebb472930b3d637. Este documento registra la revisión y la posterior incorporación de fuentes seleccionados; no implica que los binarios hayan sido compilados o flasheados.

## NUC y ROS 2

Se mantienen las mallas del brazo y chasis, el mapa PGM/YAML, el ONNX part_v1 y arm_bridge.py: sus identificadores de blob coinciden con los de MOMA_FILI. El respaldo agrega el paquete ROS 2 `moma_xbox` (joy, teleoperación, launch, YAML y reglas udev), `teclado.sh`, `run.sh`, `optix.sh` y `tools/optix_rutina.py`. Cambian también bringup, wheel_bridge, interfaz web, ruta, visión, objetivo horizontal, estaciones y poses de demo. No tratar las copias .antes_* como versiones ejecutables.

- Xbox: modo AMR/COBOT; LB mantenido habilita el movimiento de ruedas; A ejecuta el objetivo de brazo previsualizado; B solicita STOP; RB inicializa el brazo y START solicita GUARDADO. Valores configurados: 0.15 m/s y 0.5 rad/s normales, 0.3 m/s y 1 rad/s turbo, zona muerta del nodo teleop 0.15 (joy: 0.05); publicación joy a 20 Hz. No enviar /cmd_vel desde Nav2 y teleoperación simultáneamente. La presencia de estas funciones no demuestra su seguridad certificada.
- Visión: `tools/vision.py` fija Z=0.565 m, AJUSTE_X=0.03 m, PRE_AGARRE=0.05 m y FONDO=0.005 m. `nodes/moma_horizontal.py` usa ajuste_z=0 y avance_gripper=0.095 m. Son parámetros del código, no mediciones de error o repetibilidad. README_AI conserva valores anteriores; prevalece el código inspeccionado para describir esta versión.
- La lectura STATE contiene voltaje de batería; el puente ROS registra batería cada 5 s por defecto. Esto no es una serie experimental de voltaje.
- El nuevo puente MQTT con FactoryTalk Optix recibe comandos en `amr1/comando`, ejecuta `ruta.sh --si` y publica `amr1/estado`, `amr1/rutina`, `amr1/pieza_entregada` (prefijo configurable). Formato JSON Timestamp/Records/TagName/Value y QoS 1. Las credenciales se cargan de un archivo local externo. El flujo recoge, deposita y regresa a inicio; el evento de entrega se traduce en PiezaEntregada. No confundir implementación con número de ciclos físicos exitosos. README_AI informa ejecución integrada del equipo, pero no aporta registros completos; los programas de UR3/Cognex/Kinova/PLC no forman parte de los ZIP.
- Operación web y red remota: existen scripts y guías para Tailscale/WireGuard y red de celda. No publicar claves, configuración real de red, credenciales ni estados operativos locales.

## Tláloc — firmware del cobot

COBOT.zip contiene main.c, gripper.c y gripper.h. main.c declara TLALOC_VERSION 3.1 y UART6. Conserva control TRJ, interpolación y límites: máximo 64 puntos, 60 s, tramo mínimo 150 ms, C1 cada 30 ms, heartbeat 1200 ms, error de seguimiento máximo 2.50°, velocidad máxima 4 rpm y aceleración 3 rpm/s. Son configuraciones y protecciones de software, no métricas experimentales. Paro NC PTA17 y botón RECOVER PTB20. Gripper MG996R: PWM eMIOS0 canal 1 PTB13, ADC PTD1, 8 muestras por lectura, 12 bits, pulsos de apertura/cierre 556/1400 us, cierre lento con paso de 2 us cada 8 ms. APRIETE_EXTRA_US=44. El comentario de código que indica ~2° quedó desactualizado: con 11.1 µs/grado, 44 µs equivalen a ~4°; 22 µs equivalían a ~2°. La revisión final del 6/12 documenta esta corrección, sin modificar el código funcional. No reemplazar por separado los tres archivos ni asumir que el ELF anterior corresponde a estos fuentes.

## AMR — Motores_AMR_IMU

El proyecto de S32 Design Studio contiene 19 fuentes/cabeceras propias en src/, configuración del proyecto, drivers RTD 7.0.0 y resultados de compilación Debug_FLASH. Se distingue del código de banco histórico en 03_Embedded/AMR. El modo configurado es RUN.

| Parámetro | Valor configurado |
|---|---|
| NUC | LPUART6, 230400 nominal en wheel_bridge.py y 232558 U en configuración generada; AMR_NUC_BAUD=0 conserva Config Tools |
| RoboClaw | unidades 0x80 y 0x81, LPUART4 y LPUART11 independientes |
| Control de ruedas | período 10 ms (100 Hz) |
| Estado a NUC | período 20 ms (50 Hz) |
| Watchdog CMD | 250 ms |
| Radio de rueda | 0.0959 m |
| Semidistancias | 0.2576 m longitudinal, 0.2014 m transversal |
| Encoder | 4096 cuentas/vuelta de rueda (configuración; comprobar calibración) |
| Ganancias | KFF=2327, KP=175, KI=15500; límite integral 1500 duty |
| IMU | MPU-6500 (WHO_AM_I=0x70), LPI2C1, 100 Hz |
| Batería | lectura RoboClaw cada 1000 ms |

El firmware incluye cinemática mecanum, rampas, realimentación de velocidad, watchdog, estados de falla, calibración del bias del giroscopio, reintento de IMU y protocolo binario con sincronización AA 55. Tramas CMD 0x01 (14 bytes), STATE 0x02 (40 bytes), IMU 0x03 (34 bytes), CAN TX/RX 0x10/0x11 (13 bytes de payload). El puente ROS interpreta STATE con <I4f4iHH e IMU con <I3f3ffH. Los períodos y parámetros anteriores no prueban que se hayan sostenido bajo carga real.

## Incorporación y verificación

Se incorporaron juntos los tres fuentes de COBOT, los 19 de AMR y seis archivos de configuración S32DS, y 31 archivos seleccionados de NUC (incluyendo README y paquete Xbox). Los blobs transferidos coinciden con los originales, excepto run.sh, que sustituye los números de serie USB por variables de entorno; los README se editan para explicar el estado. Se conserva código histórico en Git. No se agregaron Debug_FLASH, objetos, dependencias generadas, ELF ni RTD/archivos NXP con avisos de confidencialidad sin confirmar licencia. Las configuraciones privadas y los ZIP originales permanecen fuera del repositorio público. Se verificó sintaxis de Python y Bash. No se realizaron compilaciones S32DS, ROS ni ensayos físicos en esta revisión. Mantener el artículo IEEE Journal de máximo 15 páginas y diferenciar parámetros, observaciones reportadas y resultados medidos.

Video señalado en README_AI: https://youtu.be/Q15CuhS-AMk (enlace aportado por el equipo; contenido no verificado en esta revisión).

## Nota de reconciliación

La revisión de los tres ZIP confirma que el comentario de amr_config.h sobre 115200 baudios corresponde a una prueba anterior. El valor generado actual LPUART6 es 232558U y el puente ROS 2 declara BAUD=230400. LPUART4/11 tienen 115942U generado (115200 nominal). Confirmar el binario realmente instalado antes de operar. No se modificó el firmware para resolver esta discrepancia documental.

## Identificación de las placas (confirmada por el equipo)

La NXP superior controla el brazo y utiliza 115200 baudios con cadenas de texto. La NXP inferior controla el AMR y utiliza 230400 baudios con tramas binarias. El doble de baud rate corresponde a enlaces independientes, no a un cambio de velocidad en la misma placa. [Firmware](../firmware/README.md) · [NUC](../MOMA_FILI/README.md).
