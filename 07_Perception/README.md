# 07 — Percepción y agarre

## Alcance del área

Cámara Logitech C270 calibrada, detector YOLO11n ONNX y estimación espacial mediante diámetro conocido y ancho aparente. GitHub conserva el modelo part_v1.onnx, código de detección y calibración. La revisión del respaldo indica Z fija 0.565 m, ajuste X 0.030 m y preagarre 0.050 m.

## Guía de archivos

| Documento | Acceso |
|---|---|
| Percepción y agarre | [Abrir](moma-percepcion-agarre.md) |
| Modelo y detector | [Abrir](../MOMA_FILI/src/moma_vision/) |
| Calibración de cámara | [Abrir](../MOMA_FILI/src/moma_camera/config/c270.yaml) |
| Diseño anterior | [Abrir](vision-diseno-inicial.md) |
| Fuentes e inventario histórico | [Índice](INDICE_FUENTES.md) |
| Síntesis para el artículo | [IEEE](RESUMEN_IEEE.md) |

## Criterio de interpretación

La estimación de pose no equivale a inspección dimensional Cognex; métricas de entrenamiento y repetibilidad solo con dataset y ensayos.

[Inicio del repositorio](../README.md) · [Cierre documental del proyecto](../11_PMI/08-cierre/README.md)
