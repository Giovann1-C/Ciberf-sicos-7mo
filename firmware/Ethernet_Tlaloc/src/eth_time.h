/* eth_time.h — base de tiempo en ms con el contador de ciclos DWT
 * (mismo método que Motores_AMR: no hay timers que configurar). */
#ifndef ETH_TIME_H
#define ETH_TIME_H

#include <stdint.h>

void     eth_time_init(void);
uint32_t eth_millis(void);          /* llamarla seguido (< 26 s entre llamadas) */
void     eth_delay_ms(uint32_t ms);

#endif
