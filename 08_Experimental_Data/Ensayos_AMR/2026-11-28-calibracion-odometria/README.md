# Calibración de la odometría de la plataforma (2026-11-28)

[Inicio](../../../README.md) · [Manual del workspace](../../../MOMA_FILI/README.md) · [Firmware](../../../firmware/README.md)

Ajuste del radio de rueda y de la distancia `lx + ly` que usan el firmware de ruedas (`amr_config.h`) y el puente
de ROS (`wheel_bridge.py`) para convertir entre la velocidad del robot y la de cada rueda mecanum.

## Archivos y subsecciones

| Recurso | Función |
|---|---|
| [interfaz-calibracion-inicial.png](interfaz-calibracion-inicial.png) | Captura de la interfaz de calibración con los resultados. |
| [amr_config.h](../../../firmware/Motores_AMR_IMU/src/amr_config.h) | Valores finales en el firmware de ruedas. |
| [wheel_bridge.py](../../../MOMA_FILI/src/moma_wheels/moma_wheels/wheel_bridge.py) | Valores finales en el puente de ROS 2. |

## Método

- Robot en el piso del laboratorio. Herramienta de calibración con interfaz gráfica: manda una velocidad baja y
  constante (0.10 m/s, 0.30 rad/s) y se detiene cuando **la odometría de las ruedas** dice que llegó a la meta.
- Al terminar se mide lo real: distancia con cinta métrica desde una marca en el piso; giro contra una línea
  pegada en el piso alineada con el chasis.
- Corrección: radio × (real / ruedas) en línea recta; `lx + ly` × (ruedas / real) en el giro, ya con el radio
  corregido. Se registra también el giro medido por la IMU (suma de su velocidad angular).

## Valores antes de calibrar

Radio 0.0747 m · `lx` 0.25 m · `ly` 0.28 m (`lx + ly` = 0.53 m), provisionales.

## Resultados

| Prueba | Ruedas | IMU | Real | Factor | Corrige |
|---|---|---|---|---|---|
| Adelante 1 m | 1.013 m | — | **1.300 m** | 1.284 | radio × 1.284 |
| De lado 0.5 m | 0.516 m | — | **0.610 m** | 1.182 | (patinado lateral; no cambia el radio) |
| Giro 360° | 364.7° | 526.3° | **540°** | 0.675 | `lx + ly` × 0.675 |

![Interfaz de calibración con los resultados](interfaz-calibracion-inicial.png)

- **Radio corregido:** 0.0747 × 1.284 = **0.0959 m**.
- **`lx + ly` corregido:** 0.53 × 1.284 × 0.675 = **0.459 m**. El CAD da 0.457 m (`lx` 0.2576 + `ly` 0.1993):
  la diferencia es de 2 mm.
- De lado, el robot patina ~8 % más que de frente (factor 1.182 contra 1.284). Es normal en ruedas mecanum; el
  EKF le da menos confianza a esa velocidad.
- El radio "efectivo" (0.0959 m) sale mayor que el radio físico de la rueda (0.0845 m, CAD). Lo más probable es
  que el valor provisional de cuentas del encoder por vuelta (`AMR_TICKS_PER_REV` = 4096) no sea el real. Para
  la odometría corregir uno u otro da el mismo resultado; se corrigió el radio para no reajustar el control PI.

## Valores finales (firmware y `wheel_bridge`, iguales en los dos)

```c
#define AMR_WHEEL_RADIUS_M     0.0959f
#define AMR_LX_M               0.2576f   // CAD
#define AMR_LY_M               0.2014f   // 0.459 - lx
```

## Comprobación con los valores nuevos

| Prueba | Ruedas | IMU | EKF (ruedas + IMU) | Real |
|---|---|---|---|---|
| Giro 360° | 362.6° | 351° | 351° | ligeramente menos de 360° |

- La odometría de las ruedas pasó de equivocarse ~33 % en el giro (364.7° contra 540°) a ~3 %.
- El EKF sigue a la IMU en el giro, como está configurado: las ruedas patinan al girar y la IMU no.
- Adelante y de lado se vieron correctos pero no se volvieron a medir con cinta.
