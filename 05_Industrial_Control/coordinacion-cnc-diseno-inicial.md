# Antecedente técnico del diseño — Coordinación con el CNC Haas — 3 capas

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.5 Coordinación con el CNC Haas — 3 capas

| Capa | Protocolo | Dirección | Función |
|---|---|---|---|
| **Observación** | MTConnect HTTP `:8082/current` | Solo lectura | Polling 250 ms: Execution, ControllerMode, Availability, Program, alarmas |
| **Transferencia** | Net Share (SMB) | Escritura | Depósito de programas `.nc` con hash para evitar sobreescritura |
| **Handshake** | M-códigos + I/O discreta | Bidireccional | M21/M22 y relés auxiliares ↔ entradas del cobot |

**Máquina de estados nominal:**

```
IDLE → AGV_EN_TRANSITO → AGV_EN_HANDOFF → COBOT_TOMA_PIEZA
  → COBOT_DESPLAZA_RIEL → COBOT_DEPOSITA_FIXTURE → COBOT_RETRAE_SEGURO
    → VISION_VERIFICA → [pass] CICLO_HABILITADO → CNC_MAQUINANDO
      → CNC_CYCLE_STOP → COBOT_RETIRA_PIEZA → COBOT_DEPOSITA_PALLET
        → AGV_RETORNA → IDLE

[fail de visión] → ABORTA → NOTIFICA_OPERADOR → INTERVENCION_MANUAL
```
