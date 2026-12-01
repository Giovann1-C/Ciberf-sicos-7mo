# Resumen técnico para IEEE — Firmware y control embebido

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El directorio control/firmware-frdm-s32k344 contiene núcleo modular, HAL, configuración, protocolo, IMU, herramientas de diagnóstico y pruebas POSIX. Mantener íntegro. Los paquetes de distribución contienen copias, algunas diferentes: no mezclar versiones. El README del 30/11 identifica firmware de ruedas Motores_AMR_IMU con PI a 100 Hz y firmware de brazo Tláloc V3.1-NC; no se confirma que esas versiones exactas estén completas.

**Pendiente:** exportar código exacto que corre en ambas FRDM, configuración S32DS/RTD, identificar commit, verificar período real, estados y límites. Teleop ESP32 figura como código no probado el 21/11 en su LEEME.

## Fuentes
- [proyecto-reto/06-documentacion/datos-moma-articulo/README.md](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/etapas-control-motores.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/etapas-control-motores.md)
- [proyecto-reto/08-software/control/esp32-control-remoto/LEEME.md](../proyecto-reto/08-software/control/esp32-control-remoto/LEEME.md)
- [Índice de fuentes](INDICE_FUENTES.md)
