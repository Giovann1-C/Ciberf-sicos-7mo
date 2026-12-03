#include "wheels.h"

#include <string.h>

#include "amr_config.h"
#include "roboclaw.h"

#define TWO_PI 6.28318530718f

typedef struct { uint8_t unit, motor; int8_t sign_motor, sign_enc; } wheel_map_t;
static wheel_map_t g_map[WHEEL_COUNT] = AMR_WHEEL_MAP;
static const uint8_t RC_ADDR[AMR_RC_UNITS] = { AMR_RC_ADDR_0, AMR_RC_ADDR_1 };

static wheel_gains_t g_gains = { AMR_PID_KP, AMR_PID_KI, AMR_PID_KFF, AMR_PID_DEADBAND };
static float g_integ[WHEEL_COUNT];
static float g_still[WHEEL_COUNT];     /* tiempo con la rueda quieta y referencia != 0 [s] */
static float clampf(float v, float lo, float hi);
static int32_t g_ticks_prev[WHEEL_COUNT], g_ticks_last[WHEEL_COUNT];
static float g_w[WHEEL_COUNT];
static bool g_have_prev;
static uint32_t g_retry_left;          /* reintentos que quedan en este ciclo */
static uint32_t g_recovered;           /* transacciones salvadas por un reintento */

static bool may_retry(void)
{
    if (g_retry_left == 0u) { return false; }
    g_retry_left--;
    return true;
}

uint32_t wheels_recovered(void) { return g_recovered; }
void wheels_recovered_reset(void) { g_recovered = 0u; }

void wheels_init(void)
{
    memset(g_integ, 0, sizeof(g_integ));
    memset(g_w, 0, sizeof(g_w));
    g_have_prev = false;
}

void wheels_set_signs(uint8_t w, int8_t sign_motor, int8_t sign_enc)
{
    if (w >= WHEEL_COUNT) { return; }
    g_map[w].sign_motor = (int8_t)(sign_motor < 0 ? -1 : 1);
    g_map[w].sign_enc = (int8_t)(sign_enc < 0 ? -1 : 1);
}

void wheels_get_signs(uint8_t w, int8_t *sign_motor, int8_t *sign_enc)
{
    if (w >= WHEEL_COUNT) { return; }
    *sign_motor = g_map[w].sign_motor;
    *sign_enc = g_map[w].sign_enc;
}

bool wheels_unit_active(uint8_t unit) { return unit < AMR_RC_UNITS && ((AMR_RC_ACTIVE_MASK >> unit) & 1u); }
bool wheels_wheel_active(uint8_t w) { return w < WHEEL_COUNT && wheels_unit_active(g_map[w].unit); }

bool wheels_read_ticks(int32_t ticks[WHEEL_COUNT])
{
    bool ok = true;
    g_retry_left = AMR_RC_RETRIES_PER_CYCLE;     /* inicio de un ciclo de control */
    for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
        int32_t c;
        const wheel_map_t *m = &g_map[i];
        if (!wheels_unit_active(m->unit)) {
            g_ticks_last[i] = 0;
            ticks[i] = 0;
            continue;
        }
        bool got = rc_read_encoder(m->unit, RC_ADDR[m->unit], m->motor, &c);
        if (!got && may_retry()) {
            got = rc_read_encoder(m->unit, RC_ADDR[m->unit], m->motor, &c);
            if (got) { g_recovered++; }
        }
        if (got) {
            g_ticks_last[i] = c * m->sign_enc;
        } else {
            ok = false;
        }
        ticks[i] = g_ticks_last[i];
    }
    return ok;
}

void wheels_speed_reset(void)
{
    g_have_prev = false;
    memset(g_w, 0, sizeof(g_w));
}

