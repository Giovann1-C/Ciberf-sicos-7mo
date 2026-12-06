# Resumen técnico para IEEE — Interfaces y comunicaciones

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El README actualizado identifica Packet Serial NXP ruedas–RoboClaw 115200 baud; NUC–FRDM de ruedas 230400 baud; NUC–FRDM del brazo 115200 baud y CAN para GIM8108. El código amr_proto y protocol.py aporta ejemplos de tramas; comparar contra firmware instalado. La revisión del 5/12 incorpora el puente y aporta el contrato MQTT de FiLi, no la configuración del broker ni el programa Optix.

**Pendiente:** tabla de enlaces reales, formatos, QoS, timeouts, ACK, latencia, recuperación y seguridad. No subir credenciales, claves o identificadores internos innecesarios.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/core/amr_proto.h](../03_Embedded/AMR/control/firmware-frdm-s32k344/core/amr_proto.h)
- [06_Communications/Diseno_historico/README.md](../06_Communications/Diseno_historico/README.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

UART NUC–brazo a 115200; NUC–ruedas a 230400 nominal en el puente ROS y configuración generada del respaldo. RoboClaw por Packet Serial independiente; CAN para GIM8108; I²C para IMU. MQTT QoS 1 vincula FiLi y Optix. No compartir credenciales, claves ni configuraciones privadas.

Distinguir valores nominales, valores generados y latencia medida; no existen aquí series de latencia extremo a extremo.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
