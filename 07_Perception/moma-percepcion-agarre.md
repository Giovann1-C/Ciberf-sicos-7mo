# Percepción visual y agarre

El nodo [part_detector.py](../MOMA_FILI/src/moma_vision/moma_vision/part_detector.py) emplea cámara calibrada C270 y modelo YOLO11n ONNX [part_v1.onnx](../MOMA_FILI/src/moma_vision/models/part_v1.onnx), ya existente en el repositorio central. Declara diámetro de cilindro 0.029 m y 30 muestras; estima profundidad a partir de ancho aparente normalizado (Z = diámetro/ancho normalizado) y transforma el punto al marco amr_base_link. Servicio /part/locate; tópicos /part/point, /part/marker y /part/image. README reporta error de distancia 2–5 cm y error de reproyección de cámara ~0.35 px; no hay aquí series originales, condiciones o incertidumbre. [Calibración](../MOMA_FILI/src/moma_camera/config/c270.yaml).

La rutina de agarre usa preagarre, aproximación recta, cierre y elevación; el README describe protección frente a desplazamiento del chasis desde la búsqueda. [vision.py](../MOMA_FILI/tools/vision.py) y [ruta.py](../MOMA_FILI/tools/ruta.py). No afirmar tasa de éxito ni alcance general a piezas de geometría distinta.

El [firmware de gripper](../firmware/Tlaloc_Cobot/src/gripper.c) usa PWM, ADC y umbral con histéresis: tres lecturas consecutivas para detectar agarre o pérdida, re-apriete limitado; período nominal 8 ms, rango 0–81°. Magnitud ADC no es fuerza calibrada en N. Fuente [README de firmware](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/firmware/README.md). 

Pendientes: dataset/modelo y licencia, evaluación de detector (precision, recall y métricas según datos), calibración y registros de pose, verificación agarre con instrumento, profilometría y clasificación industrial. No confundir detector de pieza con clasificador dimensional.

[Fuente e inventario](../09_Documentation/integracion-tecnica/README.md)
