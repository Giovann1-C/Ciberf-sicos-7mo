/* HAL para PC Linux: corre el MISMO firmware del nucleo contra la NUC sin la tarjeta.
 *  - Enlace NUC: un pseudo-terminal enlazado a una ruta (por defecto /tmp/amr_mcu).
 *  - RoboClaw: emulador del protocolo Packet Serial (cmd 16/17/21/24/34) con 4 motores de
 *    primer orden, zona muerta, ruido de cuantizacion y encoders.
 *  - CAN: eco. Cada trama que manda la NUC vuelve con id+1 (simula la respuesta del brazo).
 *  - Paro: activo si existe el archivo /tmp/amr_estop.
 * Los parametros del motor simulado se pueden cambiar con variables de entorno
 * (SIM_K, SIM_TAU, SIM_DEADBAND) para probar la identificacion y la sintonia. */
#define _GNU_SOURCE
#include "amr_hal.h"

#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#include "amr_config.h"
#include "roboclaw.h"

static int g_master = -1, g_slave = -1;
static const char *g_link = "/tmp/amr_mcu";

/* ---- motores simulados: [unidad][motor-1] ---- */
static float SIM_K = 22.0f / 32767.0f;   /* rad/s por unidad de duty */
static float SIM_TAU = 0.12f;            /* constante de tiempo [s] */
static float SIM_DEADBAND = 0.0f;        /* duty por debajo del cual el motor no gira */
typedef struct { float w, pos_ticks; int16_t duty; } sim_motor_t;
static sim_motor_t g_m[AMR_RC_UNITS][2];
static double g_t_sim = -1.0;

/* ---- cola de respuestas del RoboClaw simulado ---- */
static uint8_t g_rx[128];
static uint32_t g_rx_n, g_rx_i;

/* ---- CAN eco ---- */
#define CANQ 32
static amr_can_frame_t g_canq[CANQ];
static int g_can_h, g_can_t;

