"""Nodo part_detector: encuentra la pieza con la camara del brazo y da su punto en el chasis.

Solo trabaja cuando se le pide (para no cargar la NUC):
  Servicio /part/locate (std_srvs/Trigger), con el brazo QUIETO:
    junta 'muestras' detecciones de imagenes nuevas, calcula el punto de cada una y las promedia.
    success=True  -> message = "x=... y=... z=... std_mm=sx,sy,sz n=N"   (metros, marco amr_base_link)
    success=False -> message = motivo (sin pieza, el brazo se movio, sin camara, ...)
  Publica (solo al terminar una busqueda buena):
    /part/point  (geometry_msgs/PointStamped, amr_base_link, se queda guardado para quien se conecte despues)
    /part/marker (visualization_msgs/Marker: esfera en el punto, para RViz)
    /part/image  (sensor_msgs/Image: ultima imagen con el recuadro dibujado)

Punto de la pieza (un cilindro; igual que ~/moma_dataset/herramientas/coordenada_cilindro.py, ya medido 2-5 cm de error):
  1. YOLO (models/part_v1.onnx, onnxruntime) -> recuadro de mayor confianza.
  2. Quita la distorsion del lente (/camara/camera_info) en el centro y en las dos orillas del recuadro.
  3. Distancia al eje del cilindro: Z = diametro / ancho_normalizado; punto en camera_optical_frame
     = (x_n * Z, y_n * Z, Z). Es el eje del cilindro a media altura de la parte visible.
  4. Lo pasa a amr_base_link con la TF en vivo (robot_state_publisher + /joint_states del brazo): ya no hay que
     dar los angulos a mano.
"""
import math
import os
import threading
import time

import cv2
import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PointStamped
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup, ReentrantCallbackGroup
from rclpy.duration import Duration
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image
from std_srvs.srv import Trigger
from tf2_ros import Buffer, TransformListener
from visualization_msgs.msg import Marker

from moma_vision.detector import DetectorPieza


