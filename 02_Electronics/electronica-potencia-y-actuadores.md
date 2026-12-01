# Electrónica de la base móvil: potencia, actuadores, sensores y conexiones

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude). Fuentes:
> - [`catalogo-materiales.csv`](../proyecto-reto/02-proveeduria/catalogo-materiales.csv)
> - [README del firmware](../proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md)
> - [`etapas-control-motores.md`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/etapas-control-motores.md)
> - Bitácoras de banco
>
> **Alcance:** la base móvil. La electrónica del brazo, del gripper (incluido el sensor resistivo de presión) y de la
> cámara **no la desarrollé yo**; queda PENDIENTE DE CONFIRMACIÓN con sus responsables.

## 1. Objetivo
Alimentar y accionar las cuatro ruedas con lazo de velocidad cerrado. Medir la odometría (encoders) y la inercia
(IMU), e integrar la electrónica de bajo nivel (Tláloc) con el cómputo supervisor (NUC).

## 2. Componentes y especificaciones
| Componente | Especificación | Fuente | Estado |
|---|---|---|---|
| Batería | LiFePO4 de 24 V, 20 Ah (480 Wh), BMS integrado; catálogo: RELiON | BOM, `POT-BAT-LIFEPO4` (socio formador) | IMPLEMENTADO. Medida en banco: 23.6 V (2026-10-03) y 24.4 V (2026-11-06). Marca PENDIENTE DE CONFIRMACIÓN |
| Motorreductores (×4) | CHP 42GP-775, DC 24 V, caja planetaria de 42 mm, i = 49, 165 rpm a la salida, encoder de cuadratura | BOM `MEC-MOT-CHP42GP775`; evidencia de compra del equipo ("DC24V I49 165RPM") | IMPLEMENTADO. Par y corriente nominales PENDIENTES DE CONFIRMACIÓN (no hay ficha técnica) |
| Drivers (×2) | Basicmicro RoboClaw 2x45A (catálogo: "RoboClaw ST 2x45A"), firmware 4.4.9 (leído con el comando 21: `USB Roboclaw 2x45A v4.4.9`) | BOM `INT-DRV-MOT-4CH`; banco 2026-11-06 | IMPLEMENTADO Y VALIDADO en banco |
| MCU de bajo nivel | FRDM-A-S32K344 ("Tláloc"), NXP S32K344, lógica de 3.3 V | [03_Embedded](../03_Embedded/firmware-tlaloc-control-ruedas.md) | IMPLEMENTADO |
| IMU | MPU-6050 (módulo GY-521), I²C, dirección 0x68 | Confirmado por Rodrigo el 2026-11-21 | IMPLEMENTADO EN FIRMWARE, PENDIENTE DE VALIDACIÓN en hardware |
| LiDAR | Slamtec RPLIDAR 2D de 360° (BOM: "alcance 12 m"); modelo exacto PENDIENTE DE CONFIRMACIÓN | BOM `INS-LID-2D-360` | Recibido; driver y SLAM no configurados |
| Cómputo supervisor | Intel NUC7i3BNK (i3-7100U, 8 GB), Ubuntu 24.04 | Cambio CC-004 | IMPLEMENTADO |
| Teleoperación | ESP32 DevKit V1 + mando Xbox por Bluetooth (Bluepad32) → USB a la NUC | [LEEME](../proyecto-reto/08-software/control/esp32-control-remoto/LEEME.md) | IMPLEMENTADO, PENDIENTE DE VALIDACIÓN |
| Convertidor DC-DC 24 → 5 V | MeanWell (BOM) | BOM `POT-CON-DCDC` | PROPUESTA (por cotizar) |
| Alimentación de la NUC | DC-DC de 24 V a ~19 V | Decisión abierta en la guía de la NUC | PENDIENTE DE CONFIRMACIÓN |
| Paro de emergencia | Con enclavamiento y contacto NC, corta la potencia de los motores por hardware | BOM `POT-PAR-EMERG` | Diseño; instalación PENDIENTE DE CONFIRMACIÓN |

## 3. Arquitectura eléctrica
```mermaid
flowchart LR
  BAT["LiFePO4 24 V 20 Ah"] --> ESTOP["Paro de emergencia (NC)"]
  ESTOP --> RC0["RoboClaw 0x80"]
  ESTOP --> RC1["RoboClaw 0x81"]
  RC0 --> M1["FL"] & M2["FR"]
  RC1 --> M3["RL"] & M4["RR"]
  M1 & M2 -. "encoder A/B" .-> RC0
  M3 & M4 -. "encoder A/B" .-> RC1
  BAT -. "DC-DC (pendiente)" .-> NUC["Intel NUC"]
  NUC -- "USB (LPUART6, temporal)" --> FRDM["Tláloc FRDM-A-S32K344"]
  FRDM -- "LPUART4 3.3 V Packet Serial" --> RC0
  FRDM -- "UART a 0x81 (ver §4)" --> RC1
  FRDM -- "I2C LPI2C1" --> IMU["MPU-6050"]
  FRDM -- "CAN0 500 kbit/s" --> ARM["Brazo (puerta CAN)"]
  LIDAR["RPLIDAR"] -- USB --> NUC
  ESP["ESP32 + Xbox"] -- USB --> NUC
```
Las ramas de alimentación marcadas como pendientes no están implementadas ni documentadas. **El diagrama eléctrico
formal (calibres, fusibles, conectores) está PENDIENTE.**

