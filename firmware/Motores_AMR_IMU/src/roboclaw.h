/* RoboClaw en modo Packet Serial (Basicmicro). Valores multibyte en BIG-endian.
 * CRC16: poli 0x1021, inicio 0x0000, sobre [direccion, comando, datos...].
 * Comandos usados:
 *   16/17  leer encoder M1/M2  -> cuenta u32, estado u8, CRC
 *   24     leer bateria principal -> u16 en decimas de volt, CRC
 *   34     duty M1 y M2 con signo (-32767..32767) -> responde 0xFF */
#ifndef ROBOCLAW_H
#define ROBOCLAW_H

#include <stdbool.h>
#include <stdint.h>

uint16_t rc_crc16(const uint8_t *d, uint32_t n);
bool rc_read_encoder(uint8_t unit, uint8_t addr, uint8_t motor, int32_t *count);
bool rc_duty_m1m2(uint8_t unit, uint8_t addr, int16_t d1, int16_t d2);
bool rc_read_main_battery(uint8_t unit, uint8_t addr, uint16_t *decivolts);

/* cmd 21: texto de version, hasta 48 bytes. Devuelve true si llego completo y con CRC bueno;
 * si llego texto pero el CRC no cuadra, devuelve false y deja el texto en ver (para diagnostico). */
bool rc_read_version(uint8_t unit, uint8_t addr, char ver[49]);

/* Diagnostico de comunicacion por unidad (se cuenta en cada transaccion).
 *   timeout: no llego ningun byte          -> cable, RoboClaw apagado o reiniciado
 *   partial: llegaron menos bytes de los esperados -> bytes perdidos (ruido en la linea)
 *   crc:     llegaron todos pero el CRC no cuadra  -> bytes corrompidos (ruido)
 *   nack:    el duty no se confirmo con 0xFF       -> el RoboClaw recibio basura y no la acepto */
enum { RC_E_NONE = 0, RC_E_TIMEOUT, RC_E_PARTIAL, RC_E_CRC, RC_E_NACK };
typedef struct {
    uint32_t ok, timeout, partial, crc, nack;
    uint8_t  last_err;    /* RC_E_* del ultimo fallo        */
    uint8_t  last_cmd;    /* comando del ultimo fallo       */
    uint8_t  last_n;      /* bytes recibidos en ese fallo   */
    uint8_t  last_b0;     /* primer byte recibido (si hubo) */
} rc_diag_t;
const rc_diag_t *rc_diag(uint8_t unit);
void rc_diag_reset(void);

#endif
