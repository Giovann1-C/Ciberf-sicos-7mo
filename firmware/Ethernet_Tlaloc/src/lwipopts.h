/*
 * lwipopts.h — lwIP 2.2.1 en modo bare-metal (NO_SYS = 1) para Tlaloc.
 * Sin sistema operativo => sin API de sockets ni netconn: se usa la API raw
 * (callbacks). Todo corre desde el lazo principal de main.c.
 */
#ifndef LWIPOPTS_H
#define LWIPOPTS_H

/* ---- Sistema ---- */
#define NO_SYS                      1
#define SYS_LIGHTWEIGHT_PROT        0   /* sin interrupciones que toquen lwIP */
#define LWIP_NETCONN                0
#define LWIP_SOCKET                 0
#define LWIP_TIMERS                 1

/* ---- Memoria (RAM normal; los buffers DMA del GMAC van aparte) ---- */
#define MEM_ALIGNMENT               4
#define MEM_SIZE                    (16 * 1024)
#define MEMP_NUM_PBUF               16
#define MEMP_NUM_UDP_PCB            4
#define MEMP_NUM_TCP_PCB            4
#define MEMP_NUM_TCP_PCB_LISTEN     2
#define MEMP_NUM_TCP_SEG            16
#define PBUF_POOL_SIZE              16
#define PBUF_POOL_BUFSIZE           1536

/* ---- Protocolos (M03 y M04) ---- */
#define LWIP_IPV4                   1
#define LWIP_IPV6                   0
#define LWIP_ARP                    1
#define LWIP_ETHERNET               1
#define LWIP_ICMP                   1   /* ping: lo contesta lwIP solo */
#define LWIP_RAW                    0
#define LWIP_UDP                    1
#define LWIP_TCP                    1
#define LWIP_DHCP                   0   /* M04: IP estática */
#define LWIP_AUTOIP                 0
#define LWIP_IGMP                   0
#define LWIP_DNS                    0

#define TCP_MSS                     1460
#define TCP_SND_BUF                 (4 * TCP_MSS)
#define TCP_WND                     (4 * TCP_MSS)
#define TCP_SND_QUEUELEN            ((4 * TCP_SND_BUF) / TCP_MSS)

/* ---- Interfaz ---- */
#define LWIP_NETIF_LINK_CALLBACK    1
#define LWIP_NETIF_STATUS_CALLBACK  1
#define ETH_PAD_SIZE                0

/* Checksums por software (no se depende de la descarga de checksum del GMAC) */
#define CHECKSUM_GEN_IP             1
#define CHECKSUM_GEN_UDP            1
#define CHECKSUM_GEN_TCP            1
#define CHECKSUM_GEN_ICMP           1
#define CHECKSUM_CHECK_IP           1
#define CHECKSUM_CHECK_UDP          1
#define CHECKSUM_CHECK_TCP          1
#define CHECKSUM_CHECK_ICMP         1

/* ---- Estadísticas (se imprimen en la consola) ---- */
#define LWIP_STATS                  1
#define LINK_STATS                  1
#define LWIP_STATS_DISPLAY          0

#endif /* LWIPOPTS_H */
