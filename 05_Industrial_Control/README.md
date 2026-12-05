# 05 · Automatización industrial y coordinación de celda

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

MoMA entrega piezas a una estación para inspección dimensional UR3/Cognex y clasificación Kinova sobre riel. La NUC implementa MQTT con FactoryTalk Optix; el PLC Allen-Bradley y los equipos externos pertenecen a la coordinación industrial reportada. La alimentación CNC Haas se excluyó del alcance experimental actual.



## Configuración y datos relevantes

| Interfaz | Función |
|---|---|
| Optix → MoMA | Inicio/detención de rutina |
| MoMA → Optix | Conexión, paso, ciclos, respuesta y PiezaEntregada |
| PLC / UR3 / Cognex / Kinova | Inspección y clasificación externas; programas no aportados |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Puente MQTT](../MOMA_FILI/tools/optix_rutina.py) | Implementación publicada del extremo NUC. |
| [Contrato de comunicaciones](../06_Communications/contrato-interfaces-moma.md) | Tópicos, QoS y protocolo. |
| [Rutina local](../MOMA_FILI/tools/ruta.py) | Recogida, transporte, depósito y retorno. |
| [Coordinación CNC inicial](coordinacion-cnc-diseno-inicial.md) | Antecedente fuera de alcance actual. |
| [Cambios de alcance](../09_Documentation/cambios-alcance-pmi.md) | CC-001 y otras decisiones. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

Los archivos prueban la implementación del extremo MoMA; no sustituyen programas PLC, exportaciones Optix o registros de la estación externa. No atribuir tiempos ni exactitud de inspección.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
