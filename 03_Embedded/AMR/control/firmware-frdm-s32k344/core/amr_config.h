/* Parametros del firmware del AMR (independientes de la placa).
 * Los valores marcados PROVISIONAL se ajustan con el robot armado.
 * Deben coincidir con amr_bringup/config/amr.yaml de la NUC. */
#ifndef AMR_CONFIG_H
#define AMR_CONFIG_H

/* ---- Modo del firmware ----
 * 0 = BRING-UP: consola de texto por el USB de la placa (115200). Los motores solo se mueven
 *     con comandos explicitos, con tope de duty y parada automatica. Para la primera conexion.
 * 1 = MARCHA: protocolo binario con la NUC, watchdog y control de las 4 ruedas. */
#define AMR_MODE_BRINGUP       0
#define AMR_MODE_RUN           1
#ifndef AMR_FIRMWARE_MODE
#define AMR_FIRMWARE_MODE      AMR_MODE_BRINGUP
#endif

/* ---- Baud del enlace con la NUC en modo MARCHA ----
 * VERIFICADO 2026-11-12 en la placa: a 115200 el enlace con la NUC funciona (STATE limpio, CMD aceptado).
 * El intento de subir el baud por codigo (AMR_NUC_BAUD distinto de 0) NO tuvo efecto: la LPUART siguio a
 * 115200 (a 500000 llegaba basura). Por eso el valor por defecto es 0 y el yaml de la NUC dice 115200.
 * La consola (bring-up) usa lo que diga Config Tools (115200). En marcha el puente de la NUC habla a
 * AMR_NUC_BAUD (amr_bringup/config/amr.yaml, parametro "baud"; DEBEN ser iguales): la HAL de la placa
 * reprograma la LPUART al arrancar, sin tocar Config Tools (deduce el reloj de la LPUART del baud/SBR/OSR
 * que dejo Config Tools).
 * 500000 y no 921600: con el reloj de la LPUART de este proyecto (~42.67 MHz) 921600 solo se logra con
 * 3.6 % de error (se pierden tramas); 500000 queda a +1.6 %. Si el USB de la placa no aguanta 500000, usa
 * 0 (no reprogramar: queda 115200 de Config Tools) y pon baud: 115200 en el yaml.
 * Si cambias el valor, la HAL solo lo acepta con error <= 2 %; si no, deja 115200 (g_nuc_baud = 0). */
#ifndef AMR_NUC_BAUD
#define AMR_NUC_BAUD           0u
#endif

/* ---- Seguridad del bring-up ---- */
#define AMR_BRINGUP_MAX_DUTY   4000      /* tope de |duty| en la consola (32767 = 100 %): ~12 % */
#define AMR_BRINGUP_TIMEOUT_MS 1500u     /* "duty" se apaga solo si no lo renuevas */
#define AMR_BRINGUP_MAX_RUN_MS 8000u     /* ninguna prueba dura mas que esto */

/* ---- Tiempos ---- */
#define AMR_CTRL_PERIOD_MS     10u    /* lazo PID de ruedas: 100 Hz                  */
#define AMR_STATE_PERIOD_MS    20u    /* trama STATE hacia la NUC: 50 Hz              */
#define AMR_BATT_PERIOD_MS     1000u  /* lectura de bateria del RoboClaw              */
#define AMR_WATCHDOG_MS        250u   /* sin CMD valido por este tiempo -> frenar      */

/* ---- Geometria (PROVISIONAL: igual que el URDF de la NUC) ---- */
#define AMR_WHEEL_RADIUS_M     0.0747f
#define AMR_LX_M               0.25f  /* semi-distancia entre ejes */
#define AMR_LY_M               0.28f  /* semi-via                  */

/* ---- Encoders y limites (PROVISIONAL: depende del motorreductor) ---- */
#define AMR_TICKS_PER_REV      4096.0f   /* cuentas del encoder por vuelta de RUEDA   */
#define AMR_MAX_WHEEL_RADS     20.0f     /* velocidad maxima de rueda [rad/s]          */
#define AMR_MAX_WHEEL_ACC      40.0f     /* rampa de referencia [rad/s^2]              */
#define AMR_SPEED_LPF_ALPHA    0.35f     /* filtro de la velocidad medida (0..1)       */

/* ---- PI por rueda: salida en duty RoboClaw (-32767..32767) ----
 * u = KFF*ref + KP*error + integral(KI*error).
 * Identificado en banco el 2026-11-06 (RoboClaw 0x80, M1 y M2 sin rueda, 24.4 V):
 *   K = 4.30e-4 rad/s por duty, zona muerta 300, tau 11 ms, retardo 29 ms; IMC con lambda 0.15 s.
 *   pid a 0.8 rad/s: t90 70 ms, sobrepaso ~30 %, regimen 0.800 +-0.05. Datos en datos/2026-11-06-banco-un-roboclaw/.
 * OJO: las unidades dependen de AMR_TICKS_PER_REV (aun provisional). Si cambia, re-identificar
 * (o escalar KFF, KP y KI por 4096/nuevo). Con carga (ruedas y robot) re-identificar tambien. */