void wheels_speed_update(const int32_t ticks[WHEEL_COUNT], float dt, float w[WHEEL_COUNT])
{
    if (g_have_prev && dt > 0.0f) {
        for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
            const float raw = (float)(ticks[i] - g_ticks_prev[i]) / AMR_TICKS_PER_REV * TWO_PI / dt;
            g_w[i] += AMR_SPEED_LPF_ALPHA * (raw - g_w[i]);
        }
    }
    memcpy(g_ticks_prev, ticks, sizeof(g_ticks_prev));
    g_have_prev = true;
    memcpy(w, g_w, sizeof(g_w));
}

bool wheels_write_duty(const int16_t duty[WHEEL_COUNT])
{
    bool ok = true;
    for (uint8_t u = 0; u < AMR_RC_UNITS; u++) {
        if (!wheels_unit_active(u)) { continue; }
        int16_t d[2] = { 0, 0 };
        for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
            if (g_map[i].unit == u) {
                d[g_map[i].motor - 1u] = (int16_t)(duty[i] * g_map[i].sign_motor);
            }
        }
        bool sent = rc_duty_m1m2(u, RC_ADDR[u], d[0], d[1]);
        if (!sent && may_retry()) {                 /* el duty es idempotente: repetirlo no hace dano */
            sent = rc_duty_m1m2(u, RC_ADDR[u], d[0], d[1]);
            if (sent) { g_recovered++; }
        }
        if (!sent) { ok = false; }
    }
    return ok;
}

bool wheels_stop(void)
{
    const int16_t z[WHEEL_COUNT] = { 0, 0, 0, 0 };
    for (uint8_t i = 0; i < WHEEL_COUNT; i++) { g_integ[i] = 0.0f; }
    g_retry_left = AMR_RC_RETRIES_PER_CYCLE;     /* el paro siempre tiene sus reintentos */
    return wheels_write_duty(z);
}

wheel_gains_t wheels_get_gains(void) { return g_gains; }
void wheels_set_gains(wheel_gains_t g) { g_gains = g; }
void wheels_pi_reset(uint8_t w) { if (w < WHEEL_COUNT) { g_integ[w] = 0.0f; g_still[w] = 0.0f; } }

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

int16_t wheels_pi(uint8_t w, float ref, float meas, float dt)
{
    if (w >= WHEEL_COUNT) { return 0; }
    const float e = ref - meas;
    /* zona muerta: sumar el duty minimo que vence la friccion en el sentido de la referencia */
    float db = 0.0f;
    if (ref > 0.05f) { db = g_gains.deadband; }
    else if (ref < -0.05f) { db = -g_gains.deadband; }
    const float u_no_i = g_gains.kff * ref + g_gains.kp * e + db;
    /* anti-windup por retardo: mientras la rueda no se mueve (retardo del RoboClaw/motor) la integral
     * no acumula; si sigue quieta mas de AMR_PID_STALL_S (friccion alta, carga) se libera para vencerla. */
    int integrate = 1;
    if (ref > 0.05f || ref < -0.05f) {
        if (meas < 0.05f && meas > -0.05f) {
            g_still[w] += dt;
            if (g_still[w] < AMR_PID_STALL_S) { integrate = 0; }
        } else { g_still[w] = 0.0f; }
    } else { g_still[w] = 0.0f; }
    float di = integrate ? g_gains.ki * e * dt : 0.0f;
    float integ = g_integ[w] + di;
    integ = clampf(integ, -AMR_PID_INTEG_MAX, AMR_PID_INTEG_MAX);
    float u = u_no_i + integ;
    /* anti-windup: solo acumula si no satura, o si el error ayuda a salir de la saturacion */
    if (u > AMR_DUTY_MAX) { u = AMR_DUTY_MAX; if (e < 0.0f) { g_integ[w] = integ; } }
    else if (u < -AMR_DUTY_MAX) { u = -AMR_DUTY_MAX; if (e > 0.0f) { g_integ[w] = integ; } }
    else { g_integ[w] = integ; }
    return (int16_t)clampf(u, -AMR_DUTY_MAX, AMR_DUTY_MAX);
}
