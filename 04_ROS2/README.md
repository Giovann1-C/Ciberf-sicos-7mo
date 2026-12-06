# 04 · ROS 2, navegación y manipulación

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

El workspace MOMA_FILI integra nueve paquetes ROS 2 Jazzy, MoveIt 2, Nav2, EKF, AMCL, SLAM Toolbox, cámara, visión y Xbox. Los paquetes AMR_historico preservan las etapas previas de desarrollo.

<p align="center"><img src="Mapas/mapa_laboratorio.png" width="640" alt="Mapa del laboratorio"><br><sub>Mapa operativo del laboratorio; resolución 5 cm/píxel.</sub></p>

## Configuración y datos relevantes

| Función | Implementación |
|---|---|
| Manipulación | MoveIt 2, SRDF/URDF, puente FollowJointTrajectory |
| Navegación | NavFn + MPPI Omni |
| Localización | AMCL, EKF, LiDAR filtrado |
| Mapeo | SLAM Toolbox, mapa PGM/YAML 0.050 m/píxel |
| Operación | RViz, web, teclado, Xbox, rutina MQTT |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Workspace actual](../MOMA_FILI/README.md) | Manual operativo completo. |
| [Mapa del laboratorio](Mapas/README.md) | Vista de ocupación y metadatos. |
| [Integración MoMA](moma-integracion-moma-fili.md) | Componentes y configuración. |
| [MoveIt y brazo](brazo-moma-moveit-integracion.md) | Evolución de la integración. |
| [Navegación inicial](navegacion-diseno-inicial.md) | Propuesta histórica. |
| [AMR histórico](AMR_historico) | Workspaces y paquete de distribución previos. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

Las tolerancias 0.05 m y 0.05 rad son configuración de Nav2; no son precisión medida. No publicar cmd_vel simultáneamente desde navegación y teleoperación.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
