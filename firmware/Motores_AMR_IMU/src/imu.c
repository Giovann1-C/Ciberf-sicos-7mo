/* IMU MPU-6500 por I2C. Registros y valores probados el 2026-11-24. */
#include "imu.h"

#include "amr_hal.h"        /* hal_millis */
#include "hal_i2c_s32k3.h"

/* Registros */
#define REG_SMPLRT_DIV     0x19u
#define REG_CONFIG         0x1Au
#define REG_GYRO_CONFIG    0x1Bu
#define REG_ACCEL_CONFIG   0x1Cu
#define REG_ACCEL_CONFIG2  0x1Du   /* solo MPU-6500: filtro del acelerometro */
#define REG_ACCEL_XOUT_H   0x3Bu   /* 14 bytes: acel X,Y,Z, temperatura, giro X,Y,Z (big-endian) */
#define REG_PWR_MGMT_1     0x6Bu
#define REG_WHO_AM_I       0x75u

/* Valores */
#define VAL_RESET          0x80u   /* PWR_MGMT_1: reinicio */
#define VAL_WAKE_PLL_X     0x01u   /* PWR_MGMT_1: despierto, reloj del giro X */
#define VAL_SMPLRT_DIV     9u      /* 1 kHz / (1 + 9) = 100 Hz */
#define VAL_DLPF           3u      /* filtro del giroscopio 41 Hz */
#define VAL_GYRO_250       0x00u   /* +-250 grados/s */
#define VAL_ACCEL_2G       0x00u   /* +-2 g */
#define VAL_A_DLPF         3u      /* filtro del acelerometro 44.8 Hz */

static void wait_ms(uint32_t ms)
{
    const uint32_t t0 = hal_millis();
    while ((uint32_t)(hal_millis() - t0) < ms) {
    }
}

static int16_t be16(const uint8_t *p)
{
    return (int16_t)(((uint16_t)p[0] << 8) | p[1]);
}

bool imu_init(uint8_t *who)
{
    uint8_t v = 0u;
    bool ok;

    ok = hal_i2c_write_reg(IMU_ADDR, REG_PWR_MGMT_1, VAL_RESET);
    wait_ms(100u);
    ok = hal_i2c_write_reg(IMU_ADDR, REG_PWR_MGMT_1, VAL_WAKE_PLL_X) && ok;
    wait_ms(10u);
    ok = hal_i2c_write_reg(IMU_ADDR, REG_SMPLRT_DIV, VAL_SMPLRT_DIV) && ok;
    ok = hal_i2c_write_reg(IMU_ADDR, REG_CONFIG, VAL_DLPF) && ok;
    ok = hal_i2c_write_reg(IMU_ADDR, REG_GYRO_CONFIG, VAL_GYRO_250) && ok;
    ok = hal_i2c_write_reg(IMU_ADDR, REG_ACCEL_CONFIG, VAL_ACCEL_2G) && ok;
    ok = hal_i2c_write_reg(IMU_ADDR, REG_ACCEL_CONFIG2, VAL_A_DLPF) && ok;

    if (!hal_i2c_read_regs(IMU_ADDR, REG_WHO_AM_I, &v, 1u)) {
        v = 0u;
    }
    if (who != 0) {
        *who = v;
    }
    return ok && v == IMU_WHO_AM_I_MPU6500;
}

bool imu_read(imu_raw_t *r)
{
    uint8_t d[14];
    uint32_t k;

    if (!hal_i2c_read_regs(IMU_ADDR, REG_ACCEL_XOUT_H, d, 14u)) {
        return false;
    }
    for (k = 0u; k < 3u; k++) {
        r->acc[k] = be16(&d[2u * k]);
        r->gyro[k] = be16(&d[8u + 2u * k]);
    }
    r->temp = be16(&d[6]);
    return true;
}

float imu_temp_c(int16_t raw)
{
    return (float)raw / 333.87f + 21.0f;
}

void imu_cal_reset(imu_cal_t *c)
{
    c->sum[0] = 0;
    c->sum[1] = 0;
    c->sum[2] = 0;
    c->n = 0u;
}

void imu_cal_add(imu_cal_t *c, const imu_raw_t *r)
{
    uint32_t k;

    for (k = 0u; k < 3u; k++) {
        c->sum[k] += r->gyro[k];
    }
    c->n++;
}

bool imu_cal_done(const imu_cal_t *c)
{
    return c->n >= IMU_CAL_SAMPLES;
}

void imu_cal_result(const imu_cal_t *c, float bias[3])
{
    uint32_t k;

    for (k = 0u; k < 3u; k++) {
        bias[k] = (c->n > 0u) ? (float)c->sum[k] / (float)c->n : 0.0f;
    }
}
