# 02 · Electrónica, potencia e instrumentación

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

La arquitectura usa dos FRDM-A-S32K344 independientes y una Intel NUC. El brazo usa cuatro GIM8108 con electrónica y encoder integrados; la base usa cuatro CHP 42GP-775 y dos RoboClaw. El sistema registra la batería mediante el estado de ruedas. La guía histórica de IMU no identifica necesariamente el sensor actual: el firmware recibido detecta MPU-6500.



## Configuración y datos relevantes

| Elemento | Configuración |
|---|---|
| Alimentación | LiFePO4 24 V / 20 Ah nominal |
| NUC | Ubuntu 24.04, ROS 2 Jazzy |
| Brazo | CAN, PWM PTB13, ADC PTD1 |
| Base | UART binario 230400; RoboClaw 115200 |
| Sensores | RPLIDAR A1, C270, MF01, IMU y encoders |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Instrumentación del brazo](brazo-moma-instrumentacion.md) | Actuadores, sensores y señales. |
| [BOM y proveeduría](bom-y-proveeduria.md) | Componentes y registros. |
| [Arquitectura inicial](arquitectura-computo-diseno-inicial.md) | Propuesta histórica de cómputo. |
| [Inventario de configuración](../11_PMI/08-cierre/inventario-configuracion.md) | Configuración al cierre. |
| [Firmware y conexiones](../firmware/README.md) | Pines, puertos y precauciones. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

La tensión nominal y la capacidad del catálogo no acreditan autonomía; el sensor resistivo no es una medición calibrada de fuerza. Confirmar distribución eléctrica, alimentación del servo/NUC y marcado físico de IMU.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
