/*
 * main.c — Práctica Ethernet M03–M05 en la FRDM-A-S32K344 ("Tlaloc")
 * Módulo 4 Comunicaciones Digitales · lwIP 2.2.1 bare-metal + RTD Gmac_Ip
 *
 *   M03  ping (ICMP), servidor TCP echo :5000, telemetría UDP -> PC :5005 cada 1 s
 *   M04  IP estática 192.168.10.20/24, gw .1; PC en 192.168.10.70
 *   M05  tabla CAM alimentada con el tráfico REAL que entra por el RJ45:
 *        puerto 0 = cable RJ45, puerto 1 = CPU (la propia tarjeta)
 *
 * Consola (USB J11, 115200 8N1): enlace, IP, contadores y tabla CAM cada 5 s.
 * LED: rojo = sin enlace · verde = enlace · azul parpadea = tramas recibidas.
 */
#include "Clock_Ip.h"
#include "Gmac_Ip.h"
#include "board_eth.h"
#include "eth_console.h"
#include "eth_time.h"
#include "eth_phy_ksz8091.h"
#include "ethernetif_gmac.h"

#include "eth_lab_config.h"
#include "eth_m03_raw.h"
#include "eth_m04.h"
#include "eth_m05.h"

#include "lwip/init.h"
#include "lwip/netif.h"
#include "lwip/timeouts.h"
#include "lwip/stats.h"
#include "netif/ethernet.h"

#define CAM_PORT_RJ45   0U
#define CAM_PORT_CPU    1U

static struct netif s_netif;
static uint32_t s_cam_unicast, s_cam_flood, s_cam_filter;

static void led(uint8_t r, uint8_t g, uint8_t b)
{
    Siul2_Dio_Ip_WritePin(ETH_LED_PORT, ETH_LED_R, r);
    Siul2_Dio_Ip_WritePin(ETH_LED_PORT, ETH_LED_G, g);
    Siul2_Dio_Ip_WritePin(ETH_LED_PORT, ETH_LED_B, b);
}

