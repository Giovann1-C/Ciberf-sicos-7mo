/* IMU del robot: modulo vendido como MPU-6050, chip real MPU-6500 (WHO_AM_I = 0x70), por I2C (hal_i2c_s32k3).
 * Configuracion probada el 2026-11-24 (C:\S32Workspace\_respaldos\prueba_imu_main_2026-11-24.c):
 *   acelerometro +-2 g, filtro 44.8 Hz; giroscopio +-250 grados/s, filtro 41 Hz; muestreo de la IMU 100 Hz.
 * Ejes (comprobados a mano): X e Y segun las flechas del modulo, Z hacia arriba por el lado del chip;
 * giro positivo en sentido antihorario (regla de la mano derecha, igual que ROS).
 *
 * Desfase (bias) del giroscopio: se acumulan IMU_CAL_SAMPLES lecturas con la IMU quieta y se promedian.
 * Medido: gx -0.10, gy +0.71, gz -1.02 grados/s; tras restarlo, deriva del giro de ~0.23 grados/min. */
#ifndef IMU_H
#define IMU_H

#include <stdbool.h>
#include <stdint.h>

#define IMU_ADDR                0x68u    /* AD0 sin conectar */
#define IMU_WHO_AM_I_MPU6500    0x70u
#define IMU_ACC_LSB_PER_G       16384.0f /* +-2 g */
#define IMU_GYRO_LSB_PER_DPS    131.0f   /* +-250 grados/s */
#define IMU_CAL_SAMPLES         500u     /* desfase al arrancar: 500 lecturas a 100 Hz = 5 s */

typedef struct {
    int16_t acc[3];     /* cuentas: X, Y, Z */
    int16_t temp;       /* cuentas */
    int16_t gyro[3];    /* cuentas: X, Y, Z */
} imu_raw_t;

/* Reinicia y configura la IMU. Bloquea ~110 ms (esperas que pide el chip tras el reinicio).
 * who recibe el WHO_AM_I leido (0 si no contesta). true si todo se escribio y es un MPU-6500. */
bool imu_init(uint8_t *who);

/* Lee aceleracion, temperatura y giro (14 bytes, ~0.45 ms). false si la IMU no contesto. */
bool imu_read(imu_raw_t *r);

/* Temperatura del MPU-6500: cuentas / 333.87 + 21 grados C. */
float imu_temp_c(int16_t raw);

/* ---- medicion del desfase del giroscopio ---- */
typedef struct {
    int32_t  sum[3];
    uint32_t n;
} imu_cal_t;

void imu_cal_reset(imu_cal_t *c);
void imu_cal_add(imu_cal_t *c, const imu_raw_t *r);    /* sumar una lectura (IMU quieta) */
bool imu_cal_done(const imu_cal_t *c);                 /* ya hay IMU_CAL_SAMPLES lecturas */
void imu_cal_result(const imu_cal_t *c, float bias[3]);/* promedio, en cuentas */

#endif
