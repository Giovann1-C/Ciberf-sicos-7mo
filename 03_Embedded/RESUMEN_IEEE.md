# Resumen técnico para IEEE — Firmware y control embebido

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El directorio control/firmware-frdm-s32k344 contiene núcleo modular, HAL, configuración, protocolo, IMU, 11_PMI/herramientas de diagnóstico y pruebas POSIX. Mantener íntegro. Los paquetes de distribución contienen copias, algunas diferentes: no mezclar versiones. El README del 30/11 identifica firmware de ruedas Motores_AMR_IMU con PI a 100 Hz y firmware de brazo Tláloc V3.1-NC; no se confirma que esas versiones exactas estén completas.

**Pendiente:** exportar código exacto que corre en ambas FRDM, configuración S32DS/RTD, identificar commit, verificar período real, estados y límites. Teleop ESP32 figura como código no probado el 21/11 en su LEEME.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/README.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/docs/etapas-control-motores.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/docs/etapas-control-motores.md)
- [03_Embedded/AMR/control/esp32-control-remoto/LEEME.md](../03_Embedded/AMR/control/esp32-control-remoto/LEEME.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Tláloc V3.1-NC para brazo: CAN, TRJ, interpolación, realimentación, gripper y paro NC. El respaldo del AMR Motores_AMR_IMU contiene control de ruedas a 100 Hz, STATE a 50 Hz, watchdog de 250 ms, IMU a 100 Hz y lazos con prealimentación y PI. Los 19 fuentes de aplicación y la configuración S32DS del respaldo están en [firmware/Motores_AMR_IMU](../firmware/Motores_AMR_IMU/); RTD y compilados no se redistribuyen.

Las protecciones son funciones implementadas en código; no certifican seguridad ni precisión.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
