# Entrenamiento y validación del detector de la pieza (YOLO11n)

[Inicio de FiLi](../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../MOMA_FILI/src/moma_vision/README.md)

Detector de la pieza cilíndrica que usa la cámara del brazo (Logitech C270). En el robot corre como el nodo
`part_detector` del paquete `moma_vision` (`MOMA_FILI/src/moma_vision`), con el modelo exportado a ONNX
(`models/part_v1.onnx`).

## Archivos y subsecciones

| Recurso | Función |
|---|---|
| [dataset.yaml](dataset.yaml) | Configuración del dataset (rutas y clase). |
| [parametros-entrenamiento.yaml](parametros-entrenamiento.yaml) | Todos los parámetros del entrenamiento. |
| [metricas-por-epoca.csv](metricas-por-epoca.csv) | Pérdidas y métricas de validación de cada época. |
| [figuras/curvas-entrenamiento.png](figuras/curvas-entrenamiento.png) | Curvas de pérdida y métricas por época. |
| [figuras/matriz-confusion.png](figuras/matriz-confusion.png) | Matriz de confusión en validación. |
| [figuras/curva-precision-recall.png](figuras/curva-precision-recall.png) | Curva precisión–recall en validación. |
| [figuras/curva-f1.png](figuras/curva-f1.png) | Curva F1 contra umbral de confianza. |
| [figuras/distribucion-etiquetas.jpg](figuras/distribucion-etiquetas.jpg) | Distribución de posición y tamaño de las etiquetas. |
| [figuras/validacion-etiquetas.jpg](figuras/validacion-etiquetas.jpg) | Lote de validación con las etiquetas. |
| [figuras/validacion-prediccion.jpg](figuras/validacion-prediccion.jpg) | Mismo lote con la predicción del modelo. |
| [Modelo en el robot](../../MOMA_FILI/src/moma_vision/models/part_v1.onnx) | Modelo ONNX que usa el nodo `part_detector`. |

## Dataset

| Dato | Valor |
|---|---|
| Imágenes | 202 fotos tomadas con la C270 del robot, 640 × 480 |
| Clases | 1 (`cilindro`) |
| Etiquetado | recuadros revisados a mano, una etiqueta por cilindro visible |
| Casos | pieza completa a varias distancias, pieza cortada en el borde de la imagen, imágenes vacías (sin pieza) y otros objetos |
| División | 167 entrenamiento / 35 validación (validación fija: una toma de cada condición, 3 cortadas, 2 vacías y 3 con otros objetos) |

Configuración del dataset: [`dataset.yaml`](dataset.yaml).

## Entrenamiento

```
yolo detect train model=yolo11n.pt data=yolo/cilindro.yaml imgsz=640 epochs=100 batch=16
```

- Modelo base: YOLO11n (preentrenado), 100 épocas, imagen de 640, lote de 16, optimizador automático.
- Se conservó la **época 81** (`best.pt`), la de mejor métrica combinada en validación.
- Todos los parámetros: [`parametros-entrenamiento.yaml`](parametros-entrenamiento.yaml). Métricas por época: [`metricas-por-epoca.csv`](metricas-por-epoca.csv).

| Métrica (validación, época 81) | Valor |
|---|---|
| Precisión | 0.998 |
| Recall | 1.000 |
| mAP@0.5 | 1.000 |
| mAP@0.5:0.95 | 0.887 |

![Curvas de entrenamiento](figuras/curvas-entrenamiento.png)

| Matriz de confusión | Curva precisión–recall |
|---|---|
| ![](figuras/matriz-confusion.png) | ![](figuras/curva-precision-recall.png) |

Ejemplo de validación (izquierda: etiquetas; derecha: predicción):

| Etiquetas | Predicción |
|---|---|
| ![](figuras/validacion-etiquetas.jpg) | ![](figuras/validacion-prediccion.jpg) |

## Validación propia (las 35 imágenes de validación)

| Prueba | Resultado |
|---|---|
| Cilindros detectados | 33 de 33 |
| Falsos positivos en imágenes vacías | 0 |
| Coincidencia de los recuadros con las etiquetas (IoU promedio) | 0.92 |
| Error en el ancho del recuadro (de él sale la distancia) | 1.7 px en promedio |

**Distancia:** la distancia a la pieza se calcula con el ancho del recuadro y el diámetro conocido de la pieza
(29 mm), corrigiendo la distorsión del lente con la calibración de la cámara. Medida contra cinta métrica:
error de **2 a 5 cm**.

## Modelo en el robot (ONNX + onnxruntime)

La NUC no tiene GPU. El modelo se exportó a ONNX (`imgsz=640`, `opset=12`, simplificado) y corre con
`onnxruntime` en CPU. (OpenCV 4.6, el que trae ROS 2 Jazzy, no puede correr YOLO11: no soporta su capa de
atención.)

Comparación del modelo ONNX contra `best.pt` en las mismas 35 imágenes:

| Prueba | Resultado |
|---|---|
| Detecciones | idénticas en las 35 imágenes |
| Coincidencia de recuadros (IoU) | mínimo 0.987, promedio 0.997 |
| Diferencia en el ancho del recuadro | máximo 0.35 px |
| Diferencia en la confianza | máximo 0.013 |
| Tiempo por imagen | 45 ms en la laptop de desarrollo · 86 ms en la NUC (i3-7100U, 2 hilos) |

Punto de la pieza en el chasis calculado por el nodo del robot contra la herramienta original de desarrollo
(misma imagen y misma pose del brazo): diferencia de 0.8 / 2.4 / 0.3 mm en x / y / z.
