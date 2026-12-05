/* I2C maestro en el LPI2C1 de la FRDM-A-S32K344, por registros (sin el componente de NXP).
 * Pines (Config Tools): PTC6 = LPI2C1_SDA (J2-17), PTC7 = LPI2C1_SCL (J2-19). Reloj: 40 MHz (AIPS_SLOW).
 * Velocidad ~370-400 kHz. Probado el 2026-11-24 con el MPU-6500: mas de 28 000 lecturas sin error.
 * Cada transaccion tiene tiempo limite (HAL_I2C_TIMEOUT_MS): si el dispositivo no contesta, regresa false
 * y deja el bus listo para la siguiente. Bloquea mientras dura la transaccion (~0.45 ms para leer 14 bytes). */
#ifndef HAL_I2C_S32K3_H
#define HAL_I2C_S32K3_H

#include <stdbool.h>
#include <stdint.h>

#define HAL_I2C_TIMEOUT_MS  5u

void hal_i2c_init(void);
bool hal_i2c_probe(uint8_t addr);                                   /* true si alguien contesta (ACK) */
bool hal_i2c_write_reg(uint8_t addr, uint8_t reg, uint8_t val);
bool hal_i2c_read_regs(uint8_t addr, uint8_t reg, uint8_t *buf, uint32_t n);   /* n = 1..256 */

#endif
