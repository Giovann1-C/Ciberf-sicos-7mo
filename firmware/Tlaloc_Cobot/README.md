# Tláloc superior — brazo de cuatro articulaciones

[Firmware](../README.md) · [Fuentes de aplicación](src/README.md) · [Inicio](../../README.md)

NXP FRDM-A-S32K344 · S32 Design Studio · Tlaloc V3.1. Los tres archivos de aplicación [main.c](src/main.c), [gripper.c](src/gripper.c) y [gripper.h](src/gripper.h) son copias byte a byte del COBOT.zip recibido. Los demás archivos de configuración son los que ya existían en el repositorio; no se ha confirmado su compatibilidad de compilación con el nuevo código.

UART6 a 115200 baud mediante cadenas de texto para TRJ, STATUS, STOP, RECOVER y órdenes GRIP. CAN controla los cuatro motores GIM8108. El gripper se controla con PWM y ADC; PTA17 es el paro NC y PTB20 RECOVER. No usar el protocolo binario de la placa inferior. Ver [conexiones y advertencias de compilación](../README.md).

El ELF de la versión anterior se conserva por trazabilidad, no como binario de esta revisión. No se hicieron pruebas físicas nuevas.
