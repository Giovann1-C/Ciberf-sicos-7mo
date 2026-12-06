# Navegación

[Inicio de FiLi](../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../MOMA_FILI/README.md)

> **Contexto de la revisión del 5/12/2026:** Workspace histórico de desarrollo de navegación; la entrega integrada del robot está en MOMA_FILI. No combinar ambos workspaces.


## Alcance
SLAM, planeación de trayectorias, acoplamiento por AprilTag y máquina de estados de misión del AMR.

## Regla de diseño
Requiere el cómputo supervisor con Linux. El S32K312 no ejecuta ROS 2.

## Tecnología
Python / C++ con ROS 2 Jazzy

## Guía
[guia-nuc-ros2.md](guia-nuc-ros2.md): rol de la NUC, enlaces, protocolo serie con el MCU y fases de programación.

## Responsable
⬜ _por asignar_

## Estado
Carpeta creada el 2026-09-04. Desde 2026-11-04 hay un workspace ROS 2 Jazzy en `amr_ws/`:
- `amr_bridge`: protocolo serie con el S32K312, cinemática mecanum, odometría y un **MCU falso** (19 pruebas unitarias pasan en WSL).
- `amr_description`: URDF/xacro con medidas **provisionales** (confirmar con el CAD).
- `amr_bringup`: launch y parámetros. `ros2 launch amr_bringup fake.launch.py` corre todo sin hardware.
- `amr_sim` + `amr_navigation`: LiDAR falso sobre un mapa y Nav2 omnidireccional. `ros2 launch amr_navigation sim.launch.py` y luego `ros2 run amr_mission go_to --x 5 --y 3 --init 1 1 0`.
- `amr_mission`: máquina de estados de misión y control de acoplamiento (con pruebas). Ver [seguimiento-fases.md](seguimiento-fases.md).
- `nuc/`: scripts de la fase 0 para la NUC (sintaxis revisada, sin correr en la NUC real).

Falta: probar con el S32K312 real, calibrar odometría, LiDAR, SLAM, Nav2, docking.

## Convenciones
- Nombres de archivo en `kebab-case`, sin acentos ni espacios.
- Cada entrega de código incluye su prueba mínima y una nota de cómo ejecutarla.
- Las dependencias externas se declaran en el README de este módulo, no se asumen.
