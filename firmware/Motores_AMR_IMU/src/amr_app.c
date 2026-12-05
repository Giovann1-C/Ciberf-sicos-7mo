#include "amr_app.h"

#include <string.h>

#include "amr_config.h"
#include "amr_hal.h"
#include "amr_proto.h"
#include "hal_i2c_s32k3.h"
#include "imu.h"
#include "roboclaw.h"
#include "wheels.h"

#define G_TO_MS2      9.80665f
#define DEG_TO_RAD    0.017453293f

static struct {
    amr_parser_t parser;
    amr_cmd_t    cmd;
    uint32_t     last_cmd_ms, last_ctrl_ms, last_state_ms, last_batt_ms;
    bool         have_cmd;
    float        w_target[4];   /* de la cinematica         */
    float        w_ref[4];      /* con rampa                */
    float        w_meas[4];
    int32_t      ticks[4];
    int16_t      duty[4];
    uint8_t      rc_fails;
    uint16_t     vbat_mv;
    uint16_t     flags;
    amr_can_frame_t can_q[AMR_CAN_TX_QUEUE];
    uint8_t      can_head, can_tail;
    amr_stats_t  st;
    /* IMU */
    uint32_t     last_imu_ms;
    uint32_t     imu_t_ms;        /* hal_millis de la ultima lectura buena */
    imu_raw_t    imu_raw;         /* ultima lectura buena                  */
    imu_cal_t    imu_cal;
    float        imu_bias[3];     /* desfase del giroscopio [cuentas]      */
    bool         imu_calibrating; /* midiendo el desfase: ruedas bloqueadas */
    bool         imu_have_bias;
    bool         imu_error;
    uint32_t     imu_fails;       /* lecturas fallidas seguidas            */
} S;

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

void amr_mecanum_inverse(float vx, float vy, float wz, float w[4])
{
    const float k = AMR_LX_M + AMR_LY_M;
    const float r = AMR_WHEEL_RADIUS_M;
    w[0] = (vx - vy - k * wz) / r;   /* FL */
    w[1] = (vx + vy + k * wz) / r;   /* FR */
    w[2] = (vx + vy - k * wz) / r;   /* RL */
    w[3] = (vx - vy + k * wz) / r;   /* RR */
    /* si una rueda satura, escala las cuatro igual para conservar la direccion */
    float m = 0.0f;
    for (int i = 0; i < 4; i++) { float a = w[i] < 0 ? -w[i] : w[i]; if (a > m) { m = a; } }
    if (m > AMR_MAX_WHEEL_RADS) {
        const float s = AMR_MAX_WHEEL_RADS / m;
        for (int i = 0; i < 4; i++) { w[i] *= s; }
    }
}

static void send_frame(const uint8_t *f, uint32_t n) { hal_nuc_write(f, n); }

static void on_frame(uint8_t type, const uint8_t *pl, uint8_t plen, uint32_t now)
{
    if (type == AMR_T_CMD) {
        amr_cmd_t c;
        if (amr_decode_cmd(pl, plen, &c)) {
            S.cmd = c;
            S.last_cmd_ms = now;
            S.have_cmd = true;
            S.st.cmd_count++;
        }
    } else if (type == AMR_T_CAN_TX) {
        uint32_t id; uint8_t dlc; uint8_t data[8];
        if (amr_decode_can(pl, plen, &id, &dlc, data)) {
            const uint8_t next = (uint8_t)((S.can_head + 1u) % AMR_CAN_TX_QUEUE);
            if (next == S.can_tail) { S.st.can_drop++; S.flags |= AMR_FLAG_CAN_ERR; return; }
            amr_can_frame_t *f = &S.can_q[S.can_head];
            f->ext = (id & AMR_CAN_EXT_BIT) != 0u;
            f->id = id & 0x1FFFFFFFu;
            f->dlc = dlc;
            memcpy(f->data, data, 8);
            S.can_head = next;
        }
    }
}

