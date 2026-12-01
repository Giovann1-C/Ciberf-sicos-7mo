/* Pruebas del nucleo en PC: gcc -I../core test_core.c ../core/amr_proto.c ../core/roboclaw.c ... */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "amr_app.h"
#include "amr_config.h"
#include "amr_proto.h"
#include "imu.h"
#include "roboclaw.h"
#include "wheels.h"

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FALLA %s:%d  %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static void test_crc(void)
{
    const uint8_t s[] = "123456789";
    CHECK(amr_crc16(s, 9) == 0x29B1);          /* CRC-16/CCITT-FALSE, igual que en Python */
    CHECK(rc_crc16(s, 9) == 0x31C3);           /* CRC-16/XMODEM (inicio 0), el del RoboClaw */
}

static uint32_t mk_cmd(uint16_t seq, float vx, float vy, float wz, uint8_t *out)
{
    uint8_t p[14];
    p[0] = (uint8_t)seq; p[1] = (uint8_t)(seq >> 8);
    memcpy(&p[2], &vx, 4); memcpy(&p[6], &vy, 4); memcpy(&p[10], &wz, 4);
    return amr_encode(AMR_T_CMD, p, 14, out);
}

static void test_parser(void)
{
    amr_parser_t p;
    amr_parser_init(&p);
    uint8_t f[32];
    const uint32_t n = mk_cmd(7, 0.3f, -0.2f, 0.5f, f);
    CHECK(n == 20);
    /* basura antes y trama partida */
    const uint8_t junk[] = { 0x00, 0xAA, 0x13, 0x55 };
    uint8_t type; const uint8_t *pl; uint8_t plen; int got = 0;
    for (unsigned i = 0; i < sizeof(junk); i++) { got += amr_parser_byte(&p, junk[i], &type, &pl, &plen); }
    for (unsigned i = 0; i < n; i++) { got += amr_parser_byte(&p, f[i], &type, &pl, &plen); }
    CHECK(got == 1);
    amr_cmd_t c;
    CHECK(type == AMR_T_CMD && amr_decode_cmd(pl, plen, &c));
    CHECK(c.seq == 7 && fabsf(c.vx - 0.3f) < 1e-6f && fabsf(c.vy + 0.2f) < 1e-6f);
    /* CRC malo se descarta y la siguiente se lee */
    f[6] ^= 0xFF;
    got = 0;
    for (unsigned i = 0; i < n; i++) { got += amr_parser_byte(&p, f[i], &type, &pl, &plen); }
    CHECK(got == 0 && p.crc_errors == 1);
    const uint32_t n2 = mk_cmd(8, 0, 0, 0, f);
    for (unsigned i = 0; i < n2; i++) { got += amr_parser_byte(&p, f[i], &type, &pl, &plen); }
    CHECK(got == 1);
}

static void test_nan_rechazado(void)
{
    uint8_t f[32];
    const uint32_t n = mk_cmd(1, NAN, 0, 0, f);
    amr_parser_t p; amr_parser_init(&p);
    uint8_t type; const uint8_t *pl; uint8_t plen; amr_cmd_t c; int ok = 0;
    for (unsigned i = 0; i < n; i++) {
        if (amr_parser_byte(&p, f[i], &type, &pl, &plen)) { ok = amr_decode_cmd(pl, plen, &c); }
    }
    CHECK(ok == 0);
}

