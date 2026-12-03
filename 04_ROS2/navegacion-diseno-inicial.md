# Antecedente técnico del diseño — Navegación (ROS 2)

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.4 Navegación (ROS 2)

| Capa | Componente | Configuración |
|---|---|---|
| Mapeo | `slam_toolbox` | Modo online async; fusión LiDAR + odometría + IMU |
| Localización | AMCL o slam_toolbox en localization | Re-localización automática ante pérdida de pose |
| Planeación global | NavFn o SmacPlanner | SmacPlanner si se aprovecha holonomía |
| Planeación local | DWB o MPPI | **MPPI** aprovecha mejor el movimiento omnidireccional |
| Costmaps | Capa de obstáculos dinámicos | Inflación según envolvente del AMR con pallet |
| Recovery | Comportamientos de Nav2 | Rotación, retroceso, limpieza de costmap |
| **Docking** | Acción dedicada, **fuera de Nav2** | AprilTag + servo visual + conos de autoalineación + sensor inductivo |
