# Antecedente técnico del diseño — Arquitectura de cómputo en 3 capas

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.3 Arquitectura de cómputo en 3 capas

| Capa | Hardware | Responsabilidad | Tiempo |
|---|---|---|---|
| **Bajo nivel** | NXP S32K312 | PWM, encoders, IMU, lazos PI/PD/PID, watchdog, paro seguro | Tiempo real duro (≥200 Hz) |
| **Supervisor a bordo** | SBC Linux | ROS 2 Jazzy, SLAM, Nav2, docking, cliente MQTT | Tiempo real suave |
| **Supervisor de celda** | PC industrial / PLC | Máquina de estados, MTConnect, SMB, handshake I/O | Orquestación |

> **El canal de seguridad va separado de la navegación.** El paro de emergencia
> es cableado y actúa sobre la etapa de potencia directamente — no pasa por el
> software del NXP ni de la SBC.
