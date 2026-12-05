# 04 — ROS 2, navegación y manipulación

## Alcance del área

Intel NUC con Ubuntu 24.04 y ROS 2 Jazzy. MoveIt 2 planifica el brazo, Nav2/MPPI navega, SLAM/AMCL y EKF sustentan la localización. El workspace en GitHub contiene los paquetes de descripción, bringup, visión, ruedas y MoveIt. La revisión del 5/12 incorpora Xbox, teclado, arranque simplificado y coordinación MQTT.

## Guía de archivos

| Documento | Acceso |
|---|---|
| Workspace publicado | [Abrir](../MOMA_FILI/) |
| Control Xbox | [Paquete](../MOMA_FILI/src/moma_xbox/) |
| FactoryTalk Optix | [Puente MQTT](../MOMA_FILI/tools/optix_rutina.py) |
| Integración MoMA | [Abrir](moma-integracion-moma-fili.md) |
| MoveIt | [Abrir](filiberto-moveit-integracion.md) |
| Mapa del laboratorio | [Abrir](Mapas/README.md) |
| Revisión de la NUC | [Abrir](../09_Documentation/actualizacion-respaldos-2026-12-05.md) |
| Fuentes e inventario histórico | [Índice](INDICE_FUENTES.md) |
| Síntesis para el artículo | [IEEE](RESUMEN_IEEE.md) |

## Criterio de interpretación

Se incorporaron los fuentes seleccionados; la navegación y la teleoperación no deben publicar órdenes simultáneamente.

[Inicio del repositorio](../README.md) · [Cierre documental del proyecto](../11_PMI/08-cierre/README.md)
