/*
 * eth_phy_ksz8091.c — PHY por MDIO (cláusula 22) con Gmac_Ip_MDIORead/Write.
 *
 * Registros IEEE 802.3 estándar:
 *   0x00 BMCR  (bit 15 reset, 12 autoneg enable, 9 restart autoneg)
 *   0x01 BMSR  (bit 2 link status — latch-low: se lee dos veces, 5 AN complete)
 *   0x02/0x03 PHYID1/PHYID2  (Micrel/Microchip: ID1 = 0x0022, ID2 = 0x156x)
 * Específico KSZ8091:
 *   0x1E PHY Control 1, bits [2:0] modo de operación:
 *        1 = 10 HD, 2 = 100 HD, 5 = 10 FD, 6 = 100 FD
 * No se toca 0x1F (selección de reloj RMII): se deja el strap de la placa.
 */
#include "eth_phy_ksz8091.h"
#include "board_eth.h"
#include "eth_time.h"
#include "Gmac_Ip.h"

#define REG_BMCR     0x00U
#define REG_BMSR     0x01U
#define REG_PHYID1   0x02U
#define REG_PHYID2   0x03U
#define REG_PHYCTRL1 0x1EU

#define BMCR_RESET       (1U << 15)
#define BMCR_AN_ENABLE   (1U << 12)
#define BMCR_AN_RESTART  (1U << 9)
#define BMSR_LINK        (1U << 2)

#define MDIO_TIMEOUT_MS  5U

static uint8_t s_phy_addr = 0U;

static bool mdio_rd(uint8_t addr, uint8_t reg, uint16_t *val)
{
    uint16 v = 0U;
    if (Gmac_Ip_MDIORead(ETH_GMAC_INST, addr, reg, &v, MDIO_TIMEOUT_MS)
        != GMAC_STATUS_SUCCESS) {
        return false;
    }
    *val = (uint16_t)v;
    return true;
}

static bool mdio_wr(uint8_t addr, uint8_t reg, uint16_t val)
{
    return Gmac_Ip_MDIOWrite(ETH_GMAC_INST, addr, reg, val, MDIO_TIMEOUT_MS)
           == GMAC_STATUS_SUCCESS;
}

void phy_hw_reset(void)
{
    Siul2_Dio_Ip_WritePin(ETH_PHY_RST_PORT, ETH_PHY_RST_PIN, 0U);
    eth_delay_ms(20U);                   /* KSZ8091: >= 10 ms en bajo */
    Siul2_Dio_Ip_WritePin(ETH_PHY_RST_PORT, ETH_PHY_RST_PIN, 1U);
    eth_delay_ms(100U);                  /* REF_CLK estable y straps leídos */
}

int phy_init(uint16_t *id1, uint16_t *id2)
{
    uint16_t a = 0U, b = 0U, bmcr = 0U;
    int found = -1;

    for (uint8_t addr = 0U; addr < 32U; addr++) {
        if (mdio_rd(addr, REG_PHYID1, &a) && (a != 0xFFFFU) && (a != 0x0000U)) {
            (void)mdio_rd(addr, REG_PHYID2, &b);
            found = (int)addr;
            break;
        }
    }
    *id1 = a;
    *id2 = b;
    if (found < 0) {
        return -1;
    }
    s_phy_addr = (uint8_t)found;

    /* Reset por software y autonegociación (anuncia 10/100 HD/FD por defecto). */
    (void)mdio_wr(s_phy_addr, REG_BMCR, BMCR_RESET);
    for (uint32_t i = 0U; i < 50U; i++) {
        eth_delay_ms(2U);
        if (mdio_rd(s_phy_addr, REG_BMCR, &bmcr) && ((bmcr & BMCR_RESET) == 0U)) {
            break;
        }
    }
    (void)mdio_wr(s_phy_addr, REG_BMCR, BMCR_AN_ENABLE | BMCR_AN_RESTART);
    return found;
}

bool phy_get_status(PhyLinkStatus *st)
{
    uint16_t bmsr = 0U, ctrl1 = 0U;

    /* BMSR.link es latch-low: la 1a lectura reporta si se cayó desde la última vez. */
    if (!mdio_rd(s_phy_addr, REG_BMSR, &bmsr) || !mdio_rd(s_phy_addr, REG_BMSR, &bmsr)) {
        return false;
    }
    st->link = (bmsr & BMSR_LINK) != 0U;
    st->speed100 = false;
    st->full_duplex = false;
    if (st->link && mdio_rd(s_phy_addr, REG_PHYCTRL1, &ctrl1)) {
        uint16_t mode = ctrl1 & 0x7U;
        st->speed100 = (mode == 2U) || (mode == 6U);
        st->full_duplex = (mode == 5U) || (mode == 6U);
    }
    return true;
}
