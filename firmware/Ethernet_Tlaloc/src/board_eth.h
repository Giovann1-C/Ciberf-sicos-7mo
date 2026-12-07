/*
 * board_eth.h — Todo lo que depende de la placa o de nombres generados por
 * Config Tools. Si algo no compila tras "Update Code", se corrige AQUÍ.
 *
 * Placa: FRDM-A-S32K344 ("Tlaloc"). Datos del manual UM12406 rev 2.4,
 * tabla 12 (Ethernet - MCU Signal Connections):
 *   PHY  KSZ8091RNDIA (U14), RMII, 10/100BASE-TX, RJ45 J7
 *   MDC PTD17 · MDIO PTD16 · TXD0 PTB5 · TXD1 PTB4 · TX_EN PTE9
 *   REF_CLK (TX_CLK) PTC0 · RXD0 PTD9 · RXD1 PTD8 · CRS_DV PTC15
 *   RX_ER PTC16 · ENET_RESET PTE21 (GPIO, activo en bajo)
 */
#ifndef BOARD_ETH_H
#define BOARD_ETH_H

#include "S32K344.h"
#include "Siul2_Dio_Ip.h"
#include "Siul2_Port_Ip.h"
#include "Lpuart_Uart_Ip.h"

/* Reloj del núcleo (para el contador DWT). VERIFICAR en Clocks: CORE_CLK. */
#define ETH_CPU_HZ            160000000UL

/* Reloj del módulo GMAC para calcular el divisor de MDC (AIPS_PLAT_CLK).
 * Si se sobreestima, MDC solo queda más lento (seguro). */
#define ETH_GMAC_MODULE_HZ    80000000UL

/* GMAC: instancia y configuración generada por Config Tools (generate/src/Gmac_Ip_Sa_PBcfg.c) */
#define ETH_GMAC_INST         0U
#define ETH_GMAC_CFG          (&Gmac_0_ConfigPB)

/* MAC de la tarjeta: localmente administrada (bit 1 del primer octeto = 1). */
#define ETH_MAC_ADDR          { 0x02U, 0x00U, 0x00U, 0x00U, 0x00U, 0x01U }

/* Reset de la PHY: PTE21. Siul2_Dio usa medios puertos (H_HALF = pines 16..31). */
#define ETH_PHY_RST_PORT      PTE_H_HALF
#define ETH_PHY_RST_PIN       (21U - 16U)

/* LED RGB (activos en alto): PTA29 R, PTA30 G, PTA31 B */
#define ETH_LED_PORT          PTA_H_HALF
#define ETH_LED_R             (29U - 16U)
#define ETH_LED_G             (30U - 16U)
#define ETH_LED_B             (31U - 16U)

/* Consola: LPUART6 = puerto serie virtual del USB J11 (PTA15 RX / PTA16 TX), 115200 8N1 */
#define ETH_CONSOLE_INST      6U
#define ETH_CONSOLE           IP_LPUART_6
#define ETH_CONSOLE_CFG       Lpuart_Uart_Ip_xHwConfigPB_6

/* Pines generados (mismo nombre que en Motores_AMR) */
#define ETH_PINS_COUNT        NUM_OF_CONFIGURED_PINS_PortContainer_0_BOARD_InitPeripherals
#define ETH_PINS_CFG          g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals

#endif /* BOARD_ETH_H */
