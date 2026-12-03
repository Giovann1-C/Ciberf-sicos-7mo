# Antecedente técnico del diseño — Visión — criterios de verificación

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.6 Visión — criterios de verificación

| # | Criterio | Método |
|---|---|---|
| 1 | Presencia de la pieza | Segmentación sobre ROI del fixture |
| 2 | Orientación correcta | Comparación contra plantilla de calibración |
| 3 | Asentamiento uniforme | Canal de profundidad como indicador de altura sobre topes |
| 4 | Ausencia de objetos extraños | Diferencia contra fondo de referencia (viruta, herramienta) |

**Calibración:** tablero **ChArUco** atornillado a la mesa en posición conocida
respecto al fixture, una vez por instalación. Marcadores **ArUco permanentes**
para detectar drift por vibración.
**Tiempo de respuesta objetivo:** < 3 s desde el disparo del supervisor.

---