static void test_state_y_can(void)
{
    amr_state_t s = { 123456u, { 1, -2, 3, 4 }, { 10, -20, 30, 40 }, AMR_FLAG_WATCHDOG, 24100 };
    uint8_t f[64];
    CHECK(amr_encode_state(&s, f) == 46);
    CHECK(f[2] == 41 && f[3] == AMR_T_STATE);
    const uint8_t d[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
    CHECK(amr_encode_can(AMR_T_CAN_RX, 0x123u | AMR_CAN_EXT_BIT, 8, d, f) == 19);
    uint32_t id; uint8_t dlc; uint8_t out[8];
    CHECK(amr_decode_can(&f[4], 13, &id, &dlc, out));
    CHECK(id == (0x123u | AMR_CAN_EXT_BIT) && dlc == 8 && out[7] == 8);
}

static void test_cinematica(void)
{
    float w[4];
    amr_mecanum_inverse(0.4f, 0, 0, w);
    CHECK(fabsf(w[0] - w[3]) < 1e-6f && w[0] > 0);
    amr_mecanum_inverse(0, 0.2f, 0, w);
    CHECK(w[0] < 0 && w[1] > 0 && w[2] > 0 && w[3] < 0);
    CHECK(fabsf(w[1] - 0.2f / AMR_WHEEL_RADIUS_M) < 1e-4f);
    amr_mecanum_inverse(10.0f, 0, 0, w);       /* satura: escala sin cambiar direccion */
    CHECK(fabsf(w[0] - AMR_MAX_WHEEL_RADS) < 1e-4f);
}

/* El HAL real no se enlaza aqui: un RoboClaw falso en memoria para probar roboclaw.c y wheels.c */
#include "amr_hal.h"
static uint8_t g_q[64]; static uint32_t g_qn, g_qi;
static int16_t g_d[2][2]; static int g_sends;
static void q_push_crc(const uint8_t *tx, uint32_t txn, const uint8_t *d, uint32_t dn)
{
    uint8_t all[64]; memcpy(all, tx, txn); memcpy(all + txn, d, dn);
    const uint16_t c = rc_crc16(all, txn + dn);
    memcpy(&g_q[g_qn], d, dn); g_qn += dn; g_q[g_qn++] = (uint8_t)(c >> 8); g_q[g_qn++] = (uint8_t)c;
}
uint32_t hal_millis(void) { return 0; }
uint32_t hal_nuc_read(uint8_t *b, uint32_t m) { (void)b; (void)m; return 0; }
void hal_nuc_write(const uint8_t *b, uint32_t l) { (void)b; (void)l; }
void hal_rc_send(uint8_t u, const uint8_t *tx, uint32_t n)
{
    g_qn = g_qi = 0; g_sends++;
    if (n < 2) { return; }
    if (tx[1] == 16 || tx[1] == 17) { const uint8_t d[5] = { 0, 0, 1, 0, 0 }; q_push_crc(tx, 2, d, 5); }   /* 256 */
    else if (tx[1] == 24) { const uint8_t d[2] = { 0, 246 }; q_push_crc(tx, 2, d, 2); }
    else if (tx[1] == 21) { const uint8_t d[4] = { 'R', 'C', 10, 0 }; q_push_crc(tx, 2, d, 4); }
    else if (tx[1] == 34 && u < 2) { g_d[u][0] = (int16_t)((tx[2] << 8) | tx[3]); g_d[u][1] = (int16_t)((tx[4] << 8) | tx[5]); g_q[g_qn++] = 0xFF; }
}
uint32_t hal_rc_recv(uint8_t u, uint8_t *b, uint32_t t) { (void)u; (void)t; if (g_qi >= g_qn) { return 0; } *b = g_q[g_qi++]; return 1; }
bool hal_can_send(const amr_can_frame_t *f) { (void)f; return true; }
bool hal_can_poll(amr_can_frame_t *f) { (void)f; return false; }
bool hal_estop_active(void) { return false; }
void hal_led(uint8_t i, bool on) { (void)i; (void)on; }
void hal_init(void) {}

/* BNO055 simulado: 128 registros; write guarda, read_reg devuelve. Se puede "desconectar" con g_imu_present. */
static uint8_t g_bno[128];
static bool g_imu_present = true;
bool hal_i2c_write(uint8_t a, const uint8_t *tx, uint32_t n)
{
    if (!g_imu_present || a != AMR_IMU_ADDR || n < 2u) { return false; }
    for (uint32_t i = 1; i < n; i++) { g_bno[(tx[0] + i - 1u) & 127u] = tx[i]; }
    return true;
}
bool hal_i2c_read_reg(uint8_t a, uint8_t reg, uint8_t *rx, uint32_t n)
{
    if (!g_imu_present || a != AMR_IMU_ADDR) { return false; }
    for (uint32_t i = 0; i < n; i++) { rx[i] = g_bno[(reg + i) & 127u]; }
    return true;
}
/* MPU-6050 simulado: ACCEL 0x3B, TEMP 0x41, GYRO 0x43, todo big-endian */
static void mpu_set(int16_t ax, int16_t ay, int16_t az, int16_t temp, int16_t gx, int16_t gy, int16_t gz)
{
    const int16_t v[7] = { ax, ay, az, temp, gx, gy, gz };
    for (int i = 0; i < 7; i++) { g_bno[0x3B + 2 * i] = (uint8_t)((uint16_t)v[i] >> 8); g_bno[0x3B + 2 * i + 1] = (uint8_t)v[i]; }
}

static void test_imu(void)
{
    memset(g_bno, 0, sizeof(g_bno));
    g_bno[0x75] = 0x68;                                        /* WHO_AM_I */
    mpu_set(0, 0, 16384, (int16_t)((27.0f - 36.53f) * 340.0f), 20, -10, 30);   /* plano, 1 g, 27 C, sesgo del giro */
    g_imu_present = true;
    imu_init(0);
    uint32_t t = 0;
    for (; t < 4000u; t++) { (void)imu_step(t); }              /* arranque + 100 muestras de sesgo (~2 s) */
    const amr_imu_t *m = imu_get();
    CHECK(m->state == AMR_IMU_ST_OK && m->calib == 0xFF);
    CHECK(g_bno[0x6B] == 0x01 && g_bno[0x1B] == 0x08 && g_bno[0x1C] == 0x00);
    CHECK(fabsf(imu_yaw_rad()) < 1e-3f && fabsf(imu_gyro_z_rads()) < 1e-3f);   /* quieto: el sesgo se resto */
    CHECK(m->acc[2] == 980 && m->temp_c == 27);                /* 1 g = 9.80 m/s^2 */

    /* gira a 10 dps (655 LSB + sesgo) durante 1 s -> yaw ~ +10 grados, sin deriva por el sesgo */
    mpu_set(0, 0, 16384, 0, 20, -10, (int16_t)(30 + 655));
    uint32_t t1 = t + 1000u;
    for (; t < t1; t++) { (void)imu_step(t); }
    CHECK(fabsf(imu_yaw_rad() - 10.0f * 0.0174532925f) < 0.01f);
    CHECK(fabsf(imu_gyro_z_rads() - 10.0f * 0.0174532925f) < 0.005f);
    mpu_set(0, 0, 16384, 0, 20, -10, 30);
    for (uint32_t t2 = t + 200u; t < t2; t++) { (void)imu_step(t); }

    /* inclinado 30 grados en pitch (ax = -sin30 g): el filtro converge a ~30 grados en ~5 s */
    mpu_set(-8192, 0, 14189, 0, 20, -10, 30);
    for (uint32_t t2 = t + 5000u; t < t2; t++) { (void)imu_step(t); }
    const float q0 = (float)m->quat[0] / 16384.0f, q2 = (float)m->quat[2] / 16384.0f;
    CHECK(fabsf(2.0f * atan2f(q2, q0) - 30.0f * 0.0174532925f) < 0.03f);   /* yaw ~0, asi que el angulo del cuaternion = pitch */
    CHECK(m->lia[0] < 60 && m->lia[0] > -60 && m->lia[2] < 60 && m->lia[2] > -60);   /* sin gravedad: ~0 */

    uint8_t f[6 + AMR_IMU_SIZE];
    CHECK(amr_encode_imu(m, f) == 6 + AMR_IMU_SIZE);
    CHECK(f[2] == AMR_IMU_SIZE + 1 && f[3] == AMR_T_IMU && f[4 + 31] == AMR_IMU_ST_OK);
    amr_parser_t p; amr_parser_init(&p);
    uint8_t type = 0, plen = 0; const uint8_t *pl = NULL; int ok = 0;
    for (uint32_t i = 0; i < 6 + AMR_IMU_SIZE; i++) { ok = amr_parser_byte(&p, f[i], &type, &pl, &plen); }
    CHECK(ok && type == AMR_T_IMU && plen == AMR_IMU_SIZE);

    /* se desconecta: pasa a ausente sin colgarse; al volver se reconfigura sola */
    g_imu_present = false;
    for (uint32_t t2 = t + 2000u; t < t2; t++) { (void)imu_step(t); }
    CHECK(imu_get()->state == AMR_IMU_ST_ABSENT && !imu_get()->valid);
    g_imu_present = true;
    for (uint32_t t2 = t + 5000u; t < t2; t++) { (void)imu_step(t); }
    CHECK(imu_get()->state == AMR_IMU_ST_OK);
}

static void test_roboclaw_y_ruedas(void)
{
    int32_t c = 0;
    CHECK(rc_read_encoder(0, AMR_RC_ADDR_0, 1, &c) && c == 256);
    uint16_t dv = 0;
    CHECK(rc_read_main_battery(0, AMR_RC_ADDR_0, &dv) && dv == 246);
    char ver[49];
    CHECK(rc_read_version(0, AMR_RC_ADDR_0, ver) && ver[0] == 'R');
    CHECK(rc_duty_m1m2(0, AMR_RC_ADDR_0, 1000, -2000) && g_d[0][0] == 1000 && g_d[0][1] == -2000);

    wheels_init();
    wheels_set_signs(1, -1, -1);                      /* FR invertida a mano (el mapa de fabrica la trae +) */
    int32_t t[4];
    CHECK(wheels_read_ticks(t) && t[0] == -256 && t[1] == -256);   /* FL con signo -1 en el mapa */
    const int16_t d[4] = { 100, 200, 300, 400 };
    CHECK(wheels_write_duty(d));
    CHECK(g_d[0][0] == -100 && g_d[0][1] == -200);    /* FL signo -1, FR invertida a mano: unidad 0 */
    CHECK(g_d[1][1] == -300 && g_d[1][0] == 400);     /* unidad 1: RL en M2 (+), RR en M1 (signo -1), recableado 2026-11-16 */
    CHECK(wheels_stop() && g_d[0][0] == 0 && g_d[0][1] == 0 && g_d[1][0] == 0 && g_d[1][1] == 0);

    /* velocidad: 256 ticks en 0.1 s = 1/16 vuelta -> 3.93 rad/s crudos; el filtro la acerca */
    float w[4];
    int32_t t0[4] = { 0, 0, 0, 0 }, t1[4] = { 256, 256, 256, 256 };
    wheels_speed_reset();
    wheels_speed_update(t0, 0.1f, w);
    for (int i = 0; i < 40; i++) { wheels_speed_update(t1, 0.1f, w); t1[0] += 256; t1[1] += 256; t1[2] += 256; t1[3] += 256; }
    CHECK(fabsf(w[0] - 256.0f / AMR_TICKS_PER_REV * 6.28318530718f / 0.1f) < 0.01f);
}

static void test_pi(void)
{
    wheels_init();
    wheel_gains_t g = { 1000.0f, 2000.0f, 1500.0f, 300.0f };
    wheels_set_gains(g);
    /* ref positiva sin error: feedforward + zona muerta */
    CHECK(wheels_pi(0, 2.0f, 2.0f, 0.01f) == (int16_t)(1500.0f * 2.0f + 300.0f));
    /* ref negativa: la zona muerta cambia de signo */
    wheels_pi_reset(0);
    CHECK(wheels_pi(0, -2.0f, -2.0f, 0.01f) == (int16_t)(-1500.0f * 2.0f - 300.0f));
    /* saturacion con anti-windup: el integrador no crece sin limite */
    wheels_pi_reset(0);
    int16_t u = 0;
    for (int i = 0; i < 1000; i++) { u = wheels_pi(0, 50.0f, 0.0f, 0.01f); }
    CHECK(u == (int16_t)AMR_DUTY_MAX);
    for (int i = 0; i < 5; i++) { u = wheels_pi(0, 0.0f, 0.0f, 0.01f); }
    CHECK(u < 100);                                   /* sale de la saturacion enseguida */
}

int main(void)
{
    test_crc();
    test_parser();
    test_nan_rechazado();
    test_state_y_can();
    test_cinematica();
    test_roboclaw_y_ruedas();
    test_pi();
    test_imu();
    printf(fails ? "%d FALLAS\n" : "todas las pruebas pasan\n", fails);
    return fails ? 1 : 0;
}
