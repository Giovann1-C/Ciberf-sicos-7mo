#!/usr/bin/env python3
"""moma_ir.py - Manda un objetivo x y z (metros, desde el centro del chasis; X frente, Y izquierda, Z arriba) a moma_horizontal.py.

Uso:
    python3 moma_ir.py 0.35 0.10 0.40         -> calcula y EJECUTA (gripper horizontal)
    python3 moma_ir.py 0.35 0.10 0.40 --ver   -> solo vista previa en RViz, no mueve
Requiere start.sh y nodes/moma_horizontal.py corriendo. El resultado se ve en la terminal del launch.
"""
import sys
import time

import rclpy
from geometry_msgs.msg import Point


def main():
    ver = '--ver' in sys.argv
    nums = [a for a in sys.argv[1:] if a != '--ver']
    try:
        x, y, z = (float(v) for v in nums)
    except ValueError:
        print(__doc__)
        sys.exit(1)

    rclpy.init()
    nodo = rclpy.create_node('moma_ir')
    topico = '/moma/ver' if ver else '/moma/objetivo'
    pub = nodo.create_publisher(Point, topico, 10)
    t0 = time.monotonic()
    while pub.get_subscription_count() == 0 and time.monotonic() - t0 < 5.0:
        rclpy.spin_once(nodo, timeout_sec=0.1)
    if pub.get_subscription_count() == 0:
        print('moma_horizontal no esta corriendo (lanzalo en otra terminal: python3 nodes/moma_horizontal.py).')
        sys.exit(2)
    pub.publish(Point(x=x, y=y, z=z))
    time.sleep(0.3)
    modo = 'vista previa' if ver else 'EJECUTAR'
    print(f'Enviado ({modo}): x={x} y={y} z={z}. Mira el resultado en la terminal del launch.')
    nodo.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
