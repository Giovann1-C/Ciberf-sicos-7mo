# Banco 2026-11-06: FRDM-A-S32K344 + un RoboClaw, dos motores sin rueda

[Inicio de MoMA](../../../../../../README.md) · [Área de documentación](../../../README.md) · [Referencia relacionada](../../../../../../08_Experimental_Data/README.md)

> **Contexto de la revisión del 5/12/2026:** Registro histórico de banco con un RoboClaw, distribuido con el paquete Linux. No sumar copias del mismo ensayo como repeticiones independientes.


**Montaje:** PC → USB J11 (COM7, 115200) → FRDM → LPUART4 (PTB16 TX → S1, PTB17 RX ← S2, GND J2-13) →
RoboClaw 2x45A v4.4.9, dirección 0x80, Packet Serial 115200, **Swap Encoders activado** (config `0x20A3`).
Batería 24.4 V. Motores M1 (rueda 0, FL) y M2 (rueda 1, FR), ejes libres, sin ruedas.
Firmware en modo bring-up con `AMR_RC_ACTIVE_MASK = 0x1` (solo la unidad 0x80).

## Lo que se comprobó
| Prueba | Resultado |
|---|---|
| `ver` / `bat` | `USB Roboclaw 2x45A v4.4.9`, 24.4 V |
| Pulso `duty 0 800 1500` | FL +211 ticks (sin swap salía en FR: encoders cruzados en el cableado) |
| Pulso `duty 1 800 1500` | FR +200 ticks. Duty positivo → cuenta positiva en ambos |
| Escalones 1500 / 2500 / 3500, 2 s | `step_w*_d*.csv` |
| PI a 0.8 rad/s, 3 s | `pid_w*_ref0.8.csv` |

## Identificación (`tools/ident_pid.py --lambda 0.15`)
| Motor | K [rad/s por duty] | Zona muerta | tau | Retardo |
|---|---|---|---|---|
| M1 (rueda 0) | 4.297e-4 | 297 | 12 ms | 29 ms |
| M2 (rueda 1) | 4.298e-4 | 312 | 11 ms | 29 ms |

Ganancias comunes: `gains 175 15500 2327 300` (kp ki kff db), ya puestas por defecto en `core/amr_config.h`.

## PI a 0.8 rad/s
| Rueda | t90 | Pico | Régimen (prom, min–max) | Duty prom |
|---|---|---|---|---|
| 0 | 70 ms | 1.045 | 0.800 (0.774–0.837) | 2157 |
| 1 | 70 ms | 1.03 | 0.800 (0.696–0.853) | 2176 |

## Pendiente
- `AMR_TICKS_PER_REV` = 4096 es **provisional**: las rad/s no son reales hasta medir ticks por vuelta de rueda.
- Sobrepaso ~30 %: probar `--lambda 0.25` o bajar `kff`/`db` si molesta.
- Re-identificar con ruedas y con el robot apoyado (la carga cambia K y tau).
- Segundo RoboClaw (0x81): `AMR_RC_ACTIVE_MASK = 0x3`.
