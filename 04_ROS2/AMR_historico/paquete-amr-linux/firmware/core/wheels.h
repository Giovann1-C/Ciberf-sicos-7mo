/* Las cuatro ruedas: mapa a RoboClaw, lectura de encoders, velocidad filtrada, salida de duty y PI.
 * Lo usan el modo de marcha (amr_app) y la consola de bring-up (bringup). */
#ifndef WHEELS_H
#define WHEELS_H

#include <stdbool.h>
#include <stdint.h>

#define WHEEL_COUNT 4

typedef struct {
    float kp, ki, kff;     /* u = kff*ref + kp*e + integral(ki*e) [duty]      */
    float deadband;        /* duty que se suma en el sentido de ref (friccion)  */
} wheel_gains_t;

void wheels_init(void);

/* signos (calibracion en el robot, sin recompilar) */
void wheels_set_signs(uint8_t w, int8_t sign_motor, int8_t sign_enc);
void wheels_get_signs(uint8_t w, int8_t *sign_motor, int8_t *sign_enc);

/* unidades/ruedas habilitadas en AMR_RC_ACTIVE_MASK (las demas se ignoran) */
bool wheels_unit_active(uint8_t unit);
bool wheels_wheel_active(uint8_t w);

/* lectura: devuelve false si algun RoboClaw ACTIVO no contesto (ticks conserva el ultimo valor valido) */
bool wheels_read_ticks(int32_t ticks[WHEEL_COUNT]);

/* velocidad [rad/s] filtrada a partir de los ticks; la primera llamada solo guarda la referencia */
void wheels_speed_update(const int32_t ticks[WHEEL_COUNT], float dt, float w[WHEEL_COUNT]);
void wheels_speed_reset(void);

/* salida a motores. Devuelve false si algun RoboClaw no confirmo. */
bool wheels_write_duty(const int16_t duty[WHEEL_COUNT]);
bool wheels_stop(void);

/* transacciones con el RoboClaw que fallaron y se salvaron con un reintento inmediato */
uint32_t wheels_recovered(void);
void wheels_recovered_reset(void);

/* PI */
wheel_gains_t wheels_get_gains(void);
void wheels_set_gains(wheel_gains_t g);
int16_t wheels_pi(uint8_t w, float ref, float meas, float dt);
void wheels_pi_reset(uint8_t w);

#endif
