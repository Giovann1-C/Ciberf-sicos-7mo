/* IMU MPU-6050 (GY-521) por I2C. Independiente de la placa: solo usa hal_i2c_*.
 *
 * El MPU-6050 solo da aceleracion y giro crudos. Aqui se calcula: sesgo del giro (promedio de ~2 s al arrancar,
 * robot quieto), roll/pitch con filtro complementario y yaw integrando el giro z (relativo al arranque, deriva).
 *
 * Unidades (iguales a las de la trama 0x12 hacia la NUC, que convierte en ROS):
 *   quat  1/16384 (w,x,y,z)   gyro 1/16 dps   acc y lia 1/100 m/s^2  (acc incluye gravedad, lia no)
 *   calib: 0 = midiendo el sesgo del giro (no te muevas), 0xFF = listo
 * Marco: x adelante, y izquierda, z arriba, con el GY-521 plano y sus ejes alineados con el robot
 * (si no, AMR_IMU_YAW_SIGN o girar la placa). */
#ifndef AMR_IMU_H
#define AMR_IMU_H

#include <stdbool.h>
#include <stdint.h>

#define AMR_IMU_ST_ABSENT   0u   /* no contesta (cable, direccion, alimentacion) */
#define AMR_IMU_ST_STARTING 1u   /* configurando */
#define AMR_IMU_ST_OK       2u   /* entregando datos */

typedef struct {
    bool     valid;          /* dato fresco (< 100 ms) */
    uint8_t  state;          /* AMR_IMU_ST_* */
    uint32_t t_ms;           /* instante de la ultima lectura buena */
    int16_t  quat[4];        /* w x y z */
    int16_t  gyro[3];        /* x y z */
    int16_t  acc[3];         /* con gravedad */
    int16_t  lia[3];         /* aceleracion lineal (sin gravedad) */
    uint8_t  calib;          /* sys<<6 | gyr<<4 | acc<<2 | mag, cada uno 0..3 */
    int8_t   temp_c;
    uint32_t ok_count, err_count;
} amr_imu_t;

void imu_init(uint32_t now);
/* Llamar seguido. Devuelve true cuando acaba de llegar una muestra nueva. Bloquea ~1.5 ms al leer. */
bool imu_step(uint32_t now);
const amr_imu_t *imu_get(void);

/* Conveniencias en unidades SI, para lazos de control dentro del firmware */
float imu_yaw_rad(void);         /* -pi..pi, positivo antihorario (convencion ROS) */
float imu_gyro_z_rads(void);     /* rad/s, positivo antihorario */

#endif
