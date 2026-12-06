# 06 · Comunicaciones e interfaces

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

El sistema distingue protocolos seriales, buses de actuadores y la coordinación de alto nivel. Las dos NXP son independientes y la inferior utiliza el doble de baud rate que la superior.



## Configuración y datos relevantes

| Enlace | Formato |
|---|---|
| NUC ↔ brazo superior | UART 115200, strings TRJ/STATUS/GRIP |
| NUC ↔ AMR inferior | UART 230400, tramas binarias AA 55 |
| NXP superior ↔ GIM8108 | CAN, IDs 0x01–0x04 |
| NXP inferior ↔ RoboClaw | Packet Serial, LPUART4 y 11, 115200 nominal |
| NXP inferior ↔ IMU | I²C |
| NUC ↔ Optix | MQTT QoS 1, JSON |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Contrato actual](contrato-interfaces-moma.md) | Formatos, tópicos, velocidades y control de versiones. |
| [UART/CAN histórico](brazo-moma-uart-can.md) | Evolución del brazo. |
| [Diseño histórico](Diseno_historico) | Propuestas iniciales. |
| [Protocolo AMR](../firmware/Motores_AMR_IMU/src/amr_proto.h) | Tipos de tramas. |
| [Puente ruedas](../MOMA_FILI/src/moma_wheels/moma_wheels/wheel_bridge.py) | Codificación y telemetría ROS. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

Los formatos y frecuencias son verificables en código; latencia y pérdidas extremo a extremo no se han caracterizado. Credenciales y rutas seriales privadas permanecen locales.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
