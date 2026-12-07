/*
 * eth_m04.c — M04: IPv4 estática y prueba de subred con lwIP
 *
 * Basado en el ejemplo M04 del PDF. Cambios:
 *   - netif_set_up() y netif_set_link_up() se llaman aquí (el PDF solo
 *     los menciona en el texto; sin ellos la interfaz queda abajo).
 *   - Se valida que el gateway pertenezca a la subred antes de aplicar.
 *   - Utilidades de subred (prefijo, red, broadcast, hosts).
 *
 * Nota de orden de bytes: ip4_addr_get_u32() entrega la IP en ORDEN DE RED.
 * Para la AND de la máscara da igual (es bit a bit), pero para contar bits
 * del prefijo o sumar hosts hay que pasar a orden de host con lwip_ntohl().
 */
#include "eth_m04.h"
#include "eth_lab_config.h"

/* IP4_ADDR(&x, LAB_BOARD_IP) no compila: el preprocesador cuenta los
 * argumentos ANTES de expandir LAB_BOARD_IP (ve 2, no 5). Este paso
 * intermedio fuerza la expansión de "192, 168, 10, 20" primero. */
#define LAB_IP4_SET(addr, ...)  IP4_ADDR(addr, __VA_ARGS__)

bool M04_InSubnet(const ip4_addr_t *ip, const ip4_addr_t *network,
                  const ip4_addr_t *mask)
{
    return ((ip4_addr_get_u32(ip) & ip4_addr_get_u32(mask)) ==
            (ip4_addr_get_u32(network) & ip4_addr_get_u32(mask)));
}

bool M04_MaskIsValid(const ip4_addr_t *mask)
{
    uint32_t m = lwip_ntohl(ip4_addr_get_u32(mask));
    uint32_t inv = ~m;
    /* ~m debe ser de la forma 0..01..1  ->  inv & (inv + 1) == 0 */
    return (inv & (inv + 1U)) == 0U;
}

int M04_PrefixLength(const ip4_addr_t *mask)
{
    uint32_t m = lwip_ntohl(ip4_addr_get_u32(mask));
    int bits = 0;
    if (!M04_MaskIsValid(mask)) {
        return -1;
    }
    while ((m & 0x80000000UL) != 0U) {
        bits++;
        m <<= 1;
    }
    return bits;
}

void M04_NetworkAddr(const ip4_addr_t *ip, const ip4_addr_t *mask,
                     ip4_addr_t *network)
{
    ip4_addr_set_u32(network, ip4_addr_get_u32(ip) & ip4_addr_get_u32(mask));
}

void M04_BroadcastAddr(const ip4_addr_t *ip, const ip4_addr_t *mask,
                       ip4_addr_t *broadcast)
{
    ip4_addr_set_u32(broadcast,
                     ip4_addr_get_u32(ip) | ~ip4_addr_get_u32(mask));
}

uint32_t M04_UsableHosts(const ip4_addr_t *mask)
{
    int p = M04_PrefixLength(mask);
    if ((p < 0) || (p > 30)) {
        return 0U;   /* /31 y /32 son casos especiales (enlaces p2p, host) */
    }
    return (1UL << (32 - p)) - 2U;
}

bool M04_ConfigureStaticIp(struct netif *netif)
{
    ip4_addr_t ip, mask, gw, network, pc_ip;

    LAB_IP4_SET(&ip,      LAB_BOARD_IP);
    LAB_IP4_SET(&mask,    LAB_NETMASK);
    LAB_IP4_SET(&gw,      LAB_GATEWAY);
    LAB_IP4_SET(&network, LAB_NETWORK);
    LAB_IP4_SET(&pc_ip,   LAB_PC_IP);

    if (!M04_MaskIsValid(&mask) || !M04_InSubnet(&gw, &network, &mask)) {
        return false;
    }

    netif_set_addr(netif, &ip, &mask, &gw);
    netif_set_up(netif);
    netif_set_link_up(netif);   /* idealmente al confirmar link en la PHY (BMSR) */

    /* La PC debe estar en la misma subred para hablar sin gateway. */
    return M04_InSubnet(&pc_ip, &network, &mask);
}
