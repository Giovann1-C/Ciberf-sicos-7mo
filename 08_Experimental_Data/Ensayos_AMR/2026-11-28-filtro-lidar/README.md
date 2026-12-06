# Posición del LiDAR y filtro de los puntos del propio robot (2026-11-28)

[Inicio](../../../README.md) · [Manual del workspace](../../../MOMA_FILI/README.md) · [Firmware](../../../firmware/README.md)

El RPLIDAR A1 va bajo el techo del chasis. Parte de su barrido pega en el propio robot (perfiles del chasis,
cableado, una rueda). Esos puntos aparecerían en el mapa y Nav2 los tomaría como obstáculos pegados al robot.

## Archivos y subsecciones

| Recurso | Función |
|---|---|
| [laser_filter.yaml](../../../MOMA_FILI/src/moma_bringup/config/laser_filter.yaml) | Configuración del filtro (caja del contorno del robot). |
| [moma_chassis.urdf.xacro](../../../MOMA_FILI/src/moma_chassis_description/urdf/moma_chassis.urdf.xacro) | Posición del LiDAR (`laser_joint`). |

## Posición en el URDF

Medida en el robot: el borde del disco del LiDAR queda a **5.5 cm** de la cara interior del perfil delantero.

| | Valor |
|---|---|
| x | 0.2819 (perfil, CAD) − 0.055 (medido) − 0.035 (radio del disco) = **0.1919 m** |
| y | 0 (centrado) |
| z | 0.0832 m sobre el eje de las ruedas |
| giro | 180° (el 0° del A1 apunta hacia su motor, que va hacia atrás) |

`laser_joint` en `moma_chassis.urdf.xacro`. (El valor anterior, 0.2469 m, suponía el disco pegado al perfil.)

## Lo que ve del propio robot

40 barridos con el robot quieto, convertidos al marco del chasis (`amr_base_link`) con la posición nueva:

| Lo que detecta | Izquierda (y +) | Derecha (y −) |
|---|---|---|
| Perfiles delanteros | x +0.14, y +0.18 | x +0.14, y −0.18 |
| Perfiles de en medio | x −0.12 a −0.14, y +0.17 | x −0.12 a −0.14, y −0.18 |
| Perfiles traseros | x −0.275, y +0.13 | x −0.28, y −0.13 |
| Cable del centro | x +0.02, y 0 (a 17 cm del LiDAR) | |
| Rueda trasera izquierda | hasta x −0.25, y +0.21 | |

- Los seis perfiles salen en pares simétricos izquierda/derecha con menos de 1 cm de diferencia: la posición
  y el giro del LiDAR en el URDF son correctos.
- Despejado: ~155° continuos al frente (de −100° a +55°).
- **Todos** los puntos del propio robot caen dentro del contorno del robot que usa Nav2 (0.684 × 0.465 m) y
  ninguno queda justo afuera.

## Filtro

`laser_filters`, `LaserScanBoxFilter` (configuración: `MOMA_FILI/src/moma_bringup/config/laser_filter.yaml`):
quita los puntos dentro de la caja x ±0.342 m, y ±0.2325 m (el contorno del robot) en `amr_base_link`.
Entra `/scan`, sale `/scan_filtered`, que usan Nav2 (obstáculos), slam_toolbox (mapeo) y AMCL (localización).

## Comprobación con el LiDAR real

30 barridos de cada tópico, robot quieto:

| Tópico | Puntos dentro del contorno del robot (por barrido) | Puntos fuera (por barrido) |
|---|---|---|
| `/scan` (sin filtro) | 45.8 | 527.4 |
| `/scan_filtered` | **0.0** | **527.4** |

El filtro quita todos los puntos del propio robot y no quita ninguno del entorno. Se confirmó también a la
vista en RViz (perfiles, cable y rueda desaparecen en `/scan_filtered`).
