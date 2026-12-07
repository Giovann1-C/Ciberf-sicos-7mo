/* Consola por LPUART6: el RTD inicializa con la config de Config Tools y
 * luego se escribe DATA por sondeo (lo que ya funcionó en la práctica MQTT). */
#include "eth_console.h"
#include "board_eth.h"
#include "eth_time.h"
#include <stdarg.h>
#include <stdio.h>

static void con_putc(char ch)
{
    const uint32_t t0 = eth_millis();
    while ((ETH_CONSOLE->STAT & LPUART_STAT_TDRE_MASK) == 0U) {
        if ((uint32_t)(eth_millis() - t0) > 20U) {
            return;                /* no colgar el firmware si la UART se atora */
        }
    }
    ETH_CONSOLE->DATA = (uint32_t)(uint8_t)ch;
}

void con_init(void)
{
    Lpuart_Uart_Ip_Init(ETH_CONSOLE_INST, &ETH_CONSOLE_CFG);
    ETH_CONSOLE->CTRL |= LPUART_CTRL_TE_MASK | LPUART_CTRL_RE_MASK;
}

void con_printf(const char *fmt, ...)
{
    char buf[160];
    va_list ap;
    int n;
    va_start(ap, fmt);
    n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n > (int)sizeof(buf) - 1) {
        n = (int)sizeof(buf) - 1;
    }
    for (int i = 0; i < n; i++) {
        if (buf[i] == '\n') {
            con_putc('\r');
        }
        con_putc(buf[i]);
    }
}
