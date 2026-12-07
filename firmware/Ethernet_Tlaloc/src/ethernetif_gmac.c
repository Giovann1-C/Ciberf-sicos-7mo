/*
 * ethernetif_gmac.c — "driver de red" de lwIP para el GMAC del S32K344.
 *
 * lwIP no sabe nada del hardware: llama low_level_output() para transmitir
 * y espera que alguien le entregue las tramas recibidas con netif->input().
 * Aquí se traduce eso a la API Gmac_Ip del RTD (anillo 0, por sondeo):
 *
 *   TX: Gmac_Ip_GetTxBuff -> copiar pbuf -> Gmac_Ip_SendFrame
 *       -> Gmac_Ip_GetTransmitStatus (OBLIGATORIO: restaura el puntero del
 *          buffer en el descriptor; si no se llama, el anillo se queda sin
 *          buffers tras N tramas).
 *   RX: Gmac_Ip_ReadFrame -> copiar a pbuf -> Gmac_Ip_ProvideRxBuff
 *       (devolver SIEMPRE el buffer al driver, o el anillo RX se llena y la
 *        recepción se detiene: es el "Diagnóstico" de M05 en el PDF).
 *
 * Se copia en vez de usar zero-copy: los buffers del RTD viven en la RAM
 * no-cacheable y los pbuf en RAM normal, así no hay problemas de caché.
 */
#include "ethernetif_gmac.h"
#include "board_eth.h"
#include "eth_time.h"
#include "Gmac_Ip.h"

#include "lwip/opt.h"
#include "lwip/pbuf.h"
#include "lwip/etharp.h"
#include "lwip/stats.h"
#include "netif/ethernet.h"
#include <string.h>

#define ETH_RING          0U
#define ETH_MTU           1500U
#define TX_WAIT_MS        5U

static EthIfStats s_stats;
static eth_rx_hook_t s_rx_hook = NULL;

void ethernetif_gmac_set_rx_hook(eth_rx_hook_t hook)
{
    s_rx_hook = hook;
}

const EthIfStats *ethernetif_gmac_stats(void)
{
    return &s_stats;
}

static err_t low_level_output(struct netif *netif, struct pbuf *p)
{
    Gmac_Ip_BufferType buf;
    Gmac_Ip_StatusType st;
    uint32_t t0;
    (void)netif;

    if (p->tot_len > (ETH_MTU + 14U)) {
        s_stats.tx_errors++;
        return ERR_BUF;
    }

    /* 1) Pedir un buffer del anillo TX (puede estar ocupado un momento). */
    t0 = eth_millis();
    do {
        buf.Data = NULL_PTR;
        buf.Length = p->tot_len;
        st = Gmac_Ip_GetTxBuff(ETH_GMAC_INST, ETH_RING, &buf, NULL_PTR);
    } while ((st == GMAC_STATUS_TX_BUFF_BUSY) &&
             ((uint32_t)(eth_millis() - t0) < TX_WAIT_MS));
    if (st != GMAC_STATUS_SUCCESS) {
        s_stats.tx_busy++;
        LINK_STATS_INC(link.memerr);
        return ERR_MEM;
    }

    /* 2) Copiar la cadena de pbufs y enviar. El MAC agrega preámbulo, relleno
     *    a 60 B y FCS (como dice la nota de M01). */
    (void)pbuf_copy_partial(p, buf.Data, p->tot_len, 0U);
    buf.Length = p->tot_len;
    st = Gmac_Ip_SendFrame(ETH_GMAC_INST, ETH_RING, &buf, NULL_PTR);
    if (st != GMAC_STATUS_SUCCESS) {
        s_stats.tx_errors++;
        return ERR_IF;
    }

    /* 3) Esperar la confirmación: libera el descriptor. 1518 B a 100 Mb/s ≈ 122 µs. */
    t0 = eth_millis();
    do {
        st = Gmac_Ip_GetTransmitStatus(ETH_GMAC_INST, ETH_RING, &buf, NULL_PTR);
    } while ((st == GMAC_STATUS_BUSY) &&
             ((uint32_t)(eth_millis() - t0) < TX_WAIT_MS));

    s_stats.tx_frames++;
    LINK_STATS_INC(link.xmit);
    return ERR_OK;
}

uint32_t ethernetif_gmac_poll(struct netif *netif)
{
    Gmac_Ip_BufferType buf;
    Gmac_Ip_RxInfoType info;
    uint32_t n = 0U;

    while (n < 16U) {   /* acotar para no acaparar el lazo principal */
        struct pbuf *p;

        buf.Data = NULL_PTR;
        buf.Length = 0U;
        if (Gmac_Ip_ReadFrame(ETH_GMAC_INST, ETH_RING, &buf, &info) != GMAC_STATUS_SUCCESS) {
            break;                                   /* RX_QUEUE_EMPTY */
        }
        n++;

        if (info.ErrMask != 0U) {
            s_stats.rx_errors++;
            LINK_STATS_INC(link.err);
        } else {
            uint16_t len = buf.Length;
            s_stats.rx_frames++;
            LINK_STATS_INC(link.recv);
            if (s_rx_hook != NULL) {
                s_rx_hook(buf.Data, len);
            }
            p = pbuf_alloc(PBUF_RAW, len, PBUF_POOL);
            if (p != NULL) {
                (void)pbuf_take(p, buf.Data, len);
                if (netif->input(p, netif) != ERR_OK) {
                    pbuf_free(p);
                }
            } else {
                s_stats.rx_drops++;
                LINK_STATS_INC(link.memerr);
            }
        }
        /* Devolver el buffer al driver SIEMPRE (también en error). */
        Gmac_Ip_ProvideRxBuff(ETH_GMAC_INST, ETH_RING, &buf);
    }
    return n;
}

err_t ethernetif_gmac_init(struct netif *netif)
{
    static const uint8_t mac[6] = ETH_MAC_ADDR;

    netif->name[0] = 'e';
    netif->name[1] = '0';
    netif->output = etharp_output;           /* IP -> ARP -> trama */
    netif->linkoutput = low_level_output;    /* trama -> GMAC */
    netif->mtu = ETH_MTU;
    netif->hwaddr_len = ETH_HWADDR_LEN;
    memcpy(netif->hwaddr, mac, ETH_HWADDR_LEN);
    netif->flags = NETIF_FLAG_BROADCAST | NETIF_FLAG_ETHARP | NETIF_FLAG_ETHERNET;

    Gmac_Ip_SetMacAddr(ETH_GMAC_INST, mac);
    return ERR_OK;
}