## 4. Conexiones (verificadas en la placa salvo indicación)
| Señal | Pin FRDM | Destino | Estado |
|---|---|---|---|
| Consola / enlace con la NUC | LPUART6, USB-C J11 (PTA15/PTA16) | NUC por USB | VALIDADO. **Temporal:** el destino es LPUART13 (PTC26 = J2-18, PTC27 = J2-20) con un adaptador USB-UART de 3.3 V, que no apareció en Windows (2026-11-16) |
| RoboClaw 0x80 | LPUART4: PTB16 TX = J2-7 → S1, PTB17 RX = J2-5 ← S2, GND = J2-13 | FL (M1), FR (M2) | VALIDADO a 115200 baud, con *Swap Encoders* activado en el RoboClaw (config `0x20A3`) |
| RoboClaw 0x81 | LPUART11 (banco del 2026-11-07) | RR (M1/EN1), RL (M2/EN2), recableado el 2026-11-16 | VALIDADO en banco |
| IMU | LPI2C1: SDA PTC6 = J2-17, SCL PTC7 = J2-19; VCC 3.3 V en JB6 fila 6, GND JB6 fila 5 | MPU-6050 | IMPLEMENTADO EN FIRMWARE, sin probar. PTA2/PTA3 **no** ofrecen LPI2C (comprobado en Config Tools) |
| CAN | FlexCAN0 PTA6/PTA7 → TJA1043 → J15 (1 CAN_H, 2 CAN_L, 3 GND); STB = PTC20 y EN = PTC21 en alto | Brazo | Probado solo en el simulador de PC (eco) |
| Paro (informativo) | PTB14 = J2-11, entrada con pull-up | Contacto NC | Diseño; el corte real es por hardware |
| LED | PTA29/30/31 (R/G/B) | — | IMPLEMENTADO |

**Precauciones de nivel lógico:**
- La FRDM trabaja a 3.3 V. La salida S2 del RoboClaw se mide antes de conectarla: si lee ~5 V, va un divisor de 1 kΩ / 2 kΩ.
- Se recomienda 1 kΩ en serie en cada S2 cuando dos RoboClaw comparten UART.
- El GY-521 debe alimentarse a 3.3 V porque trae pull-ups a su VCC.

## 5. Encoders
- Son de cuadratura, integrados en el motorreductor, y los decodifica el RoboClaw. La FRDM lee la cuenta con los comandos 16/17.
- **Resolución (ticks por vuelta de rueda): PENDIENTE DE MEDIR.** El firmware usa `AMR_TICKS_PER_REV = 4096`
  como valor provisional, así que las velocidades en rad/s de los ensayos de noviembre son relativas, no absolutas.
- **Dato medido (2026-10-03):** hasta 5050 cuentas/s con consigna de 5000 qpps y motor armado a 23.6 V
  ([ensayo_03.csv](../proyecto-reto/08-software/control/ensayos/2026-10-03-laboratorio-nxp/ensayo_03.csv)).
  Si se conociera la velocidad del eje en ese ensayo, se podría deducir la resolución. **No se registró.**

## 6. Problemas encontrados y soluciones
| Fecha | Problema | Diagnóstico / solución |
|---|---|---|
| 2026-11-06 | Los pulsos de FL aparecían en el encoder de FR | Encoders cruzados en el cableado → *Swap Encoders* en el RoboClaw |
| 2026-11-07 | El encoder de RL contaba 0 | Cable GND del encoder desconectado |
| 2026-11-07 | LPUART11: 0 de 8 transacciones en `loop 1` | Cable roto |
| 2026-11-16 | EN2A daba ~297 mV | Cable roto (no era el RoboClaw) |
| 2026-11-16 | Con motores girando, el UART del RoboClaw trasero pierde ~7 % de transacciones (el delantero ~0.1 % tras cambiarle un cable) | Mitigado en firmware: 2 reintentos por ciclo y falla tras 10 ciclos seguidos. Con eso, 25 s con las 4 ruedas sin corte. **Causa raíz (ruido EMI/cableado) pendiente.** Propuesta: capacitores de 0.1 µF en los motores y revisar el cableado de señal |

## 7. Estado actual
- **IMPLEMENTADO Y VALIDADO (banco):** batería → RoboClaw → motores, y lectura de encoders y batería desde la FRDM.
- **PENDIENTE:**
  - Diagrama eléctrico formal y distribución de 5 V y 19 V.
  - Serial Timeout en los RoboClaw: hoy siguen con el último duty si dejan de oír a la FRDM.
  - Cargador.
  - Validación de la IMU.
  - Volver a LPUART13.

## 8. Referencias
- [1] NXP Semiconductors, *FRDM-A-S32K344 Board User Manual*, UM12406. (Copia local del equipo; no está en el repositorio.)
- [2] Basicmicro Motion Control, manual de usuario de la serie RoboClaw. Título y revisión exactos PENDIENTES DE CONFIRMACIÓN.
- [3] InvenSense, hoja de datos del MPU-6000/MPU-6050. Revisión PENDIENTE DE CONFIRMACIÓN.
