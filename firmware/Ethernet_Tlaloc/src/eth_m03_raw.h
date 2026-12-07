/*
 * eth_m03_raw.h — M03 sobre la API raw de lwIP (bare-metal, sin sockets).
 * Mismo comportamiento que eth_m03.c (versión sockets del PDF):
 *   - servidor TCP echo en LAB_TCP_ECHO_PORT
 *   - telemetría UDP a LAB_PC_IP:LAB_UDP_TELEM_PORT
 *   - ICMP: lo contesta lwIP (LWIP_ICMP = 1)
 */
#ifndef ETH_M03_RAW_H
#define ETH_M03_RAW_H

#include <stdint.h>
#include "lwip/err.h"

err_t M03_TcpEchoStart(uint16_t port);
err_t M03_UdpTelemetrySend(uint32_t seq, int32_t temp_c10);

uint32_t M03_TcpClientsServed(void);
uint32_t M03_TcpBytesEchoed(void);

#endif
