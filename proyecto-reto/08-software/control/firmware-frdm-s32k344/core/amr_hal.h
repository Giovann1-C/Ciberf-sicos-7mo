/* Capa de abstraccion de hardware. El nucleo (amr_app, roboclaw, amr_proto) solo usa esto.
 * Implementaciones:
 *   port/s32k3_rtd/hal_s32k3.c  -> FRDM-A-S32K344 con drivers RTD (S32 Design Studio)
 *   port/posix/hal_posix.c      -> PC Linux: puerto virtual + RoboClaw y motores simulados */
#ifndef AMR_HAL_H
#define AMR_HAL_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t id;        /* 11 o 29 bits */
    bool     ext;       /* true = identificador extendido de 29 bits */
    uint8_t  dlc;       /* 0..8 */
    uint8_t  data[8];
} amr_can_frame_t;

void     hal_init(void);
uint32_t hal_millis(void);                       /* monotono, con vuelta a 2^32 */

/* Enlace con la NUC (USB-serie). Ambas funciones NO bloquean. */
uint32_t hal_nuc_read(uint8_t *buf, uint32_t max); /* bytes leidos (0 si no hay)   */
void     hal_nuc_write(const uint8_t *buf, uint32_t len);

/* RoboClaw (UART). send descarta lo que hubiera pendiente de recibir y manda tx.
 * recv devuelve 1 si llego un byte antes del timeout, 0 si no. */
void     hal_rc_send(uint8_t unit, const uint8_t *tx, uint32_t tx_len);
uint32_t hal_rc_recv(uint8_t unit, uint8_t *byte, uint32_t timeout_ms);

/* CAN. send devuelve false si no hay buzon libre; poll devuelve true si saco una trama. */
bool     hal_can_send(const amr_can_frame_t *f);
bool     hal_can_poll(amr_can_frame_t *f);

/* I2C maestro (IMU). Bloqueantes con timeout corto; devuelven false si el esclavo no contesta (NACK/timeout).
 * addr7 = direccion de 7 bits. write manda tx (registro + datos) con STOP. read_reg escribe el registro sin
 * STOP (repeated start) y lee n bytes. */
bool     hal_i2c_write(uint8_t addr7, const uint8_t *tx, uint32_t n);
bool     hal_i2c_read_reg(uint8_t addr7, uint8_t reg, uint8_t *rx, uint32_t n);

bool     hal_estop_active(void);                /* entrada del paro (true = paro) */
void     hal_led(uint8_t idx, bool on);          /* 0 = vida, 1 = enlace NUC, 2 = falla */

#endif