static double now_s(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

void hal_posix_set_link(const char *path) { g_link = path; }

void hal_init(void)
{
    const char *e;
    if ((e = getenv("SIM_K")) != NULL) { SIM_K = (float)atof(e); }
    if ((e = getenv("SIM_TAU")) != NULL) { SIM_TAU = (float)atof(e); }
    if ((e = getenv("SIM_DEADBAND")) != NULL) { SIM_DEADBAND = (float)atof(e); }
    g_master = posix_openpt(O_RDWR | O_NOCTTY);
    if (g_master < 0 || grantpt(g_master) || unlockpt(g_master)) { perror("pty"); exit(1); }
    const char *name = ptsname(g_master);
    g_slave = open(name, O_RDWR | O_NOCTTY);        /* mantenerlo abierto evita EIO sin cliente */
    struct termios t;
    tcgetattr(g_slave, &t);
    cfmakeraw(&t);
    tcsetattr(g_slave, TCSANOW, &t);
    fcntl(g_master, F_SETFL, O_NONBLOCK);
    unlink(g_link);
    if (symlink(name, g_link)) { perror("symlink"); exit(1); }
    fprintf(stderr, "[fw-sim] puerto %s -> %s  (K=%.3e rad/s/duty, tau=%.3f s, zona muerta=%.0f)\n",
            g_link, name, (double)SIM_K, (double)SIM_TAU, (double)SIM_DEADBAND);
    g_t_sim = now_s();
}

void hal_posix_cleanup(void) { unlink(g_link); }

uint32_t hal_millis(void) { return (uint32_t)(now_s() * 1000.0); }

uint32_t hal_nuc_read(uint8_t *buf, uint32_t max)
{
    const ssize_t n = read(g_master, buf, max);
    return n > 0 ? (uint32_t)n : 0u;
}

void hal_nuc_write(const uint8_t *buf, uint32_t len)
{
    while (len) {
        const ssize_t n = write(g_master, buf, len);
        if (n <= 0) { return; }        /* sin cliente: se descarta, como un UART sin cable */
        buf += n; len -= (uint32_t)n;
    }
}

static void sim_advance(void)
{
    const double t = now_s();
    const float dt = (float)(t - g_t_sim);
    g_t_sim = t;
    if (dt <= 0.0f) { return; }
    /* solucion exacta de un sistema de primer orden con duty constante en [t, t+dt]: vale igual
     * para 10 ms que para varios segundos de inactividad (la rueda se frena sola) */
    const float e = expf(-dt / SIM_TAU);
    for (int u = 0; u < (int)AMR_RC_UNITS; u++) {
        for (int k = 0; k < 2; k++) {
            sim_motor_t *m = &g_m[u][k];
            float eff = 0.0f;                        /* duty efectivo: se descuenta la zona muerta */
            const float d = (float)m->duty;
            if (d > SIM_DEADBAND) { eff = d - SIM_DEADBAND; }
            else if (d < -SIM_DEADBAND) { eff = d + SIM_DEADBAND; }
            const float w_ss = eff * SIM_K;
            const float w0 = m->w;
            m->w = w_ss + (w0 - w_ss) * e;
            const float theta = w_ss * dt + (w0 - w_ss) * SIM_TAU * (1.0f - e);   /* integral de w */
            m->pos_ticks += theta / 6.28318530718f * AMR_TICKS_PER_REV;
        }
    }
}

static int unit_of_addr(uint8_t addr)
{
    if (addr == AMR_RC_ADDR_0) { return 0; }
    if (addr == AMR_RC_ADDR_1 && AMR_RC_UNITS > 1) { return 1; }
    return -1;
}

static void push(const uint8_t *b, uint32_t n)
{
    for (uint32_t i = 0; i < n && g_rx_n < sizeof(g_rx); i++) { g_rx[g_rx_n++] = b[i]; }
}

static void push_with_crc(const uint8_t *tx, uint32_t txn, const uint8_t *data, uint32_t datan)
{
    uint8_t all[80];
    memcpy(all, tx, txn);
    memcpy(all + txn, data, datan);
    const uint16_t c = rc_crc16(all, txn + datan);
    push(data, datan);
    const uint8_t crc[2] = { (uint8_t)(c >> 8), (uint8_t)c };
    push(crc, 2);
}

void hal_rc_send(uint8_t unit, const uint8_t *tx, uint32_t tx_len)
{
    (void)unit;
    sim_advance();
    g_rx_n = g_rx_i = 0;                             /* descarta lo pendiente */
    if (tx_len < 2) { return; }
    const int u = unit_of_addr(tx[0]);
    if (u < 0) { return; }                           /* direccion sin RoboClaw: no contesta */
    switch (tx[1]) {
    case 16: case 17: {                              /* leer encoder */
        const int32_t c = (int32_t)lrintf(g_m[u][tx[1] - 16].pos_ticks);
        const uint8_t d[5] = { (uint8_t)((uint32_t)c >> 24), (uint8_t)((uint32_t)c >> 16),
                               (uint8_t)((uint32_t)c >> 8), (uint8_t)c, 0 };
        push_with_crc(tx, 2, d, 5);
        break;
    }
    case 21: {                                       /* version */
        const char *v = "RoboClaw ST 2x45A v4.4.2 (sim)\n";
        uint8_t d[48];
        uint32_t n = (uint32_t)strlen(v);
        memcpy(d, v, n);
        d[n++] = 0;
        push_with_crc(tx, 2, d, n);
        break;
    }
    case 24: {                                       /* bateria: 24.6 V */
        const uint8_t d[2] = { 0, 246 };
        push_with_crc(tx, 2, d, 2);
        break;
    }
    case 34: {                                       /* duty M1 y M2 */
        if (tx_len != 8) { return; }
        if (rc_crc16(tx, 6) != (uint16_t)((tx[6] << 8) | tx[7])) { return; }   /* CRC malo: calla */
        g_m[u][0].duty = (int16_t)((tx[2] << 8) | tx[3]);
        g_m[u][1].duty = (int16_t)((tx[4] << 8) | tx[5]);
        const uint8_t ack = 0xFF;
        push(&ack, 1);
        break;
    }
    default:
        break;
    }
}

uint32_t hal_rc_recv(uint8_t unit, uint8_t *byte, uint32_t timeout_ms)
{
    (void)unit; (void)timeout_ms;
    if (g_rx_i >= g_rx_n) { return 0; }
    *byte = g_rx[g_rx_i++];
    return 1;
}

bool hal_can_send(const amr_can_frame_t *f)
{
    fprintf(stderr, "[fw-sim] CAN TX id=0x%X%s dlc=%u data=", f->id, f->ext ? " (ext)" : "", f->dlc);
    for (int i = 0; i < f->dlc; i++) { fprintf(stderr, "%02X", f->data[i]); }
    fprintf(stderr, "\n");
    const int next = (g_can_h + 1) % CANQ;
    if (next != g_can_t) {                          /* eco: el "brazo" responde con id+1 */
        g_canq[g_can_h] = *f;
        g_canq[g_can_h].id = f->id + 1u;
        g_can_h = next;
    }
    return true;
}

bool hal_can_poll(amr_can_frame_t *f)
{
    if (g_can_t == g_can_h) { return false; }
    *f = g_canq[g_can_t];
    g_can_t = (g_can_t + 1) % CANQ;
    return true;
}

/* El simulador no trae IMU: el driver la ve "ausente" y reintenta cada segundo. */
bool hal_i2c_write(uint8_t addr7, const uint8_t *tx, uint32_t n) { (void)addr7; (void)tx; (void)n; return false; }
bool hal_i2c_read_reg(uint8_t addr7, uint8_t reg, uint8_t *rx, uint32_t n)
{
    (void)addr7; (void)reg; (void)rx; (void)n; return false;
}

bool hal_estop_active(void) { return access("/tmp/amr_estop", F_OK) == 0; }

void hal_led(uint8_t idx, bool on) { (void)idx; (void)on; }
