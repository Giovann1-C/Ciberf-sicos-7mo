# Comunicaciones de la base móvil: protocolo serie NUC ↔ Tláloc, Packet Serial, CAN y Ethernet

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude).
> **Fuentes de verdad (código):**
> - [`amr_proto.h`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/core/amr_proto.h) / `amr_proto.c` (MCU)
> - [`protocol.py`](../proyecto-reto/08-software/navegacion/amr_ws/src/amr_bridge/amr_bridge/protocol.py) (NUC)
>
> **MQTT / Eclipse Mosquitto:** en mi parte del trabajo **no hay implementación**. La carpeta
> [`08-software/comunicacion`](../proyecto-reto/08-software/comunicacion/README.md) solo contempla "publicación MQTT del
> estado del AMR" como alcance, sin código, y la fase 6 de la NUC la lista como pendiente. El diseño de tópicos MQTT,
> el broker y la integración con el PLC y FactoryTalk Optix quedan PENDIENTES DE CONFIRMACIÓN con sus responsables.

## 1. Enlaces
| Enlace | Medio | Parámetros | Estado |
|---|---|---|---|
| NUC ↔ Tláloc | UART por USB (LPUART6, J11); destino LPUART13 + adaptador de 3.3 V | 115 200 baud, 8N1 | Firmware en PC ↔ NUC: VALIDADO. Placa en modo marcha a 115 200: verificado el 2026-11-12. Puente ROS ↔ placa real: PENDIENTE DE CONFIRMACIÓN |
| Tláloc → RoboClaw | LPUART4 / LPUART11, Packet Serial, direcciones 0x80 / 0x81 | 115 200 baud. Comandos 16/17 (encoder), 34 (duty mixto), 24 (batería), 21 (versión) | IMPLEMENTADO Y VALIDADO en banco |
| Tláloc ↔ brazo | FlexCAN0 + TJA1043, J15 | 500 kbit/s clásico, sin FD. 120 Ω en cada extremo | Eco CAN validado solo en el simulador de PC |
| Tláloc Ethernet | PHY KSZ8091RNDIA en RMII, RJ45 J7, lwIP 2.2.1 NO_SYS | ping, UDP y TCP | VALIDADO el 2026-11-26 **en una práctica de la materia M4** (proyecto `Ethernet_Tlaloc`, fuera del repo). **No está integrado** al firmware del MoMA |
| NUC ↔ LiDAR, ESP32 | USB | — | Ver [04_ROS2](../04_ROS2/ros2-navegacion-amr.md) |

## 2. Formato de trama NUC ↔ Tláloc
```
0xAA 0x55 | len (u8) | tipo (u8) | payload | CRC16 (u16 LE)
```
- `len = 1 + bytes de payload`.
- CRC-16/CCITT-FALSE (polinomio 0x1021, valor inicial 0xFFFF) calculado sobre `[len, tipo, payload…]`.
- Todo es little-endian.

| Tipo | Sentido | Payload | Bytes |
|---|---|---|---|
| 0x01 CMD | NUC→MCU | `seq u16, vx f32, vy f32, wz f32` (m/s, m/s, rad/s) | 14 |
| 0x02 STATE | MCU→NUC | `t_ms u32, w[4] f32 (rad/s), ticks[4] i32, flags u16, vbat_mv u16` | 40 |
| 0x10 CAN_TX | NUC→MCU | `id u32 (bit 31 = extendido), dlc u8, data[8]` | 13 |
| 0x11 CAN_RX | MCU→NUC | Igual que CAN_TX | 13 |
| 0x12 IMU (2026-11-21) | MCU→NUC | `t_ms u32, quat i16[4] (1/16384), gyro i16[3] (1/16 °/s), acc i16[3] (1/100 m/s², con g), lia i16[3] (sin g), calib u8, estado u8` | 32 |

- **Banderas de STATE:** bit 0 watchdog, bit 1 paro, bit 2 falla, bit 3 error CAN.
- **Compatibilidad:** la trama 0x12 es nueva; un puente que no la conozca la ignora y STATE no cambió.
- **Formato heredado:** la estructura de la trama IMU (cuaternión y campo `calib`) viene de la versión pensada para un
  BNO055. Con el MPU-6050 el cuaternión se arma a partir de roll, pitch y yaw del filtro complementario y `calib` se reutiliza: 0 = calibrando y 0xFF = sesgo del giro listo (`imu.c`).

### Tasa y carga del enlace
- STATE (46 B con cabecera) a 50 Hz ≈ 2.3 kB/s.
- IMU (38 B) a 50 Hz ≈ 1.9 kB/s.
- Total ≈ 4.2 kB/s contra los ~11.5 kB/s útiles a 115 200 baud (≈37 %).

Este cálculo es mío a partir del formato (2026-11-30); **la ocupación real no se ha medido**.
Medido en simulación: 49.99 STATE/s sin pérdida (2026-11-04).

### Seguridad del enlace
- **Watchdog del MCU:** sin CMD válido durante 250 ms → frena (bandera 0).
- **Puente:** `cmd_timeout` de 0.5 s y `state_timeout` de 0.2 s.
- **Validación:** toda trama se valida (sincronía, longitud ≤ 64 y CRC) antes de usarse. El parser cuenta `crc_errors`, `length_errors` y `frames_ok`.

```mermaid
sequenceDiagram
  participant NUC as amr_bridge (NUC)
  participant MCU as Tláloc
  participant RC as RoboClaw ×2
  NUC->>MCU: CMD (seq, vx, vy, wz)
  loop cada 10 ms
    MCU->>RC: leer encoders (16/17) ×4
    MCU->>RC: duty (34) ×2
  end
  loop cada 20 ms
    MCU->>NUC: STATE (w, ticks, flags, vbat)
    MCU->>NUC: IMU (0x12)
  end
  Note over MCU: sin CMD durante 250 ms → frenar
```

## 3. Problemas y soluciones
| Problema | Solución |
|---|---|
| A 38 400 baud, el ciclo con el RoboClaw (54 B) tarda ~14 ms y no cabe en 10 ms | 115 200 baud (~4.7 ms) |
| Pérdida de transacciones con el RoboClaw trasero por ruido (~7 %) | Reintentos (ver [02_Electronics](../02_Electronics/electronica-potencia-y-actuadores.md)) |
| `AMR_NUC_BAUD` por código no funcionó; 921 600 baud tendría 3.6 % de error | Se queda en 115 200 |
| El adaptador USB-UART para LPUART13 no aparece en Windows | Uso temporal de LPUART6 |

## 4. Configuración histórica
La guía de la NUC (§5) presenta el protocolo como "propuesta" para el S32K312. **La versión vigente es la de
`amr_proto.h`** para el S32K344.

## 5. Referencias
[1] NXP Semiconductors, *FRDM-A-S32K344 Board User Manual*, UM12406.
[2] Basicmicro Motion Control, *RoboClaw user manual* (título y revisión PENDIENTES DE CONFIRMACIÓN).