static void service_can(void)
{
    /* NUC -> bus */
    while (S.can_tail != S.can_head) {
        if (!hal_can_send(&S.can_q[S.can_tail])) { break; }  /* buzon ocupado: reintenta luego */
        S.can_tail = (uint8_t)((S.can_tail + 1u) % AMR_CAN_TX_QUEUE);
        S.st.can_tx++;
    }
    /* bus -> NUC */
    amr_can_frame_t f;
    uint8_t out[6 + AMR_CAN_SIZE];
    for (int i = 0; i < 8 && hal_can_poll(&f); i++) {
        const uint32_t id = f.id | (f.ext ? AMR_CAN_EXT_BIT : 0u);
        send_frame(out, amr_encode_can(AMR_T_CAN_RX, id, f.dlc, f.data, out));
        S.st.can_rx++;
    }
}

static void control(float dt)
{
    const uint32_t now = hal_millis();

    /* 1) referencia: watchdog y paro */
    const bool wd = !S.have_cmd || (uint32_t)(now - S.last_cmd_ms) > AMR_WATCHDOG_MS;
    const bool estop = hal_estop_active();
    if (wd) { S.flags |= AMR_FLAG_WATCHDOG; } else { S.flags &= (uint16_t)~AMR_FLAG_WATCHDOG; }
    if (estop) { S.flags |= AMR_FLAG_ESTOP; } else { S.flags &= (uint16_t)~AMR_FLAG_ESTOP; }
    /* mientras se mide el desfase de la IMU las ruedas quedan en cero, igual que con el watchdog */
    const bool imu_cal = S.imu_calibrating;
    if (wd || estop || imu_cal) {
        for (int i = 0; i < 4; i++) { S.w_target[i] = 0.0f; }
    } else {
        amr_mecanum_inverse(S.cmd.vx, S.cmd.vy, S.cmd.wz, S.w_target);
    }
    const float dmax = AMR_MAX_WHEEL_ACC * dt;
    for (int i = 0; i < 4; i++) {
        S.w_ref[i] += clampf(S.w_target[i] - S.w_ref[i], -dmax, dmax);
    }

    /* 2) medicion */
    bool ok = wheels_read_ticks(S.ticks);
    wheels_speed_update(S.ticks, dt, S.w_meas);

    /* 3) PI y salida */
    for (uint8_t i = 0; i < 4; i++) {
        if (wd || estop || imu_cal) {
            wheels_pi_reset(i);
            S.duty[i] = 0;
        } else {
            S.duty[i] = wheels_pi(i, S.w_ref[i], S.w_meas[i], dt);
        }
    }
    if (!wheels_write_duty(S.duty)) { ok = false; }

    if (ok) { S.rc_fails = 0; }
    else if (S.rc_fails < 255u) { S.rc_fails++; S.st.rc_errors++; }
    const bool fault = S.rc_fails >= AMR_RC_MAX_FAILS;
    if (fault) { S.flags |= AMR_FLAG_FAULT; } else { S.flags &= (uint16_t)~AMR_FLAG_FAULT; }
    hal_led(2, fault || estop);
}

/* Lectura de la IMU (cada AMR_IMU_PERIOD_MS). Mientras dura la medicion del desfase, suma las lecturas;
 * al juntar IMU_CAL_SAMPLES calcula el desfase y libera las ruedas. AMR_IMU_MAX_FAILS fallas seguidas
 * marcan error; si eso pasa durante la medicion, la medicion se cancela y las ruedas se liberan. */
static void imu_step(uint32_t now)
{
    imu_raw_t r;

    if (imu_read(&r)) {
        S.imu_raw = r;
        S.imu_t_ms = now;
        S.imu_fails = 0u;
        S.imu_error = false;
        if (S.imu_calibrating) {
            imu_cal_add(&S.imu_cal, &r);
            if (imu_cal_done(&S.imu_cal)) {
                imu_cal_result(&S.imu_cal, S.imu_bias);
                S.imu_have_bias = true;
                S.imu_calibrating = false;
            }
        }
        return;
    }

    if (S.imu_fails < AMR_IMU_MAX_FAILS) { S.imu_fails++; }
    if (S.imu_fails >= AMR_IMU_MAX_FAILS) {
        S.imu_error = true;
        S.imu_calibrating = false;
    }
}

