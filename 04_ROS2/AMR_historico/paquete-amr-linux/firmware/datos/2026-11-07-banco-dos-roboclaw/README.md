# Banco con dos RoboClaw (2026-11-07)

[Inicio de FiLi](../../../../../../README.md) · [Área de documentación](../../../README.md) · [Referencia relacionada](../../../../../../08_Experimental_Data/README.md)

> **Contexto de la revisión del 5/12/2026:** Registro histórico de banco con dos RoboClaw, distribuido con el paquete Linux. No sumar copias del mismo ensayo como repeticiones independientes.


Ruedas 2 (RL, 0x81 M1) y 3 (RR, 0x81 M2), sin rueda ni carga, 24 V. Unidad 0 en LPUART4, unidad 1 en LPUART11.
Unidades en rad/s con AMR_TICKS_PER_REV = 4096 (provisional).

## Escalones (`step_w{2,3}_d{1500,2500,3500}.csv`)
| Rueda | K [rad/s por duty] | Zona muerta | Estado estable a 3500 |
|---|---|---|---|
| RL | 4.26e-4 | ~275 | 1.37 rad/s |
| RR | 4.29e-4 | ~340 | 1.36 rad/s |

Igual que FL/FR (K 4.30e-4, zona muerta ~300).

## PI con las ganancias de 2026-11-06 (`pid_w{2,3}_ref0.8.csv`)
| Rueda | Regimen | Sobrepaso | Observacion |
|---|---|---|---|
| RL | 0.799 rad/s | 53 % | |
| RR | 0.801 rad/s | 72 % | no se mueve hasta ~80 ms despues del escalon (FL: ~20 ms) |

El regimen es correcto, pero el sobrepaso es mayor que en FL/FR (~30 %): con mas retardo de arranque la integral
se acumula (duty llega a ~3500) antes de que el motor se mueva. Pendiente: anti-windup o reidentificar con las ruedas puestas.

Fallo encontrado en el banco: cable GND del encoder de RL desconectado (contaba 0); cable de la LPUART11 roto (0/8 en `loop 1`).
