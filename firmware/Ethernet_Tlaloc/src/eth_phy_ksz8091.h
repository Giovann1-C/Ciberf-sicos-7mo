/* eth_phy_ksz8091.h — PHY KSZ8091RNDIA de la FRDM-A-S32K344 por MDIO */
#ifndef ETH_PHY_KSZ8091_H
#define ETH_PHY_KSZ8091_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool link;
    bool speed100;
    bool full_duplex;
} PhyLinkStatus;

/* Pulso de reset en PTE21. Llamar ANTES de Gmac_Ip_Init: el reset de la
 * EMAC no termina si la PHY no entrega REF_CLK (RM S32K3xx, cap. EMAC). */
void phy_hw_reset(void);

/* Busca la PHY (dir. 0..31), verifica el ID y arranca autonegociación.
 * Devuelve la dirección encontrada o -1. id1/id2 quedan para diagnóstico. */
int  phy_init(uint16_t *id1, uint16_t *id2);

/* Lee BMSR + registro de control 1 (0x1E) y entrega el estado del enlace. */
bool phy_get_status(PhyLinkStatus *st);

#endif
