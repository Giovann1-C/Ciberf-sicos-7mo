# FRDM-A-S32K344: datos verificados en el manual

Fuente: `academico/materiales/reto/FRDM-A-S32K344/UM12406.pdf` (FRDM-A-S32K344 development board, rev 2.4, 14-ago-2026). Texto extraído y leído el 2026-11-05.

| Dato | Valor | Dónde en el manual |
|---|---|---|
| Microcontrolador | S32K344, encapsulado 172 HDQFP | Sec. 1 |
| Depurador | OpenSDA (MCU K26) por USB-C **J11**; JTAG de 20 pines J9 (exige quitar JP11) | Tabla 1, sec. 6 |
| Puerto serie al PC | **LPUART6**: **PTA15 = RX**, **PTA16 = TX**, por el USB-C J11. JP11 en 1-2 (por defecto) | Tabla 1, sec. 6 |
| Voltaje de E/S | **3.3 V** (VDD_HV_A) | Tabla 1, sec. 5.3.2 |
| Alimentación | USB-C con Power Delivery (5 V por defecto, hasta 20 V; 9, 12 o 15 V recomendados). Barril J10 sin poblar. Usa el cable incluido | Sec. 5.1, tabla 2 |
| CAN | **FlexCAN0** → transceptor **TJA1043** → conector **J15** | Sec. 8, tablas 9 a 11 |
| J15 | 1 = CAN_H, 2 = CAN_L, 3 = GND, 4 = NC | Tabla 10 |
| Pines CAN | CAN0_RX = **PTA6**, CAN0_TX = **PTA7**, CAN0_STB = **PTC20**, CAN0_EN = **PTC21**, ERRN = PTA11, WAKE = PTE25 (no ruteado) | Tabla 11 |
| Niveles CAN | Referidos a VSUP (con esta placa, 12 V al alimentar por USB-C) | Sec. 8 |
| LED RGB de usuario | PTA29 rojo, PTA30 verde, PTA31 azul, **activos en alto** | Tabla 1 |
| LIN | LIN1 = LPUART9 (PTB9/PTB10), LIN2 = LPUART5 (PTB27/PTB28). **Evitar estos pines** para otras cosas | Sec. 7 |
| I2C a la gestión de energía | PTC6 (SDA), PTC7 (SCL), ruteados al PD PHY. **Evitar** | Tabla 1 |
| Fe de erratas rev. A | R172 (pull-up de CAN0_STB) puede impedir el bajo consumo del SBC: quitarla si se usa low power. FXLS8964 no está poblado | Sec. 14 |

## Conector J2 (lado izquierdo de la placa, columna interior)

Leído de la figura 26 (UM12406 p. 29), ampliada:

| J2 | Señal | J2 | Señal |
|---|---|---|---|
| 1 | PTC11 | 2 | PTA11 |
| 3 | PTC10 | 4 | PTA12 |
| **5** | **PTB17** (RX del RoboClaw) | 6 | PTA24 |
| **7** | **PTB16** (TX al RoboClaw) | 8 | PTA25 |
| 9 | PTB15 | 10 | PTB9 |
| 11 | PTB14 | 12 | PTB10 |
| **13** | **GND** | 14 | PTC20 |
| 15 | VREFH_MCU | 16 | PTC21 |
| 17 | PTC6 | 18 | PTC26 |
| 19 | PTC7 | 20 | PTC27 |

Otros pines que se ven en la figura y no están ruteados a nada especial: PTD2/PTD3 y PTA2/PTA3 (columna interior de J1), PTB12/PTB13.

## Lo que NO está verificado
- Que **PTB16/PTB17** ofrezcan **LPUART4_TX/RX** en la K344. Se comprueba en Config Tools (*Pins*) al seleccionar el pin. En la K312 de tus prácticas sí.
- La frecuencia de reloj final del núcleo (`AMR_CPU_HZ`, 160 MHz): se ve en *Clocks*.
- Los nombres que genera Config Tools (`Lpuart_Uart_Ip_xHwConfigPB_N`, la config de FlexCAN, los `*_PORT`/`*_PIN` de los GPIO) dependen de cómo lo configures.
- El nivel de salida del **S2 del RoboClaw** (mídelo; tu proyecto RoboClaw-NXP indica 3.3 V).

## RoboClaw verificado por USB (2026-11-05)
Con `tools/rc_probe.ps1` (solo lectura, por el USB del RoboClaw, COM6):
- Responde en **Packet Serial, dirección 0x80**: `USB Roboclaw 2x45A v4.4.9`.
- Batería principal **24.8 V**.
- **El CRC que asume el firmware es el correcto**: CRC-16 (poli 0x1021, inicio 0) sobre `[dirección, comando, datos]`; en el comando 21 los datos incluyen el NUL final. Comprobado con las respuestas reales de los comandos 21, 24, 16 y 17.
- Encoders: formato `4 bytes de cuenta (big-endian) + 1 byte de estado + CRC`. En reposo leen 0 y el estado es 0x80 en ambos canales.
