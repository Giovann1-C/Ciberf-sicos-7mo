# 07 · Percepción visual y manipulación

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

El detector YOLO11n ONNX procesa imágenes de la C270, estima profundidad a partir del diámetro conocido del cilindro y transforma el objetivo al marco amr_base_link. El solver horizontal y MoveIt planifican la aproximación; el gripper confirma contacto.



## Configuración y datos relevantes

| Parámetro del código | Valor |
|---|---:|
| Diámetro conocido | 0.029 m |
| Muestras objetivo del detector | 30 |
| Altura fija de agarre | 0.565 m |
| Corrección X | 0.030 m |
| Preagarre / paso / fondo | 0.050 / 0.030 / 0.005 m |
| Avance del centro de dedos | 0.095 m |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Percepción y agarre](moma-percepcion-agarre.md) | Modelo, método y limitaciones. |
| [Detector ONNX](../MOMA_FILI/src/moma_vision) | Código y modelo. |
| [Calibración C270](../MOMA_FILI/src/moma_camera/config/c270.yaml) | Parámetros intrínsecos. |
| [Rutina visual](../MOMA_FILI/tools/vision.py) | Parámetros y estados actuales. |
| [IK horizontal](../MOMA_FILI/nodes/moma_horizontal.py) | Restricción de orientación. |
| [Diseño histórico](Diseno_historico) | Antecedentes. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

Los parámetros son configuración, no errores medidos. No se recuperó dataset ni métricas de entrenamiento. La localización de piezas no sustituye inspección dimensional Cognex.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
