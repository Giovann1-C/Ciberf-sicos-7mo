# Resumen técnico para IEEE — Instrumentación, electrónica y BOM

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

Cuatro CHP 42GP-775, 24 V, i=49, 165 rpm de salida; dos RoboClaw 2×45 A, firmware 4.4.9. Batería LiFePO4 24 V/20 Ah nominal (480 Wh); encoders de cuadratura con 4096 ticks/vuelta provisional. Dos FRDM-A-S32K344 independientes: ruedas y brazo. El README del 30/11 reporta RPLIDAR A1, Logitech C270, sensor de fuerza MF01 y cuatro GIM8108-48 con servo MG996. La guía de IMU se titula MPU-6050 (GY-521) pese a llamarse imu-bno055.md; confirmar placa física.

**Pendiente:** esquemático final, alimentación NUC/brazo, fichas técnicas verificadas, calibraciones, medición de ticks y consumo.

## Fuentes
- [proyecto-reto/06-documentacion/datos-moma-articulo/README.md](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/imu-bno055.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/imu-bno055.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/hechos-frdm-a-s32k344.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/hechos-frdm-a-s32k344.md)
- [proyecto-reto/02-proveeduria/catalogo-materiales.csv](../proyecto-reto/02-proveeduria/catalogo-materiales.csv)
- [Índice de fuentes](INDICE_FUENTES.md)
