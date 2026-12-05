# 06 — Interfaces y comunicaciones

## Alcance del área

UART NUC–brazo a 115200; NUC–ruedas a 230400 nominal en el puente ROS y configuración generada del respaldo. RoboClaw por Packet Serial independiente; CAN para GIM8108; I²C para IMU. MQTT QoS 1 vincula MoMA y Optix. No compartir credenciales, claves ni configuraciones privadas.

## Guía de archivos

| Documento | Acceso |
|---|---|
| Contrato de interfaces | [Abrir](contrato-interfaces-moma.md) |
| UART y CAN del brazo | [Abrir](filiberto-uart-can.md) |
| Diseño histórico | [Abrir](Diseno_historico/) |
| Revisión de fuentes | [Abrir](../09_Documentation/actualizacion-respaldos-2026-12-05.md) |
| Fuentes e inventario histórico | [Índice](INDICE_FUENTES.md) |
| Síntesis para el artículo | [IEEE](RESUMEN_IEEE.md) |

## Criterio de interpretación

Distinguir valores nominales, valores generados y latencia medida; no existen aquí series de latencia extremo a extremo.

[Inicio del repositorio](../README.md) · [Cierre documental del proyecto](../11_PMI/08-cierre/README.md)
