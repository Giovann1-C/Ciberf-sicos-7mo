/* ============================================================================
 *  amr_board.h — LO UNICO QUE CAMBIAS PARA CABLEAR LA FRDM-A-S32K344
 * ============================================================================
 *  Datos tomados del manual de la placa (UM12406 rev 2.4, carpeta
 *  materiales/reto/FRDM-A-S32K344). Lo marcado "VERIFICAR" se comprueba en Config Tools.
 *
 *  Cada entrada dice que periferico usa el firmware. Los pines fisicos (PTxx) se asignan en
 *  Config Tools (Pins) y deben coincidir con estas instancias.
 * ========================================================================== */
#ifndef AMR_BOARD_H
#define AMR_BOARD_H

#include "S32K344.h"            /* registros IP_LPUART_n */

/* ---- Reloj del nucleo (para medir tiempo con el contador DWT) ---- */
#define AMR_CPU_HZ                160000000u   /* VERIFICAR en Clocks de Config Tools (K344: hasta 160 MHz) */

/* ---- Enlace con la NUC / consola de bring-up -------------------------------
 * AHORA (2026-11-16, TEMPORAL): LPUART6 = puerto virtual del USB J11 (PTA15 RX / PTA16 TX), el de siempre.
 *   En Windows aparece como COMx (OpenSDA), en Linux como /dev/ttyACM0. No hace falta adaptador.
 * DESTINO: LPUART13 por un ADAPTADOR USB-UART de 3.3 V en el conector J2, porque otros equipos usan LPUART6
 *   (VERIFICADO en signal_configuration.xml de S32DS para el 172HDQFP):
 *     PTC26 = J2-18 -> LPUART13_TX, va al RXD del adaptador
 *     PTC27 = J2-20 -> LPUART13_RX, viene del TXD del adaptador
 *     GND   = J2-13 (compartido con el adaptador)
 *   Para cambiar: 13u / IP_LPUART_13 / Lpuart_Uart_Ip_xHwConfigPB_13. El adaptador aparece como COMx en
 *   Windows o /dev/ttyUSB0 (/dev/amr_mcu con nuc/03-udev-mcu.sh) en Linux.
 * Baud en Config Tools: 115200 en las dos (verificado en la placa; AMR_NUC_BAUD = 0, no se reprograma). */
#define AMR_NUC_LPUART_INST       6u
#define AMR_NUC_LPUART            IP_LPUART_6
#define AMR_NUC_LPUART_CFG        Lpuart_Uart_Ip_xHwConfigPB_6  /* nombre que genera Config Tools */

/* ---- RoboClaw (Packet Serial, logica de 3.3 V) -----------------------------
 * Pines elegidos en el conector J2 (VERIFICADO en el manual, figura 26):
 *     PTB16 = J2-7   -> TX de la FRDM, va al S1 de los RoboClaw
 *     PTB17 = J2-5   -> RX de la FRDM, viene del S2 de los RoboClaw
 *     GND   = J2-13  -> GND comun con los RoboClaw
 * VERIFICAR en Config Tools (Pins): al seleccionar PTB16 debe ofrecer LPUART4_TX y para PTB17
 * LPUART4_RX (con la K312 de tus practicas asi fue). Si no, elige otro par LPUARTn y cambia
 * solo las lineas de abajo.
 * Dos RoboClaw en el MISMO UART (modo multi-unidad: direcciones 0x80 y 0x81, S1 y S2 en paralelo).
 * Baud en Config Tools = el configurado en el RoboClaw (Motion Studio): 115200 recomendado. */
#define AMR_RC0_LPUART_INST       4u
#define AMR_RC0_LPUART            IP_LPUART_4
#define AMR_RC0_LPUART_CFG        Lpuart_Uart_Ip_xHwConfigPB_4
/* Unidad 1 (0x81) en SU PROPIO UART (sin Multi-Unit Mode ni pull-up). Pines en J2, junto a los de la unidad 0
 * (VERIFICADO en signal_configuration.xml de S32DS para el 172HDQFP):
 *     PTC10 = J2-3   -> LPUART11_TX, va al S1 del RoboClaw 0x81
 *     PTC11 = J2-1   -> LPUART11_RX, viene del S2 del RoboClaw 0x81
 *     GND   = J2-13 (compartido)
 * Para volver al modo multi-unidad en un solo UART: poner aqui 4u / IP_LPUART_4 / ..._PB_4. */
#define AMR_RC1_LPUART_INST       11u
#define AMR_RC1_LPUART            IP_LPUART_11
#define AMR_RC1_LPUART_CFG        Lpuart_Uart_Ip_xHwConfigPB_11

/* ---- CAN del brazo ----------------------------------------------------------
 * VERIFICADO (UM12406 sec. 8, tablas 9 a 11): FlexCAN0 -> transceptor TJA1043 -> conector J15
 *     J15-1 = CAN_H, J15-2 = CAN_L, J15-3 = GND, J15-4 = NC
 *     CAN0_RX = PTA6, CAN0_TX = PTA7, CAN0_STB = PTC20, CAN0_EN = PTC21
 * El TJA1043 solo trabaja en modo normal con STB y EN en ALTO: el firmware los pone en alto
 * (en Config Tools, PTC20 y PTC21 como GPIO de salida; no hace falta Identifier).
 * Los niveles del bus estan referidos a VSUP (12 V con esta placa alimentada por USB-C).
 * FlexCAN en polling. Bitrate en Config Tools: 500 kbit/s clasico. Buzones: 0 TX, 1 RX std, 2 RX ext. */
