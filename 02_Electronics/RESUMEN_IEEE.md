# Resumen técnico para IEEE — Instrumentación, electrónica y BOM

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

Cuatro CHP 42GP-775, 24 V, i=49, 165 rpm de salida; dos RoboClaw 2×45 A, firmware 4.4.9. Batería LiFePO4 24 V/20 Ah nominal (480 Wh); encoders de cuadratura con 4096 ticks/vuelta provisional. Dos FRDM-A-S32K344 independientes: ruedas y brazo. El README del 30/11 reporta RPLIDAR A1, Logitech C270, sensor de fuerza MF01 y cuatro GIM8108-48 con servo MG996. La guía de IMU se titula MPU-6050 (GY-521) pese a llamarse imu-bno055.md; la guía es histórica; el firmware recibido identifica MPU-6500 (WHO_AM_I 0x70); confirmar placa física.

**Pendiente:** esquemático final, alimentación NUC/brazo, fichas técnicas verificadas, calibraciones, medición de ticks y consumo.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/docs/imu-bno055.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/docs/imu-bno055.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/docs/hechos-frdm-a-s32k344.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/docs/hechos-frdm-a-s32k344.md)
- [11_PMI/02-proveeduria/catalogo-materiales.csv](../11_PMI/02-proveeduria/catalogo-materiales.csv)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Dos FRDM-A-S32K344, cuatro motores GIM8108-48 para el brazo, cuatro CHP 42GP-775 y dos RoboClaw para la base. Batería LiFePO4 nominal 24 V/20 Ah; Intel NUC, RPLIDAR A1, C270 y sensor de fuerza MF01. El firmware del respaldo identifica MPU-6500 (WHO_AM_I 0x70); confirmar el marcado físico. La lectura de batería se integra en el protocolo de ruedas.

La alimentación y calibraciones físicas se documentan cuando exista evidencia; no confundir stock administrativo con hardware instalado.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