static void print_mac(const uint8_t m[6])
{
    con_printf("%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]);
}

/* M05 con tráfico real: cada trama que entra por el RJ45 pasa por la CAM. */
static void rx_hook(const uint8_t *frame, uint16_t len)
{
    CamDecision d;
    if (len < 14U) {
        return;
    }
    d = M05_LearnAndForward(CAM_PORT_RJ45, &frame[6], &frame[0], eth_millis() / 1000U);
    if (d.action == CAM_UNICAST)     { s_cam_unicast++; }
    else if (d.action == CAM_FLOOD)  { s_cam_flood++; }
    else                             { s_cam_filter++; }
}

static void print_status(void)
{
    const EthIfStats *s = ethernetif_gmac_stats();
    const CamEntry *t = M05_Table();
    PhyLinkStatus ph;

    (void)phy_get_status(&ph);
    con_printf("\n[%lu s] enlace %s", (unsigned long)(eth_millis() / 1000U),
               ph.link ? "ARRIBA" : "abajo");
    if (ph.link) {
        con_printf(" %s %s", ph.speed100 ? "100M" : "10M", ph.full_duplex ? "full" : "HALF");
    }
    con_printf(" | IP %s/%d\n", ip4addr_ntoa(netif_ip4_addr(&s_netif)),
               M04_PrefixLength(netif_ip4_netmask(&s_netif)));
    con_printf("  GMAC rx %lu (err %lu, drop %lu)  tx %lu (busy %lu, err %lu)\n",
               (unsigned long)s->rx_frames, (unsigned long)s->rx_errors,
               (unsigned long)s->rx_drops, (unsigned long)s->tx_frames,
               (unsigned long)s->tx_busy, (unsigned long)s->tx_errors);
    con_printf("  M03 TCP clientes %lu, bytes eco %lu | ICMP rx %u\n",
               (unsigned long)M03_TcpClientsServed(), (unsigned long)M03_TcpBytesEchoed(),
               (unsigned)lwip_stats.icmp.recv);
    con_printf("  M05 CAM %u/%u entradas | unicast %lu flood %lu filtro %lu\n",
               M05_Count(), (unsigned)CAM_SIZE, (unsigned long)s_cam_unicast,
               (unsigned long)s_cam_flood, (unsigned long)s_cam_filter);
    for (uint8_t i = 0U; i < CAM_SIZE; i++) {
        if (t[i].valid) {
            con_printf("    ");
            print_mac(t[i].mac);
            con_printf("  puerto %u (%s)  visto hace %lu s\n", t[i].port,
                       t[i].port == CAM_PORT_CPU ? "CPU" : "RJ45",
                       (unsigned long)(eth_millis() / 1000U - t[i].last_seen_s));
        }
    }
}

static void fatal(const char *msg)
{
    con_printf("\nERROR: %s\n", msg);
    for (;;) {
        led(1U, 0U, 0U);
        eth_delay_ms(150U);
        led(0U, 0U, 0U);
        eth_delay_ms(150U);
    }
}

int main(void)
{
    static const uint8_t own_mac[6] = ETH_MAC_ADDR;
    static const uint8_t bcast[6] = { 0xFFU, 0xFFU, 0xFFU, 0xFFU, 0xFFU, 0xFFU };
    uint16_t id1 = 0U, id2 = 0U;
    int phy_addr;
    bool link_was_up = false;
    uint32_t t_phy = 0U, t_udp = 0U, t_stat = 0U, seq = 0U;

    /* 1) Reloj, pines, tiempo y consola (mismo orden que Motores_AMR). */
    (void)Clock_Ip_Init(&Clock_Ip_aClockConfig[0]);
    (void)Siul2_Port_Ip_Init(ETH_PINS_COUNT, ETH_PINS_CFG);
    eth_time_init();
    con_init();
    led(1U, 0U, 0U);
    con_printf("\n=== Tlaloc Ethernet M03-M05 (lwIP %s) ===\n", LWIP_VERSION_STRING);

    /* 2) PHY fuera de reset ANTES del GMAC: sin REF_CLK de la PHY el reset
     *    por software del DMA (DMA_MODE[SWR]) nunca termina. */
    phy_hw_reset();

    /* Los muxes AUX7/AUX8 (EMAC RX/TX) usan el REF_CLK de 50 MHz que entrega
     * la PHY por PTC0. En el primer Clock_Ip_Init la PHY podía estar en reset
     * (sin reloj) y el cambio de mux no se completa: se reaplica ya con reloj. */
    (void)Clock_Ip_Init(&Clock_Ip_aClockConfig[0]);

    /* 3) Interfaz RMII: DCM_GPR DCMRWF1[MAC_CONF_SEL] = 0b10 (RM S32K3xx, DCM_GPR). */
    IP_DCM_GPR->DCMRWF1 = (IP_DCM_GPR->DCMRWF1 & ~DCM_GPR_DCMRWF1_MAC_CONF_SEL_MASK)
                          | DCM_GPR_DCMRWF1_MAC_CONF_SEL(2U);

    /* 4) GMAC con la configuración de Config Tools. */
    if (Gmac_Ip_Init(ETH_GMAC_INST, ETH_GMAC_CFG) != GMAC_STATUS_SUCCESS) {
        fatal("Gmac_Ip_Init timeout: no hay REF_CLK de 50 MHz en PTC0. "
              "Revisa pin PTC0, reloj EMAC en Clocks y el reset de la PHY (PTE21).");
    }
    Gmac_Ip_EnableMDIO(ETH_GMAC_INST, FALSE, ETH_GMAC_MODULE_HZ);

    /* 5) PHY por MDIO (M02: MDIO es administración, no tráfico IP). */
    phy_addr = phy_init(&id1, &id2);
    if (phy_addr < 0) {
        fatal("ninguna PHY responde por MDIO (PTD16/PTD17).");
    }
    con_printf("PHY en direccion %d, ID %04X:%04X %s\n", phy_addr, id1, id2,
               (id1 == 0x0022U && (id2 & 0xFFF0U) == 0x1560U) ? "(KSZ8091 OK)" : "(ID inesperado)");

    /* 6) lwIP + M04: interfaz con IP estática. */
    lwip_init();
    (void)netif_add_noaddr(&s_netif, NULL, ethernetif_gmac_init, ethernet_input);
    netif_set_default(&s_netif);
    if (!M04_ConfigureStaticIp(&s_netif)) {
        fatal("configuracion IPv4 inconsistente (gateway o PC fuera de la subred).");
    }
    netif_set_link_down(&s_netif);           /* hasta que la PHY reporte enlace */

    /* 7) M03: servidor TCP echo. M05: la CPU es el puerto 1 de la CAM. */
    if (M03_TcpEchoStart(LAB_TCP_ECHO_PORT) != ERR_OK) {
        fatal("no se pudo abrir el servidor TCP.");
    }
    M05_Reset();
    (void)M05_LearnAndForward(CAM_PORT_CPU, own_mac, bcast, 0U);
    ethernetif_gmac_set_rx_hook(rx_hook);

    con_printf("IP %s  MAC ", ip4addr_ntoa(netif_ip4_addr(&s_netif)));
    print_mac(own_mac);
    con_printf("\nPC: 192.168.10.70/24 -> ping 192.168.10.20 ; python cliente_m03.py 192.168.10.20\n");

    /* 8) Lazo principal: todo lwIP corre aquí (NO_SYS=1). */
    for (;;) {
        const uint32_t now = eth_millis();

        if (ethernetif_gmac_poll(&s_netif) != 0U) {
            Siul2_Dio_Ip_WritePin(ETH_LED_PORT, ETH_LED_B, 1U);
        }
        sys_check_timeouts();                 /* ARP, retransmisiones TCP */

        if ((uint32_t)(now - t_phy) >= 250U) {   /* enlace de la PHY cada 250 ms */
            PhyLinkStatus ph;
            t_phy = now;
            Siul2_Dio_Ip_WritePin(ETH_LED_PORT, ETH_LED_B, 0U);
            if (phy_get_status(&ph) && (ph.link != link_was_up)) {
                link_was_up = ph.link;
                if (ph.link) {
                    Gmac_Ip_SetSpeed(ETH_GMAC_INST, ph.speed100 ? GMAC_SPEED_100M : GMAC_SPEED_10M);
                    Gmac_Ip_EnableController(ETH_GMAC_INST);
                    netif_set_link_up(&s_netif);
                    led(0U, 1U, 0U);
                    con_printf("enlace ARRIBA %s %s\n", ph.speed100 ? "100M" : "10M",
                               ph.full_duplex ? "full" : "HALF (el GMAC esta en full: revisar)");
                } else {
                    netif_set_link_down(&s_netif);
                    led(1U, 0U, 0U);
                    con_printf("enlace abajo\n");
                }
            }
        }

        if (link_was_up && ((uint32_t)(now - t_udp) >= 1000U)) {   /* M03 UDP */
            t_udp = now;
            (void)M03_UdpTelemetrySend(seq++, 234);   /* 23.4 °C, como el PDF */
        }

        if ((uint32_t)(now - t_stat) >= 5000U) {
            t_stat = now;
            /* la CPU no "transmite" por la CAM: se refresca para que no caduque */
            (void)M05_LearnAndForward(CAM_PORT_CPU, own_mac, bcast, now / 1000U);
            print_status();
        }
    }
}
