#include "imu.h"

#include <math.h>
#include <string.h>

#include "amr_config.h"
#include "amr_hal.h"

/* MPU-6050: registros */
#define R_SMPLRT_DIV   0x19u
#define R_CONFIG       0x1Au
#define R_GYRO_CONFIG  0x1Bu
#define R_ACCEL_CONFIG 0x1Cu
#define R_ACCEL_XOUT   0x3Bu     /* ACCEL(6) TEMP(2) GYRO(6), big-endian */
#define R_PWR_MGMT_1   0x6Bu
#define R_WHO_AM_I     0x75u     /* 0x68 */
#define WHO_AM_I_VALUE 0x68u
#define BURST_LEN      14u

/* +-2 g: 16384 LSB/g.  +-500 dps: 65.5 LSB/dps */
#define ACC_LSB_G      16384.0f
#define GYR_LSB_DPS    65.5f
#define G_MS2          9.80665f
#define DEG2RAD        0.017453292f

#define STALE_MS       100u
#define MAX_FAILS      5u

enum { ST_PROBE, ST_RESET, ST_CONFIG, ST_BIAS, ST_RUN };

static struct {
    amr_imu_t d;
    uint8_t   st;
    uint32_t  t_next, t_ok, t_prev;
    uint8_t   fails;
    uint16_t  bias_n;
    float     bias_sum[3];       /* suma de gyro crudo (unidades de sensor) durante la calibracion */
    float     bias[3];           /* sesgo del giro [dps] */
    float     roll, pitch, yaw;  /* rad */
    float     gz_rads;
} I;

static bool wr(uint8_t reg, uint8_t v)
{
    const uint8_t t[2] = { reg, v };
    return hal_i2c_write(AMR_IMU_ADDR, t, 2u);
}

static int16_t be16(const uint8_t *p) { return (int16_t)(((uint16_t)p[0] << 8) | p[1]); }

static void to_probe(uint32_t now, uint32_t wait_ms)
{
    I.st = ST_PROBE;
    I.t_next = now + wait_ms;
    I.d.state = AMR_IMU_ST_ABSENT;
    I.d.valid = false;
    I.d.calib = 0u;
}

void imu_init(uint32_t now)
{
    memset(&I, 0, sizeof(I));
    I.st = ST_PROBE;
    I.t_next = now + 100u;                 /* el MPU-6050 arranca en < 100 ms */
    I.d.state = AMR_IMU_ST_STARTING;
}

/* cuaternion (w,x,y,z) desde roll, pitch, yaw, en 1/16384 */
static void set_quat(void)
{
    const float cr = cosf(I.roll * 0.5f),  sr = sinf(I.roll * 0.5f);
    const float cp = cosf(I.pitch * 0.5f), sp = sinf(I.pitch * 0.5f);
    const float cy = cosf(I.yaw * 0.5f),   sy = sinf(I.yaw * 0.5f);
    const float q[4] = { cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
                         cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy };
    for (int i = 0; i < 4; i++) { I.d.quat[i] = (int16_t)(q[i] * 16384.0f); }
}

