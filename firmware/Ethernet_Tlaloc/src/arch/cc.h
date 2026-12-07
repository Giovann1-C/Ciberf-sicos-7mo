/* arch/cc.h — adaptación de lwIP al compilador (arm-none-eabi-gcc + newlib) */
#ifndef LWIP_ARCH_CC_H
#define LWIP_ARCH_CC_H

#include <stdint.h>
#include <stdlib.h>

#define BYTE_ORDER  LITTLE_ENDIAN      /* Cortex-M7 */
#define LWIP_TIMEVAL_PRIVATE 0
#define LWIP_NO_UNISTD_H     1         /* newlib bare-metal: lwIP no necesita unistd.h */

/* Mensajes de diagnóstico y aserciones: a la consola LPUART6 */
void con_printf(const char *fmt, ...);
#define LWIP_PLATFORM_DIAG(x)   do { con_printf x; } while (0)
#define LWIP_PLATFORM_ASSERT(x) do { con_printf("lwIP assert: %s (%s:%d)\n", \
                                     x, __FILE__, __LINE__); for (;;) {} } while (0)

/* Aleatorio para puertos/ISN de TCP: contador de ciclos DWT */
#define LWIP_RAND() ((u32_t)(*(volatile uint32_t *)0xE0001004UL))

#endif