def cuaternion_a_matriz(q):
    x, y, z, w = q.x, q.y, q.z, q.w
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class PartDetector(Node):
    def __init__(self):
        super().__init__('part_detector')
        p = self.declare_parameter
        p('modelo', os.path.join(get_package_share_directory('moma_vision'), 'models', 'part_v1.onnx'))
        p('diametro', 0.029)            # m, diametro de la pieza (es un cilindro)
        p('muestras', 30)               # detecciones que se promedian
        p('confianza', 0.5)
        p('tiempo_max_s', 40.0)         # si no junta las muestras en este tiempo, falla
        p('max_mov_camara_m', 0.005)    # si la camara se mueve mas que esto durante la busqueda, falla
        p('marco', 'amr_base_link')
        p('topico_imagen', '/camara/image_raw')
        p('topico_info', '/camara/camera_info')
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.diametro = float(g('diametro'))
        self.muestras = int(g('muestras'))
        self.tiempo_max = float(g('tiempo_max_s'))
        self.max_mov = float(g('max_mov_camara_m'))
        self.marco = g('marco')

        self.detector = DetectorPieza(g('modelo'), confianza=float(g('confianza')))
        self.K = self.D = None
        self.frame_camara = None
        self.ultima = None              # (Image, n) ultima imagen recibida y su numero
        self.n_imagen = 0
        self.lock = threading.Lock()

        self.tf = Buffer(cache_time=Duration(seconds=10.0))
        TransformListener(self.tf, self)
        cb_datos = ReentrantCallbackGroup()
        self.create_subscription(Image, g('topico_imagen'), self._on_imagen, qos_profile_sensor_data,
                                 callback_group=cb_datos)
        self.create_subscription(CameraInfo, g('topico_info'), self._on_info, qos_profile_sensor_data,
                                 callback_group=cb_datos)
        guardado = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.pub_punto = self.create_publisher(PointStamped, '/part/point', guardado)
        self.pub_marker = self.create_publisher(Marker, '/part/marker', guardado)
        self.pub_imagen = self.create_publisher(Image, '/part/image', 1)
        self.create_service(Trigger, '/part/locate', self._on_locate,
                            callback_group=MutuallyExclusiveCallbackGroup())
        self.get_logger().info('Detector listo (modelo cargado). Busqueda: /part/locate')

    # ---------------- entradas ----------------
    def _on_info(self, m):
        if self.K is None:
            self.K = np.array(m.k, float).reshape(3, 3)
            self.D = np.array(m.d, float)
            self.frame_camara = m.header.frame_id
            self.get_logger().info(f'Calibracion de la camara recibida ({self.frame_camara})')

    def _on_imagen(self, m):
        with self.lock:
            self.n_imagen += 1
            self.ultima = (m, self.n_imagen)

    # ---------------- calculo ----------------
    @staticmethod
    def _a_bgr(m):
        datos = np.frombuffer(m.data, dtype=np.uint8).reshape(m.height, m.width, -1)
        if m.encoding == 'rgb8':
            return cv2.cvtColor(datos, cv2.COLOR_RGB2BGR)
        return datos.copy()

    def _punto_camara(self, caja):
        x0, y0, x1, y1 = caja
        yc = (y0 + y1) / 2
        pts = np.array([[[(x0 + x1) / 2, yc]], [[x0, yc]], [[x1, yc]]], np.float64)
        n = cv2.undistortPoints(pts, self.K, self.D).reshape(-1, 2)
        ancho = n[2, 0] - n[1, 0]
        if ancho <= 0:
            return None
        z = self.diametro / ancho
        return np.array([n[0, 0] * z, n[0, 1] * z, z])

    def _transformada(self, stamp):
        """(R, t) de camera_optical_frame a amr_base_link en el instante de la imagen (o la ultima)."""
        for t in (Time.from_msg(stamp), Time()):
            try:
                tr = self.tf.lookup_transform(self.marco, self.frame_camara, t, timeout=Duration(seconds=0.2))
                v = tr.transform.translation
                return cuaternion_a_matriz(tr.transform.rotation), np.array([v.x, v.y, v.z])
            except Exception:  # noqa: BLE001
                continue
        return None

    # ---------------- servicio ----------------
    def _on_locate(self, _req, resp):
        resp.success = False
        if self.K is None:
            resp.message = 'No llega /camara/camera_info: la camara no esta corriendo'
            return resp
        if self.ultima is None:
            resp.message = 'No llega /camara/image_raw: la camara no esta corriendo'
            return resp
        self.get_logger().info(f'Buscando la pieza ({self.muestras} detecciones; el brazo debe estar quieto)...')
        puntos, t_inicial, vista, ultimo_n, sin = [], None, None, -1, 0
        t0 = time.monotonic()
        while len(puntos) < self.muestras:
            if time.monotonic() - t0 > self.tiempo_max:
                resp.message = (f'Solo {len(puntos)} de {self.muestras} detecciones en {self.tiempo_max:.0f} s '
                                f'({sin} imagenes sin pieza). Revisa que se vea la pieza.')
                return resp
            with self.lock:
                m, n = self.ultima
            if n == ultimo_n:
                time.sleep(0.01)
                continue
            ultimo_n = n
            tr = self._transformada(m.header.stamp)
            if tr is None:
                resp.message = f'No hay TF de {self.frame_camara} a {self.marco} (¿corre robot_state_publisher?)'
                return resp
            R, t = tr
            if t_inicial is None:
                t_inicial = t
            elif np.linalg.norm(t - t_inicial) > self.max_mov:
                resp.message = 'La camara se movio durante la busqueda: deja el brazo quieto y repite'
                return resp
            vista = self._a_bgr(m)
            cajas = self.detector.detectar(vista)
            if not cajas:
                sin += 1
                continue
            pc = self._punto_camara(cajas[0][:4])
            if pc is None:
                continue
            puntos.append(R @ pc + t)
            x0, y0, x1, y1 = (int(v) for v in cajas[0][:4])
            cv2.rectangle(vista, (x0, y0), (x1, y1), (0, 255, 0), 2)

        a = np.array(puntos)
        media, desv = a.mean(axis=0), a.std(axis=0)
        resp.success = True
        resp.message = (f'x={media[0]:.4f} y={media[1]:.4f} z={media[2]:.4f} '
                        f'std_mm={desv[0] * 1000:.1f},{desv[1] * 1000:.1f},{desv[2] * 1000:.1f} n={len(puntos)}')
        self.get_logger().info(f'Pieza en {self.marco}: {resp.message} '
                               f'({time.monotonic() - t0:.1f} s, {sin} imagenes sin pieza)')
        self._publicar(media, vista, m)
        return resp

    def _publicar(self, media, vista, m):
        ahora = self.get_clock().now().to_msg()
        ps = PointStamped()
        ps.header.stamp, ps.header.frame_id = ahora, self.marco
        ps.point.x, ps.point.y, ps.point.z = (float(v) for v in media)
        self.pub_punto.publish(ps)
        mk = Marker()
        mk.header = ps.header
        mk.ns, mk.id, mk.type, mk.action = 'pieza', 0, Marker.SPHERE, Marker.ADD
        mk.pose.position = ps.point
        mk.pose.orientation.w = 1.0
        mk.scale.x = mk.scale.y = mk.scale.z = 0.04
        mk.color.r, mk.color.g, mk.color.b, mk.color.a = 1.0, 0.6, 0.0, 0.9
        self.pub_marker.publish(mk)
        if vista is not None:
            img = Image()
            img.header = m.header
            img.height, img.width = vista.shape[:2]
            img.encoding, img.step = 'bgr8', vista.shape[1] * 3
            img.data = vista.tobytes()
            self.pub_imagen.publish(img)


def main():
    rclpy.init()
    nodo = PartDetector()
    ejecutor = MultiThreadedExecutor(num_threads=3)
    ejecutor.add_node(nodo)
    try:
        ejecutor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
