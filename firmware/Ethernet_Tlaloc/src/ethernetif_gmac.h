/* ethernetif_gmac.h — interfaz de red de lwIP sobre el driver Gmac_Ip del RTD */
#ifndef ETHERNETIF_GMAC_H
#define ETHERNETIF_GMAC_H

#include <stdint.h>
#include "lwip/netif.h"
#include "lwip/err.h"

/* Para netif_add(..., ethernetif_gmac_init, ethernet_input) */
err_t ethernetif_gmac_init(struct netif *netif);

/* Saca del GMAC todas las tramas recibidas y las entrega a lwIP.
 * Llamar en el lazo principal. Devuelve cuántas tramas procesó. */
uint32_t ethernetif_gmac_poll(struct netif *netif);

/* Gancho opcional: se llama con cada trama recibida (antes de lwIP).
 * main.c lo usa para alimentar la tabla CAM de M05 con tráfico real. */
typedef void (*eth_rx_hook_t)(const uint8_t *frame, uint16_t len);
void ethernetif_gmac_set_rx_hook(eth_rx_hook_t hook);

typedef struct {
    uint32_t rx_frames, rx_errors, rx_drops;
    uint32_t tx_frames, tx_busy, tx_errors;
} EthIfStats;
const EthIfStats *ethernetif_gmac_stats(void);

#endif