bool imu_step(uint32_t now)
{
    I.d.valid = I.st == ST_RUN && (uint32_t)(now - I.t_ok) <= STALE_MS;
    if ((int32_t)(now - I.t_next) < 0) { return false; }

    switch (I.st) {
    case ST_PROBE: {
        uint8_t id = 0;
        if (hal_i2c_read_reg(AMR_IMU_ADDR, R_WHO_AM_I, &id, 1u) && id == WHO_AM_I_VALUE && wr(R_PWR_MGMT_1, 0x80u)) {
            I.st = ST_RESET;                       /* reset de software */
            I.t_next = now + 100u;
            I.d.state = AMR_IMU_ST_STARTING;
        } else {
            I.d.err_count++;
            to_probe(now, 1000u);                  /* sin sensor: reintenta cada 1 s */
        }
        return false;
    }
    case ST_RESET:
    case ST_CONFIG: {
        bool ok = wr(R_PWR_MGMT_1, 0x01u);         /* sale de sleep, reloj = PLL del giro X */
        ok = ok && wr(R_SMPLRT_DIV, 0x09u);        /* 1 kHz / 10 = 100 Hz internos */
        ok = ok && wr(R_CONFIG, 0x03u);            /* filtro pasa-bajas 44 Hz (quita vibracion de motores) */
        ok = ok && wr(R_GYRO_CONFIG, 0x08u);       /* +-500 dps */
        ok = ok && wr(R_ACCEL_CONFIG, 0x00u);      /* +-2 g */
        if (ok) {
            I.st = ST_BIAS;
            I.t_next = now + 100u;                 /* deja estabilizar el PLL y el filtro */
            I.bias_n = 0u;
            I.bias_sum[0] = I.bias_sum[1] = I.bias_sum[2] = 0.0f;
            I.t_prev = now;
        } else {
            I.d.err_count++;
            to_probe(now, 1000u);
        }
        return false;
    }
    default:
        break;
    }

    /* ST_BIAS y ST_RUN: lectura en rafaga de aceleracion, temperatura y giro */
    uint8_t b[BURST_LEN];
    I.t_next = now + AMR_IMU_PERIOD_MS;
    if (!hal_i2c_read_reg(AMR_IMU_ADDR, R_ACCEL_XOUT, b, BURST_LEN)) {
        I.d.err_count++;
        if (++I.fails >= MAX_FAILS) { to_probe(now, 200u); }
        return false;
    }
    I.fails = 0;
    const float ax = (float)be16(&b[0]) / ACC_LSB_G, ay = (float)be16(&b[2]) / ACC_LSB_G, az = (float)be16(&b[4]) / ACC_LSB_G;
    const float graw[3] = { (float)be16(&b[8]), (float)be16(&b[10]), (float)be16(&b[12]) };
    I.d.temp_c = (int8_t)((float)be16(&b[6]) / 340.0f + 36.53f);

    if (I.st == ST_BIAS) {                         /* robot QUIETO: promedia el giro para quitarle el sesgo */
        for (int i = 0; i < 3; i++) { I.bias_sum[i] += graw[i]; }
        I.roll = atan2f(ay, az);
        I.pitch = atan2f(-ax, sqrtf(ay * ay + az * az));
        if (++I.bias_n >= AMR_IMU_BIAS_SAMPLES) {
            for (int i = 0; i < 3; i++) { I.bias[i] = I.bias_sum[i] / (float)I.bias_n / GYR_LSB_DPS; }
            I.yaw = 0.0f;
            I.t_prev = now;
            I.t_ok = now;
            I.st = ST_RUN;
            I.d.calib = 0xFFu;                     /* sesgo listo */
        }
        return false;
    }

    float dt = (float)(now - I.t_prev) * 0.001f;
    I.t_prev = now;
    if (dt <= 0.0f || dt > 0.2f) { dt = (float)AMR_IMU_PERIOD_MS * 0.001f; }

    /* dps sin sesgo; marco ROS: x adelante, y izquierda, z arriba (sensor plano, ejes del GY-521 alineados) */
    const float gx = graw[0] / GYR_LSB_DPS - I.bias[0];
    const float gy = graw[1] / GYR_LSB_DPS - I.bias[1];
    const float gz = (graw[2] / GYR_LSB_DPS - I.bias[2]) * AMR_IMU_YAW_SIGN;

    /* filtro complementario para roll y pitch: giro a corto plazo, gravedad a largo plazo */
    const float a = AMR_IMU_CF_ALPHA;
    const float roll_acc = atan2f(ay, az);
    const float pitch_acc = atan2f(-ax, sqrtf(ay * ay + az * az));
    I.roll  = a * (I.roll  + gx * DEG2RAD * dt) + (1.0f - a) * roll_acc;
    I.pitch = a * (I.pitch + gy * DEG2RAD * dt) + (1.0f - a) * pitch_acc;
    /* yaw: solo se integra el giro (sin magnetometro). Zona muerta para que el ruido no lo mueva quieto. */
    const float gzd = fabsf(gz) < AMR_IMU_GZ_DEADBAND_DPS ? 0.0f : gz;
    I.yaw += gzd * DEG2RAD * dt;
    if (I.yaw > 3.14159265f) { I.yaw -= 6.2831853f; }
    if (I.yaw < -3.14159265f) { I.yaw += 6.2831853f; }
    I.gz_rads = gzd * DEG2RAD;
    set_quat();

    /* trama: giro en 1/16 dps, acel en 1/100 m/s^2 con gravedad; lia = acel - gravedad en el marco del cuerpo */
    I.d.gyro[0] = (int16_t)(gx * 16.0f);
    I.d.gyro[1] = (int16_t)(gy * 16.0f);
    I.d.gyro[2] = (int16_t)(gz * 16.0f);
    const float gb[3] = { -sinf(I.pitch), sinf(I.roll) * cosf(I.pitch), cosf(I.roll) * cosf(I.pitch) };
    const float acc[3] = { ax, ay, az };
    for (int i = 0; i < 3; i++) {
        I.d.acc[i] = (int16_t)(acc[i] * G_MS2 * 100.0f);
        I.d.lia[i] = (int16_t)((acc[i] - gb[i]) * G_MS2 * 100.0f);
    }
    I.d.t_ms = now;
    I.t_ok = now;
    I.d.state = AMR_IMU_ST_OK;
    I.d.valid = true;
    I.d.ok_count++;
    return true;
}

const amr_imu_t *imu_get(void) { return &I.d; }
float imu_yaw_rad(void) { return I.yaw; }
float imu_gyro_z_rads(void) { return I.gz_rads; }
