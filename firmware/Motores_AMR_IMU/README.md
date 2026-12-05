# Motores_AMR_IMU — Tláloc inferior (AMR)

[Firmware](../README.md) · [Fuentes de aplicación](src/README.md) · [Inicio](../../README.md)

Fuentes de aplicación recuperados de LLANTAS.zip, verificados byte por byte (hash Git), sin modificaciones. NXP FRDM-A-S32K344, S32 Design Studio, RTD 7.0.0. Se incluyen los archivos .mex, .project, .cproject, .default_mex y configuración de reloj originales. No es un proyecto autónomo compilable: obtener el respaldo privado completo o regenerar la configuración y dependencias NXP autorizadas antes de compilar. No se incluyen los binarios ni el SDK restringido.

La tarjeta inferior comunica con la NUC por UART6 a 230400 baud nominal mediante tramas binarias AA 55; la tarjeta superior del brazo usa 115200 y cadenas de texto. No intercambiar los puertos ni el firmware. RoboClaw en UART4/11 a 115200 nominal; I2C1 para MPU-6500. Control ruedas 100 Hz, estado 50 Hz, watchdog 250 ms. Consultar [contrato](../../06_Communications/contrato-interfaces-moma.md) y [revisión del respaldo](../../09_Documentation/actualizacion-respaldos-2026-12-05.md).

[src/](src/) contiene los 19 archivos de aplicación. Los experimentos de banco previos permanecen en [03_Embedded/AMR](../../03_Embedded/AMR/). No se ha compilado ni flasheado esta revisión.

## Configuración de proyecto

- [Motores_AMR_IMU.mex](Motores_AMR_IMU.mex): configuración de periféricos para Config Tools.
- `ClockYaml.txt` y `ClockConfigurationMappings.txt`: configuración de reloj.
- `src/amr_config.h`, `src/amr_proto.h` y `src/amr_app.c`: constantes, protocolo y ciclo de control. El comentario histórico de 115200 para LPUART6 no debe confundirse con la configuración nominal de 230400 del enlace de la NUC.
