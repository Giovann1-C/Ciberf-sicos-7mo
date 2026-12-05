# Resumen técnico para IEEE — ROS 2, navegación y manipulación

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El README de 30/11 reporta Intel NUC Ubuntu 24.04, ROS 2 Jazzy, Nav2 MPPI omnidireccional, EKF, slam_toolbox, AMCL y MoveIt 2. Se reporta calibración física 28/11 y mapeo/navegación física 30/11, sin campaña cuantitativa adjunta en esa fuente. El seguimiento de 4/11 documenta navegación simulada (5/5 corridas en escenario con pilares; 3/3 en NUC), no evidencia de navegación física. El workspace AMR y las copias de distribución no deben trocearse.

**Pendiente:** subir versión de NUC realmente ejecutada, mapas reales, rosbag/logs, parámetros Nav2/EKF, URDF y MoveIt del brazo, pruebas reproducibles. La documentación anterior menciona S32K312; etiquetarla histórica.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [04_ROS2/AMR_historico/navegacion/seguimiento-fases.md](../04_ROS2/AMR_historico/navegacion/seguimiento-fases.md)
- [04_ROS2/AMR_historico/navegacion/guia-nuc-ros2.md](../04_ROS2/AMR_historico/navegacion/guia-nuc-ros2.md)
- [04_ROS2/AMR_historico/navegacion/amr_ws/src/amr_description/cad/README.md](../04_ROS2/AMR_historico/navegacion/amr_ws/src/amr_description/cad/README.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Intel NUC con Ubuntu 24.04 y ROS 2 Jazzy. MoveIt 2 planifica el brazo, Nav2/MPPI navega, SLAM/AMCL y EKF sustentan la localización. El workspace en GitHub contiene los paquetes de descripción, bringup, visión, ruedas y MoveIt. El respaldo posterior añade Xbox, teclado, arranque simplificado y coordinación MQTT.

No afirmar que el paquete nuevo Xbox ni los scripts nuevos están publicados hasta que se incorporen; la navegación y la teleoperación no deben publicar órdenes simultáneamente.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
