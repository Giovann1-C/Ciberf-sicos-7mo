"""Detector de la pieza con el modelo YOLO11n exportado a ONNX, corriendo en onnxruntime (CPU).

No usa ROS ni ultralytics: numpy, OpenCV (solo para escalar la imagen y el NMS) y onnxruntime.
onnxruntime va en el entorno aparte vision_env/ de esta carpeta (OpenCV 4.6 de ROS NO puede correr YOLO11: no soporta
su capa de atencion).
Modelo: models/part_v1.onnx = best.pt de ~/moma_dataset/runs/detect/entrenamientos/cilindro_v1
(exportado 2026-11-30: imgsz 640, opset 12, simplificado con onnxslim).

Mismo pre y post proceso que ultralytics:
  - letterbox: escala para que el lado mayor quede en 640, rellena con gris (114) centrado; BGR -> RGB; /255
  - salida (1, 5, 8400): cx, cy, w, h, confianza (una sola clase)
  - umbral de confianza y NMS (IoU 0.7), y regresa las cajas en pixeles de la imagen original
"""
import cv2
import numpy as np
import onnxruntime as ort

TAM = 640


class DetectorPieza:
    def __init__(self, ruta_onnx, confianza=0.5, iou_nms=0.7):
        opciones = ort.SessionOptions()
        opciones.intra_op_num_threads = 2          # la NUC tiene 4 nucleos: no acaparar todos
        self.red = ort.InferenceSession(ruta_onnx, sess_options=opciones, providers=['CPUExecutionProvider'])
        self.entrada = self.red.get_inputs()[0].name
        self.confianza = confianza
        self.iou_nms = iou_nms

    def detectar(self, imagen_bgr):
        """Lista de (x0, y0, x1, y1, confianza) en pixeles de la imagen, de mayor a menor confianza."""
        alto, ancho = imagen_bgr.shape[:2]
        esc = min(TAM / alto, TAM / ancho)
        nuevo_ancho, nuevo_alto = int(round(ancho * esc)), int(round(alto * esc))
        dx, dy = (TAM - nuevo_ancho) / 2, (TAM - nuevo_alto) / 2
        img = imagen_bgr
        if (nuevo_ancho, nuevo_alto) != (ancho, alto):
            img = cv2.resize(img, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_LINEAR)
        arriba, abajo = int(round(dy - 0.1)), int(round(dy + 0.1))
        izq, der = int(round(dx - 0.1)), int(round(dx + 0.1))
        img = cv2.copyMakeBorder(img, arriba, abajo, izq, der, cv2.BORDER_CONSTANT, value=(114, 114, 114))
        blob = cv2.dnn.blobFromImage(img, 1 / 255.0, (TAM, TAM), swapRB=True, crop=False)
        salida = self.red.run(None, {self.entrada: blob})[0][0].T     # (8400, 5)
        conf = salida[:, 4]
        sel = conf >= self.confianza
        if not np.any(sel):
            return []
        cx, cy, w, h = (salida[sel, k] for k in range(4))
        conf = conf[sel]
        cajas_xywh = np.stack([cx - w / 2, cy - h / 2, w, h], axis=1)
        idx = cv2.dnn.NMSBoxes(cajas_xywh.tolist(), conf.tolist(), self.confianza, self.iou_nms)
        resultado = []
        for i in np.array(idx).flatten():
            x, y, bw, bh = cajas_xywh[i]
            x0 = (x - izq) / esc
            y0 = (y - arriba) / esc
            x1 = (x + bw - izq) / esc
            y1 = (y + bh - arriba) / esc
            resultado.append((float(np.clip(x0, 0, ancho)), float(np.clip(y0, 0, alto)),
                              float(np.clip(x1, 0, ancho)), float(np.clip(y1, 0, alto)), float(conf[i])))
        return sorted(resultado, key=lambda r: -r[4])
