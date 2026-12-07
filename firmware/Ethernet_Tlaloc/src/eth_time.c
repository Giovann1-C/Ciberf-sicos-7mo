#include "eth_time.h"
#include "board_eth.h"

#define DEMCR      (*(volatile uint32_t *)0xE000EDFCUL)
#define DWT_CTRL   (*(volatile uint32_t *)0xE0001000UL)
#define DWT_CYCCNT (*(volatile uint32_t *)0xE0001004UL)

static uint32_t s_last_cyc, s_ms, s_acc;

void eth_time_init(void)
{
    DEMCR |= (1UL << 24);   /* TRCENA */
    DWT_CYCCNT = 0U;
    DWT_CTRL |= 1UL;        /* CYCCNTENA */
    s_last_cyc = DWT_CYCCNT;
}

uint32_t eth_millis(void)
{
    const uint32_t c = DWT_CYCCNT;
    const uint32_t per_ms = ETH_CPU_HZ / 1000UL;
    s_acc += c - s_last_cyc;
    s_last_cyc = c;
    while (s_acc >= per_ms) {
        s_acc -= per_ms;
        s_ms++;
    }
    return s_ms;
}

void eth_delay_ms(uint32_t ms)
{
    const uint32_t t0 = eth_millis();
    while ((uint32_t)(eth_millis() - t0) < ms) {
    }
}

/* lwIP (NO_SYS=1) pide el tiempo en ms con sys_now() */
#include "lwip/sys.h"
u32_t sys_now(void)
{
    return eth_millis();
}
