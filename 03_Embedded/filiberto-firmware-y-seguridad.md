# Tláloc — firmware y supervisión del brazo

## Evolución
- Octubre–2/11: firmware S32K344 RTD y GUI Cobot_Online.py con control individual y sincronizado de cuatro motores, confirmado por el equipo. Referencias y límites de esa fase son históricos.
- 7–9/11: UART6, telemetría CAN, movimientos individuales desde ROS 2.
- 19–21/11: guardado y límites revisados, puente SYNC4 desde MoveIt 2, parada y recuperación reportadas en hardware.
- 30/11: README del equipo denomina firmware «Tlaloc V3.1-NC». No se recuperó el archivo exacto flasheado con hash; no equiparar automáticamente esa etiqueta con el prototipo V3.

## Control
NUC calcula referencias, NXP comprueba estados, límites y ejecución por CAN. Los lazos internos de los motores corresponden al fabricante; no afirmar PID propio de corriente o torque. Versiones iniciales emplearon consultas A4 y comandos B2; confirmar tramas, bytes y escalas en código y manual. No extrapolar C1 a control validado.

Secuencia reportada: PING, ACK, SYNC4, confirmación de aceptación, STATUS, seguimiento de posición/velocidad y llegada. Estados del puente: ESPERA_LISTO, ACK, ACEPTACION y MOVIENDO. STOP produce interrupción/enclavamiento; RECOVER restablece según condiciones. No desactivar comprobaciones. El 21/11 se reportó detención física y nueva ejecución tras soltar botón y recuperar por /cobot/nxp_recover. Confirmar política de recuperación de la versión instalada; liberar botón no debe autorizar un rearranque inesperado.

## Prototipos experimentales — no validados en hardware
LEEME_Tlaloc_V2.txt (21/11) describe Tlaloc_main_CONTINUO_V2_PRUEBA.c: interpolación Hermite cúbica, TRJ_*, rama de velocidad CAN C1 deshabilitada mediante TRAJ_ENABLE_CAN_VELOCITY=0U. Solo revisión sintáctica con interfaces simuladas, no compilación real RTD ni prueba con motores. El lanzador moma_trayectorias_V3.launch.py es experimental, sim por defecto, requiere otros scripts, auto_recover_estop desactivado. No sustituir la base funcional con estos prototipos.

## Pendientes
Proyecto S32DS exacto con main.c y configuración generada, SDK/RTD, hash y logs. Esquema de parada y evaluación de riesgos; conservar parada independiente de potencia cuando corresponda. No reconstruir firmware funcional desde esta descripción.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