#define AMR_CAN_ENABLED           1
#define AMR_CAN_INST              0u
#define AMR_CAN_CFG               FlexCAN_Config0               /* nombre que genera Config Tools */
#define AMR_CAN_MB_TX             0u
#define AMR_CAN_MB_RX_STD         1u
#define AMR_CAN_MB_RX_EXT         2u
/* Siul2_Dio usa medios puertos: PTx_L_HALF = pines 0..15, PTx_H_HALF = pines 16..31 (indice n-16).
 * Asi lo usa tu laboratorio LAB1_CAN, que funciono en esta placa. */
#define AMR_CAN_STB_PORT          PTC_H_HALF      /* PTC20 */
#define AMR_CAN_STB_PIN           4u
#define AMR_CAN_EN_PORT           PTC_H_HALF      /* PTC21 */
#define AMR_CAN_EN_PIN            5u

/* ---- IMU MPU-6050 (GY-521) por I2C (2026-11-21) ----------------------------------------
 * LPI2C1 en PTC6 (SDA, alt1) y PTC7 (SCL, alt3) = J2-17 y J2-19. VERIFICADO en signal_configuration.xml de S32DS
 * (172HDQFP): PTA2/PTA3 NO ofrecen LPI2C (se probo en Config Tools 2026-11-21). Los unicos pines LPI2C son
 * PTC6/7 (LPI2C1), PTC8/9 (LPI2C0), PTC15/16, PTC28/29, PTD8/9 (LPI2C1) y PTD13/14 (LPI2C0); de esos, en los
 * conectores de la FRDM solo estan PTC6/PTC7 (J2). Ese bus tambien llega al PHY de USB-C PD de la placa
 * (otro esclavo, direccion distinta de 0x68; el MCU no le habla): comparten pull-ups y no choca.
 * Config Tools: LPI2C (RTD Lpi2c_Ip), instancia 1, modo Master, 400 kHz (fast mode), direccion de esclavo 0x68,
 *   transferencia por polling (sin DMA ni interrupciones), reloj de LPI2C1 habilitado en Mcu/Clock.
 * Alimenta la IMU con VDD_HV_A_PERH (3.3 V, JB6 fila 6) y GND (JB6 fila 5). El GY-521 trae pull-ups a su VCC:
 * con VCC = 3.3 V estan bien; con 5 V llevarian 5 V a SDA/SCL, que la FRDM no tolera. */
#define AMR_IMU_I2C_INST          1u
#define AMR_IMU_I2C_CFG           I2c_Lpi2cMaster_HwChannel1_Channel0  /* VERIFICADO en Lpi2c_Ip_Sa_PBcfg.h (RTD 7.0.0) */
#define AMR_IMU_I2C_TIMEOUT       5000u                         /* microsegundos (OsIf_MicrosToTicks en Lpi2c_Ip.c, RTD 7.0.0) */

/* ---- Paro de emergencia (informativo para el firmware) ----------------------
 * PTB14 = J2-11 con el contacto NC del paro hacia GND (J2-13, al lado). En Pins: GPIO de entrada
 * con pull-up. Paro activo (contacto abierto) = nivel ALTO.
 * Mientras no cablees el paro, PTB14 queda en alto por el pull-up y la consola dira "paro activo":
 * para probar sin paro, une J2-11 con J2-13 (GND) con un cable, o comenta AMR_ESTOP_PORT.
 * El paro de verdad corta la potencia de los motores por hardware; esto solo avisa al firmware. */
#define AMR_ESTOP_PORT            PTB_L_HALF      /* PTB14 = J2-11 */
#define AMR_ESTOP_PIN             14u
#define AMR_ESTOP_ACTIVE_LEVEL    1u

/* ---- LED RGB de la placa (VERIFICADO: PTA29 rojo, PTA30 verde, PTA31 azul; activos en ALTO) ----
 * En Config Tools: PTA29, PTA30 y PTA31 como GPIO de salida (sin Identifier). */
#define AMR_LED0_PORT             PTA_H_HALF      /* PTA30 verde: latido (vivo) */
#define AMR_LED0_PIN              14u
#define AMR_LED1_PORT             PTA_H_HALF      /* PTA31 azul: enlace con la NUC activo */
#define AMR_LED1_PIN              15u
#define AMR_LED2_PORT             PTA_H_HALF      /* PTA29 rojo: falla o paro */
#define AMR_LED2_PIN              13u
#define AMR_LED_ACTIVE_LEVEL      1u

/* ---- Nombres que genera Config Tools para pines ---- */
#define AMR_PINS_COUNT            NUM_OF_CONFIGURED_PINS_PortContainer_0_BOARD_InitPeripherals
#define AMR_PINS_CFG              g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals

#endif
