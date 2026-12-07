/*
 * eth_m04.h — M04: direccionamiento IPv4 estático y subredes
 */
#ifndef ETH_M04_H
#define ETH_M04_H

#include <stdbool.h>
#include <stdint.h>
#include "lwip/ip4_addr.h"
#include "lwip/netif.h"

/* ¿ip y network caen en la misma red bajo mask? */
bool M04_InSubnet(const ip4_addr_t *ip, const ip4_addr_t *network,
                  const ip4_addr_t *mask);

/* La máscara es válida si sus unos son contiguos (11..1100..0). */
bool M04_MaskIsValid(const ip4_addr_t *mask);

/* Longitud de prefijo CIDR (/24 -> 24). -1 si la máscara es inválida. */
int M04_PrefixLength(const ip4_addr_t *mask);

/* Dirección de red e IP de broadcast de ip/mask. */
void M04_NetworkAddr(const ip4_addr_t *ip, const ip4_addr_t *mask,
                     ip4_addr_t *network);
void M04_BroadcastAddr(const ip4_addr_t *ip, const ip4_addr_t *mask,
                       ip4_addr_t *broadcast);

/* Hosts utilizables (2^(32-prefijo) - 2). */
uint32_t M04_UsableHosts(const ip4_addr_t *mask);

/*
 * Aplica IP/máscara/gateway del laboratorio a la interfaz y la levanta.
 * Devuelve false si el gateway no está en la subred (configuración
 * inconsistente: lwIP no podría alcanzarlo).
 */
bool M04_ConfigureStaticIp(struct netif *netif);

#endif /* ETH_M04_H */
