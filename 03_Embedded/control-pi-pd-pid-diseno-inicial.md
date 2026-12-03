# Antecedente técnico del diseño — Control PI / PD / PID en el NXP

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.2 Control PI / PD / PID en el NXP

Lazo de velocidad por rueda, discreto con periodo $T$:

$$u[k] = K_p\,e[k] + K_i T \sum_{j=0}^{k} e[j] + K_d\,\frac{e[k]-e[k-1]}{T}$$

| Variante | Uso previsto | Por qué |
|---|---|---|
| **PI** | Velocidad de rueda | Elimina error permanente; sin D porque el encoder mete ruido en la derivada |
| **PD** | Posición del riel / orientación | Amortigua sin agregar error de estado estacionario |
| **PID** | Posición del AMR en docking | Necesita precisión y amortiguamiento simultáneos |

**Requisitos de implementación:**
- Frecuencia de lazo objetivo: **≥ 200 Hz por rueda** (4 lazos → verificar carga del MCU en F3, riesgo R5)
- **Anti-windup** obligatorio en el término integral (saturación del PWM)
- Filtro pasa-bajas en el término derivativo
- **Watchdog**: si no llega comando del supervisor en 200 ms → rampa a cero
- Rampa de aceleración para no derrapar los rodillos

**Método de sintonía:** partir de Ziegler-Nichols en lazo cerrado, refinar a
mano y **documentar cada juego de ganancias en bitácora** (lo pide QA).
