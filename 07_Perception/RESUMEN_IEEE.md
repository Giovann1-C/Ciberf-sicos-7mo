# Resumen técnico para IEEE — Percepción y procesamiento de información

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El README del 30/11 reporta YOLO11n ONNX en CPU y cámara C270 para localizar piezas. El árbol MOMA_FILI contiene el modelo ONNX, código detector y calibración C270; se dispone del registro de entrenamiento y métricas por época, pero no de las imágenes y etiquetas completas ni perfiles Cognex. Distinguir detección visual, estimación de pose y clasificación dimensional.

**Pendiente:** código/modelo autorizado, dataset, procedencia, calibración, métricas, criterios pass/fail, perfiles y método de transferencia de coordenadas. No atribuir resultados de entrenamiento inexistentes.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [07_Perception/Diseno_historico/README.md](../07_Perception/Diseno_historico/README.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Cámara Logitech C270 calibrada, detector YOLO11n ONNX y estimación espacial mediante diámetro conocido y ancho aparente. GitHub conserva el modelo part_v1.onnx, código de detección y calibración. La revisión del respaldo indica Z fija 0.565 m, ajuste X 0.030 m y preagarre 0.050 m.

La estimación de pose no equivale a inspección dimensional Cognex; métricas de entrenamiento y repetibilidad solo con dataset y ensayos.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).

## Evidencia incorporada el 5/12/2026

[Entrenamiento YOLO11n](Entrenamiento_YOLO/README.md): 202 imágenes reportadas, 167 entrenamiento y 35 validación. El CSV de 100 épocas confirma mAP50–95 de 0.88688 en la época 81. La validación reporta 33/33 cilindros y 86 ms/imagen en NUC; no constituye una campaña independiente.
