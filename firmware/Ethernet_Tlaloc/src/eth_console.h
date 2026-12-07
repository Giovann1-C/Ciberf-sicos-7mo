/* eth_console.h — printf mínimo por LPUART6 (USB J11), por sondeo */
#ifndef ETH_CONSOLE_H
#define ETH_CONSOLE_H

void con_init(void);
void con_printf(const char *fmt, ...);

#endif