#define AMR_PID_KFF            2327.0f
#define AMR_PID_KP             175.0f
#define AMR_PID_KI             15500.0f
#define AMR_PID_DEADBAND       300.0f    /* duty para vencer la friccion estatica; se mide con "step" */
#define AMR_DUTY_MAX           32767.0f
#define AMR_PID_INTEG_MAX      1500.0f   /* tope de la parte integral [duty] */
#define AMR_PID_STALL_S        0.25f     /* quieta con ref != 0 este tiempo: se libera la integral */

/* ---- RoboClaw (Packet Serial) ----
 * Rueda i -> (unidad, motor). Orden de ruedas: FL, FR, RL, RR.
 * Dos RoboClaw 2x45A: unidad 0 = delantera (0x80), unidad 1 = trasera (0x81). */
#define AMR_RC_UNITS           2u
#define AMR_RC_ADDR_0          0x80u
#define AMR_RC_ADDR_1          0x81u
/* Unidades conectadas (bit 0 = unidad 0x80, bit 1 = unidad 0x81). Las ruedas de una unidad
 * desactivada se ignoran: no se leen ni se mandan, y no cuentan como falla.
 * Banco con un solo RoboClaw: 0x1u. Robot completo: 0x3u. */
#ifndef AMR_RC_ACTIVE_MASK               /* el simulador y las pruebas lo pasan como -D */
#define AMR_RC_ACTIVE_MASK     0x3u
#endif
#define AMR_RC_TIMEOUT_MS      5u
#define AMR_RC_MAX_FAILS       10u       /* ciclos seguidos con falla antes de FAULT/STOP (~100 ms) */
/* Reintentos inmediatos de una transaccion fallida por ciclo de control (ruido de los motores).
 * Es un presupuesto por ciclo, no por transaccion: si un RoboClaw esta muerto no se alarga el ciclo
 * mas de ~2 timeouts. 2026-11-16: con motores en el chasis se midio 4-16 % de transacciones con error. */
#define AMR_RC_RETRIES_PER_CYCLE 2u

/* {unidad, motor(1|2), signo_motor, signo_encoder} por rueda. Ajustar con el robot en el aire.
 * 2026-11-16: con los motores en el chasis las cuatro giraban hacia atras con referencia positiva
 * (visto por Rodrigo; los encoders traseros contaban negativo girando hacia adelante a mano).
 * Se invirtieron motor y encoder de las cuatro juntos, para que el PI siga midiendo bien. */
#define AMR_WHEEL_MAP { \
    {0u, 1u, -1, -1},   /* FL */ \
    {0u, 2u, +1, +1},   /* FR */ \
    {1u, 2u, -1, -1},   /* RL (2026-11-16: recableado a M2/EN2 del 0x81) */ \
    {1u, 1u, +1, +1}    /* RR (2026-11-16: recableado a M1/EN1 del 0x81) */ \
}

/* ---- IMU MPU-6050 (GY-521) por I2C (2026-11-21) ----
 * 1 = el firmware lee la IMU y manda la trama 0x12 a la NUC. 0 = sin IMU (no hace falta LPI2C en Config Tools).
 * Si la IMU no esta conectada, el firmware reintenta 1 vez por segundo y todo lo demas funciona igual.
 * El MPU-6050 no tiene fusion ni magnetometro: el firmware calcula roll/pitch con un filtro complementario y el
 * yaw integrando el giro (deriva lenta; sirve para velocidad angular y rumbo relativo, no para norte). */
#ifndef AMR_IMU_ENABLED
#define AMR_IMU_ENABLED        1
#endif
#define AMR_IMU_ADDR           0x68u     /* 0x68 con AD0 a GND (o al aire); 0x69 con AD0 a 3V3 */
#define AMR_IMU_PERIOD_MS      20u       /* 50 Hz */
#define AMR_IMU_BIAS_SAMPLES   100u      /* ~2 s con el robot QUIETO al arrancar para medir el sesgo del giro */
#define AMR_IMU_CF_ALPHA       0.98f     /* peso del giro en el filtro complementario (tau ~ 1 s) */
#define AMR_IMU_GZ_DEADBAND_DPS 0.3f     /* por debajo de esto el yaw no se integra */
#define AMR_IMU_YAW_SIGN       (1.0f)    /* -1.0f si al girar antihorario el yaw baja (sensor montado al reves) */

/* ---- Enlace con la NUC ---- */
#define AMR_NUC_RX_BUF         256u

/* ---- CAN (puerta para el brazo) ---- */
#define AMR_CAN_TX_QUEUE       16u

#endif
