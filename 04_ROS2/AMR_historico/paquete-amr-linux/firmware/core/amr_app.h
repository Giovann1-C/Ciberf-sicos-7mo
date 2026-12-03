/* Aplicacion del AMR en la FRDM: enlace NUC, watchdog, cinematica, PI por rueda,
 * RoboClaw y puerta CAN. Sin RTOS: llamar amr_app_step() lo mas seguido posible. */
#ifndef AMR_APP_H
#define AMR_APP_H

#include <stdint.h>

typedef struct {
    uint32_t frames_ok, crc_errors, cmd_count, can_tx, can_rx, can_drop, rc_errors;
    uint16_t flags;
    float    w_ref[4], w_meas[4];
    int16_t  duty[4];
} amr_stats_t;

void amr_app_init(void);
void amr_app_step(uint32_t now_ms);
const amr_stats_t *amr_app_stats(void);

/* cinematica (expuesta para pruebas) */
void amr_mecanum_inverse(float vx, float vy, float wz, float w_out[4]);

#endif
