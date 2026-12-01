# IMU MPU-6050 (GY-521) en la Tlaloc (FRDM-A-S32K344)

(El archivo se llama `imu-bno055.md` por historia; la IMU real de Rodrigo es un **MPU-6050**.)

Tlaloc = la FRDM-A-S32K344. El MPU-6050 da aceleración y giro crudos, sin fusión ni magnetómetro. El firmware calcula: sesgo del giro, roll/pitch (filtro complementario) y yaw integrando el giro z.

Estado (2026-11-21): driver y trama **compilan sin warnings y pasan pruebas en PC con un MPU-6050 simulado** (`make test`). **No probado en la placa**: lo marcado VERIFICAR depende de Config Tools.

## Conexión (los 8 pines del GY-521)

| GY-521 | Tlaloc | Nota |
|---|---|---|
| VCC | **VDD_HV_A_PERH** (3.3 V), conector **JB6** (arriba a la izquierda, con PTA15/PTA16), columna izquierda, **6.ª fila** | Figura 26 UM12406; mide 3.3 V antes de conectar. **No uses 5 V**: los pull-ups del GY-521 llevarían 5 V a SDA/SCL |
| GND | **GND** en JB6, columna izquierda, **5.ª fila** (arriba del 3.3 V) | |
| SDA | **PTC6** (LPI2C1_SDA, alt1), **J2-17** | Verificado en el archivo de señales de S32DS. PTA2/PTA3 **no** sirven (no ofrecen LPI2C) |
| SCL | **PTC7** (LPI2C1_SCL, alt3), **J2-19** | Ese bus también lo ve el PHY USB-C PD de la placa; no choca con 0x68 |
| AD0 | sin conectar o a GND → dirección **0x68** (a 3.3 V → 0x69, cambia `AMR_IMU_ADDR`) | |
| INT | sin conectar | no se usa |
| XDA, XCL | **sin conectar** | I2C auxiliar para un magnetómetro externo; no se usa |

PTC6/PTC7 en J2 (J2-17 y J2-19) son los únicos pines LPI2C que la FRDM saca a un conector; no chocan con LPUART4/6/11, CAN0, paro (PTB14) ni LED RGB. Comparten bus con el PHY USB-C PD de la placa (el MCU no le habla; si algún día lo haces, su dirección no es 0x68). Cables cortos y lejos de los cables de motor.

## Procedimiento en la S32 (S32 Design Studio)
1. **Config Tools > Pins**: busca `PTC6` y marca **LPI2C1:lpi2c1_sda**; busca `PTC7` y marca **LPI2C1:lpi2c1_scl** (sin pull interno; el GY-521 trae los suyos).
2. **Peripherals > Lpi2c_Ip**, instancia 1: Master, 400 kHz, polling (sin DMA ni IRQ), dirección de esclavo 0x68, reloj de LPI2C1 habilitado. Genera el código.
3. Config Tools (hecho 2026-11-21): I2c Channel ID 0, hardware LPI2C_1, MASTER_MODE, STANDARD_MODE, slave 104 (0x68), **I2C Clock Source = McuClockReferencePoint_1** (AIPS_SLOW_CLK 40 MHz; se declara en el componente Clock_Ip_ReferencePoints; el _0 es CORE 160 MHz y da baud de 20 MHz), prescaler DIV_4, Clock High 39, Low 59 → 100 kHz. Nombre generado: `I2c_Lpi2cMaster_HwChannel1_Channel0` (ya en `amr_board.h`). Firmas de `Lpi2c_Ip_Master*` verificadas contra RTD 7.0.0; timeout en µs.
4. Agrega `core/imu.c` al proyecto (compilar `core/` completo ya lo incluye).
5. Sin IMU conectada o sin LPI2C configurado: `AMR_IMU_ENABLED 0` en `amr_config.h` y el firmware queda como antes.
6. Compila, carga, abre la consola serie (bring-up) y escribe `imu`. **Con el robot quieto** (los primeros ~2 s miden el sesgo del giro): debe decir `ok`, acel z ≈ 9.80 y yaw ≈ 0. Gira el robot a mano en sentido antihorario: **yaw debe subir**; si baja, `AMR_IMU_YAW_SIGN (-1.0f)`. Si dice `SIN RESPUESTA`: SDA/SCL, VCC, GND, AD0.

## Qué hace el firmware
- Lee 14 bytes en ráfaga cada **20 ms (50 Hz)**; ~1 ms bloqueado, al final del ciclo, después del lazo de ruedas. Filtro interno del MPU a 44 Hz para quitar vibración de motores.
- **Sesgo del giro**: promedio de 100 muestras al arrancar. Si mueves el robot en ese momento el yaw deriva más: reinicia.
- **Yaw sin magnetómetro**: se integra el giro, así que deriva (~grados por minuto). Sirve muy bien como **velocidad angular** (`gyro z`) y rumbo relativo de corto plazo; **no** como rumbo absoluto. Para SLAM/Nav2 usa el gyro z fusionado con la odometría (`robot_localization`), no el yaw absoluto.
- roll/pitch son estables (la gravedad los corrige). Disponible en el firmware: `imu_yaw_rad()` e `imu_gyro_z_rads()` (positivo antihorario).
- Si la IMU falla o no está: reintenta cada 1 s; ruedas, watchdog y STATE no se afectan.

## Hacia la NUC: trama 0x12 (STATE no cambia)
`0xAA 0x55 | len=33 | 0x12 | payload 32 B | CRC16` (mismo formato). Payload little-endian:

| Offset | Campo | Unidad |
|---|---|---|
| 0 | t_ms u32 | ms |
| 4 | quat w,x,y,z i16×4 | /16384 |
| 12 | gyro x,y,z i16×3 | /16 → °/s (sin sesgo) |
| 18 | acc x,y,z i16×3 | /100 → m/s², con gravedad |
| 24 | lia x,y,z i16×3 | /100 → m/s², sin gravedad |
| 30 | calib u8 | 0 = midiendo sesgo, 0xFF = listo |
| 31 | estado u8 | 0 ausente, 1 iniciando, 2 ok |

El `amr_bridge` actual la descarta (solo suma a `length_errors`). Publicarla en ROS (`sensor_msgs/Imu` en `/imu/data`, gyro en rad/s = valor/16·π/180) falta: es un cambio en `protocol.py`/`bridge_node.py` de la NUC.

## Pruebas
`cd port/posix && make test` (WSL/Linux): sesgo restado, yaw tras girar 10°/s por 1 s, pitch de 30° con filtro, aceleración lineal ~0, trama + parser y recuperación al desconectar/reconectar.