static void send_imu(void)
{
    amr_imu_t m;
    m.t_ms = S.imu_t_ms;
    for (int k = 0; k < 3; k++) {
        m.acc[k] = (float)S.imu_raw.acc[k] / IMU_ACC_LSB_PER_G * G_TO_MS2;
        m.gyro[k] = ((float)S.imu_raw.gyro[k] - S.imu_bias[k]) / IMU_GYRO_LSB_PER_DPS * DEG_TO_RAD;
    }
    m.temp_c = imu_temp_c(S.imu_raw.temp);
    m.flags = 0u;
    if (S.imu_calibrating) { m.flags |= AMR_IMU_FLAG_CALIBRATING; }
    if (S.imu_error)       { m.flags |= AMR_IMU_FLAG_ERROR; }
    if (!S.imu_have_bias)  { m.flags |= AMR_IMU_FLAG_NO_BIAS; }
    uint8_t out[6 + AMR_IMU_SIZE];
    send_frame(out, amr_encode_imu(&m, out));
}

static void send_state(uint32_t now)
{
    amr_state_t s;
    s.t_ms = now;
    for (int i = 0; i < 4; i++) { s.w[i] = S.w_meas[i]; s.ticks[i] = S.ticks[i]; }
    s.flags = S.flags;
    s.vbat_mv = S.vbat_mv;
    uint8_t out[6 + AMR_STATE_SIZE];
    send_frame(out, amr_encode_state(&s, out));
}

void amr_app_init(void)
{
    memset(&S, 0, sizeof(S));
    amr_parser_init(&S.parser);
    wheels_init();
    const uint32_t now = hal_millis();
    S.last_ctrl_ms = S.last_state_ms = S.last_batt_ms = now;
    S.flags = AMR_FLAG_WATCHDOG;

    /* IMU: configurar (~110 ms) y empezar a medir el desfase con las ruedas bloqueadas.
     * Si no contesta o no es un MPU-6500, se marca error y las ruedas quedan libres. */
    hal_i2c_init();
    imu_cal_reset(&S.imu_cal);
    if (imu_init(0)) {
        S.imu_calibrating = true;
    } else {
        S.imu_error = true;
    }
    S.last_imu_ms = hal_millis();
}

void amr_app_step(uint32_t now)
{
    /* enlace NUC */
    uint8_t buf[64];
    uint32_t n;
    while ((n = hal_nuc_read(buf, sizeof(buf))) > 0u) {
        for (uint32_t i = 0; i < n; i++) {
            uint8_t type; const uint8_t *pl; uint8_t plen;
            if (amr_parser_byte(&S.parser, buf[i], &type, &pl, &plen)) { on_frame(type, pl, plen, now); }
        }
    }
    {   /* latido del LED verde cada 250 ms, independiente del resto de los periodos */
        static uint32_t hb_prev = 2u;
        const uint32_t hb = (now / 250u) & 1u;
        if (hb != hb_prev) { hb_prev = hb; hal_led(0, hb != 0u); }
    }
    hal_led(1, S.have_cmd && (uint32_t)(now - S.last_cmd_ms) <= AMR_WATCHDOG_MS);

    service_can();

    if ((uint32_t)(now - S.last_imu_ms) >= (S.imu_error ? AMR_IMU_RETRY_MS : AMR_IMU_PERIOD_MS)) {
        S.last_imu_ms = now;
        imu_step(now);
    }

    if ((uint32_t)(now - S.last_ctrl_ms) >= AMR_CTRL_PERIOD_MS) {
        const float dt = (float)(now - S.last_ctrl_ms) * 0.001f;
        S.last_ctrl_ms = now;
        control(dt);
    }
    if ((uint32_t)(now - S.last_state_ms) >= AMR_STATE_PERIOD_MS) {
        S.last_state_ms = now;
        send_state(now);
        send_imu();
    }
    if ((uint32_t)(now - S.last_batt_ms) >= AMR_BATT_PERIOD_MS) {
        S.last_batt_ms = now;
        uint16_t dv;
        if (rc_read_main_battery(0, AMR_RC_ADDR_0, &dv)) { S.vbat_mv = (uint16_t)(dv * 100u); }
    }
}

const amr_stats_t *amr_app_stats(void)
{
    S.st.frames_ok = S.parser.frames_ok;
    S.st.crc_errors = S.parser.crc_errors;
    S.st.flags = S.flags;
    memcpy(S.st.w_ref, S.w_ref, sizeof(S.w_ref));
    memcpy(S.st.w_meas, S.w_meas, sizeof(S.w_meas));
    memcpy(S.st.duty, S.duty, sizeof(S.duty));
    return &S.st;
}
