/*
 * Simulador en PC de Tlaloc V3.0: corre main.c + gripper.c reales con drivers simulados
 * (4 motores con atraso 0.1 s y tau 0.3 s, CAN, UART, boton de paro, servo y sensor) y un
 * guion que hace de puente (como el puente V5 de la NUC).
 */
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_rtd.h"

/* ======================= Tiempo ======================= */
static uint64_t t_us = 0;
static uint64_t t_fisica_us = 0;
static void escenario_tick(void);
static void fisica_paso(double dt);

static void avanzar(uint32_t us) {
    t_us += us;
    while (t_fisica_us + 1000 <= t_us) {
        t_fisica_us += 1000;
        fisica_paso(0.001);
        escenario_tick();
    }
}

static double ahora_s(void) {
    return (double)t_us / 1e6;
}

/* ======================= Motores ======================= */
typedef struct {
    double theta;              /* angulo fisico del motor (deg, marco del motor) */
    double rpm;                /* velocidad real */
    double cmd;                /* velocidad pedida ya aplicada (tras el atraso) */
    double colaT[256];
    double colaV[256];
    int colaN;
    int trabado;               /* no gira (simula atasco) */
    int muerto;                /* no contesta CAN */
} SimMotor;

static SimMotor mot[4];
static const double HOME[4] = { 0.0, -107.41, 152.47, -126.565 };
static const double SIGNO[4] = { -1.0, -1.0, 1.0, -1.0 };
static const double THETA0[4] = { 123.4, 10.0, 250.0, 359.5 };
#define MOTOR_TAU 0.30
#define MOTOR_ATRASO 0.10

static void motor_orden(int k, double rpm) {
    SimMotor *m = &mot[k];
    if (m->colaN < 256) {
        m->colaT[m->colaN] = ahora_s() + MOTOR_ATRASO;
        m->colaV[m->colaN] = rpm;
        m->colaN++;
    }
}

static void fisica_paso(double dt) {
    int k, i;
    for (k = 0; k < 4; k++) {
        SimMotor *m = &mot[k];
        while (m->colaN > 0 && m->colaT[0] <= ahora_s()) {
            m->cmd = m->colaV[0];
            for (i = 1; i < m->colaN; i++) {
                m->colaT[i - 1] = m->colaT[i];
                m->colaV[i - 1] = m->colaV[i];
            }
            m->colaN--;
        }
        m->rpm += (m->cmd - m->rpm) * dt / MOTOR_TAU;
        if (m->trabado) m->rpm = 0.0;
        m->theta += m->rpm * 6.0 * dt;
        /* Topes fisicos de GUARDADO (M2, M3, M4 descansan en ellos): no se pasan */
        if (k > 0) {
            double p = HOME[k] + SIGNO[k] * (m->theta - THETA0[k]);
            int pasado = (k == 2) ? (p > HOME[k]) : (p < HOME[k]);
            if (pasado) {
                m->theta = THETA0[k];
                m->rpm = 0.0;
            }
        }
    }
}

/* posicion articular (deg de motor del firmware) = home + signo * giro */
static double pos_motor(int k) {
    return HOME[k] + SIGNO[k] * (mot[k].theta - THETA0[k]);
}

/* ======================= CAN ======================= */
int FlexCAN_State0;
const int FlexCAN_Config0 = 0;
static uint32_t rx_filtro = 0;
static int rx_armado = 0;
static Flexcan_Ip_MsgBuffType *rx_buf = 0;
static int resp_lista = 0;
static uint32_t resp_id = 0;
static uint8_t resp_datos[8];
static uint8_t resp_largo = 0;
static uint64_t resp_t = 0;
static unsigned long can_tramas = 0;

Flexcan_Ip_StatusType FlexCAN_Ip_Init(uint8 i, int *st, const int *cfg) {
    (void)i; (void)st; (void)cfg;
    return FLEXCAN_STATUS_SUCCESS;
}
Flexcan_Ip_StatusType FlexCAN_Ip_SetStartMode(uint8 i) {
    (void)i;
    return FLEXCAN_STATUS_SUCCESS;
}
Flexcan_Ip_StatusType FlexCAN_Ip_SetRxIndividualMask(uint8 i, uint8 mb, uint32 mask) {
    (void)i; (void)mb; (void)mask;
    return FLEXCAN_STATUS_SUCCESS;
}
Flexcan_Ip_StatusType FlexCAN_Ip_ConfigRxMb(uint8 i, uint8 mb, const Flexcan_Ip_DataInfoType *info,
                                            uint32 id) {
    (void)i; (void)mb; (void)info;
    rx_filtro = id;
    return FLEXCAN_STATUS_SUCCESS;
}
Flexcan_Ip_StatusType FlexCAN_Ip_Receive(uint8 i, uint8 mb, Flexcan_Ip_MsgBuffType *buf,
                                         boolean polling) {
    (void)i; (void)mb; (void)polling;
    rx_buf = buf;
    rx_armado = 1;
    return FLEXCAN_STATUS_SUCCESS;
}
Flexcan_Ip_StatusType FlexCAN_Ip_AbortTransfer(uint8 i, uint8 mb) {
    (void)i;
    if (mb == 1U) rx_armado = 0;
    return FLEXCAN_STATUS_SUCCESS;
}
void FlexCAN_Ip_MainFunctionRead(uint8 i, uint8 mb) {
    (void)i; (void)mb;
}

Flexcan_Ip_StatusType FlexCAN_Ip_SendBlocking(uint8 i, uint8 mb, const Flexcan_Ip_DataInfoType *info,
                                              uint32 id, const uint8 *d, uint32 timeout) {
    int k;
    (void)i; (void)mb; (void)timeout;
    avanzar(250);
    can_tramas++;
    if (id == 0U) {                          /* broadcast */
        if (d[0] == 0xC1U) {
            int32_t v = (int32_t)((uint32_t)d[1] | ((uint32_t)d[2] << 8) |
                                  ((uint32_t)d[3] << 16) | ((uint32_t)d[4] << 24));
            for (k = 0; k < 4; k++) motor_orden(k, v / 100.0);
        }
        return FLEXCAN_STATUS_SUCCESS;
    }
    k = (int)id - 1;
    if (k < 0 || k > 3 || mot[k].muerto) return FLEXCAN_STATUS_SUCCESS;
    resp_id = id;
    resp_t = t_us + 300;
    resp_lista = 1;
    if (d[0] == 0xA4U && info->data_length == 1U) {
        double a = fmod(mot[k].theta, 360.0);
        int16_t vel = (int16_t)lround(mot[k].rpm * 100.0);
        int16_t iq = (int16_t)lround(mot[k].rpm * 50.0);
        uint16_t enc;
        if (a < 0) a += 360.0;
        enc = (uint16_t)((uint32_t)lround(a / 360.0 * 16384.0) % 16384U);
        resp_datos[0] = 0xA4U;
        resp_datos[1] = 30U;
        resp_datos[2] = (uint8_t)iq;
        resp_datos[3] = (uint8_t)((uint16_t)iq >> 8);
        resp_datos[4] = (uint8_t)vel;
        resp_datos[5] = (uint8_t)((uint16_t)vel >> 8);
        resp_datos[6] = (uint8_t)enc;
        resp_datos[7] = (uint8_t)(enc >> 8);
        resp_largo = 8U;
    } else if (d[0] == 0xC1U && info->data_length == 5U) {
        int32_t v = (int32_t)((uint32_t)d[1] | ((uint32_t)d[2] << 8) |
                              ((uint32_t)d[3] << 16) | ((uint32_t)d[4] << 24));
        motor_orden(k, v / 100.0);
        memcpy(resp_datos, d, 5);
        resp_largo = 5U;
    } else {
        resp_lista = 0;                      /* orden desconocida: el motor no contesta */
    }
    return FLEXCAN_STATUS_SUCCESS;
}

Flexcan_Ip_StatusType FlexCAN_Ip_GetTransferStatus(uint8 i, uint8 mb) {
    (void)i;
    if (mb != 1U || !rx_armado || !resp_lista || t_us < resp_t || resp_id != rx_filtro)
        return FLEXCAN_STATUS_BUSY;
    rx_buf->msgId = resp_id;
    rx_buf->dataLen = resp_largo;
    memcpy(rx_buf->data, resp_datos, resp_largo);
    resp_lista = 0;
    rx_armado = 0;
    return FLEXCAN_STATUS_SUCCESS;
}

/* ======================= OsIf / DWT ======================= */
uint32 OsIf_MicrosToTicks(uint32 us, uint32 type) {
    (void)type;
    return us;
}
uint32 OsIf_GetCounter(uint32 type) {
    (void)type;
    return (uint32)t_us;
}
uint32 OsIf_GetElapsed(uint32 *ref, uint32 type) {
    uint32 ahora, d;
    (void)type;
    avanzar(20);
    ahora = (uint32)t_us;
    d = ahora - *ref;
    *ref = ahora;
    return d;
}
static volatile uint32_t cyccnt_var;
volatile uint32_t sim_dwt_ctrl = 0, sim_demcr = 0, sim_lar = 0;
volatile uint32_t *sim_cyccnt(void) {
    avanzar(1);
    cyccnt_var = (uint32_t)(t_us * 160ULL);
    return &cyccnt_var;
}

/* ======================= Pines ======================= */
const int Clock_Ip_aClockConfig[1] = { 0 };
const int g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals[9] = { 0 };
SimSiul2 sim_siul2;
static int estop_presionado = 0;
void Clock_Ip_Init(const int *cfg) { (void)cfg; }
void Siul2_Port_Ip_Init(uint32 n, const int *cfg) { (void)n; (void)cfg; }
uint8 Siul2_Dio_Ip_ReadPin(uint32 port, uint32 pin) {
    if (port == PTA_H_HALF && pin == 1U) return estop_presionado ? 0U : 1U;
    return 1U;
}
void Siul2_Dio_Ip_WritePin(uint32 port, uint32 pin, uint8 v) { (void)port; (void)pin; (void)v; }
const int IntCtrlConfig_0 = 0;
void IntCtrl_Ip_Init(const int *cfg) { (void)cfg; }

/* ======================= UART ======================= */
const int Lpuart_Uart_Ip_xHwConfigPB_6 = 0;
static uint8 *uart_rx = 0;
#define LOG_MAX 20000
static char *log_lin[LOG_MAX];
static double log_t[LOG_MAX];
static int log_n = 0;
static char tx_parcial[512];
static int tx_n = 0;
static int verbose = 1;

void Lpuart_Uart_Ip_Init(uint8 i, const int *cfg) { (void)i; (void)cfg; }
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_AsyncReceive(uint8 i, uint8 *buf, uint32 n) {
    (void)i; (void)n;
    uart_rx = buf;
    return LPUART_UART_IP_STATUS_SUCCESS;
}
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_SetRxBuffer(uint8 i, uint8 *buf, uint32 n) {
    (void)i; (void)n;
    uart_rx = buf;
    return LPUART_UART_IP_STATUS_SUCCESS;
}
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_SyncSend(uint8 i, const uint8 *buf, uint32 n, uint32 t) {
    uint32 k;
    (void)i; (void)t;
    for (k = 0; k < n; k++) {
        char c = (char)buf[k];
        if (c == '\n') {
            tx_parcial[tx_n] = '\0';
            if (log_n < LOG_MAX) {
                log_lin[log_n] = strdup(tx_parcial);
                log_t[log_n] = ahora_s();
                log_n++;
            }
            if (verbose && strncmp(tx_parcial, "TRJ_PT_OK", 9) != 0 &&
                strncmp(tx_parcial, "TRJ_HB_OK", 9) != 0 && strncmp(tx_parcial, "TRJ_SIM ", 8) != 0)
                printf("%9.3f << %s\n", ahora_s(), tx_parcial);
            tx_n = 0;
        } else if (tx_n < 511) {
            tx_parcial[tx_n++] = c;
        }
    }
    avanzar(n * 87U);                        /* 115200 baud */
    return LPUART_UART_IP_STATUS_SUCCESS;
}

static void enviar_linea(const char *s) {
    if (verbose && strcmp(s, "TRJ_HB") != 0 && strncmp(s, "TRJ_PT=", 7) != 0)
        printf("%9.3f >> %s\n", ahora_s(), s);
    for (; *s; s++) {
        *uart_rx = (uint8)*s;
        UART6_RxCallback(6, LPUART_UART_IP_EVENT_RX_FULL, 0);
    }
    *uart_rx = (uint8)'\n';
    UART6_RxCallback(6, LPUART_UART_IP_EVENT_RX_FULL, 0);
}

/* ======================= Servo y sensor ======================= */
const int Emios_Mcl_Ip_Sa_0_Config = 0, Emios_Pwm_Ip_Sa_I0_Ch1 = 0, AdcHwUnit_0 = 0;
static double servo_us = 1500.0;
static int pieza = 0;                        /* 1: hay pieza entre los dedos */
#define PIEZA_CONTACTO_US 1000.0
static double contacto_us = PIEZA_CONTACTO_US;   /* sube si la pieza "se afloja" */
static int pico_lecturas = 0;                /* conversiones con ruido maximo pendientes */
#define TARA_ADC 300.0
Emios_Ip_CommonStatusType Emios_Mcl_Ip_Init(uint8 i, const int *cfg) {
    (void)i; (void)cfg;
    return EMIOS_IP_COMMON_STATUS_SUCCESS;
}
void Emios_Mcl_Ip_ConfigureGlobalTimebase(uint8 i, uint8 v) { (void)i; (void)v; }
void Emios_Pwm_Ip_InitChannel(uint8 i, const int *cfg) { (void)i; (void)cfg; servo_us = 1500.0; }
Emios_Pwm_Ip_StatusType Emios_Pwm_Ip_SetDutyCycle(uint8 i, uint8 ch, uint16 duty) {
    (void)i; (void)ch;
    servo_us = duty / 2.5;
    return 0;
}
Adc_Sar_Ip_StatusType Adc_Sar_Ip_Init(uint32 i, const int *cfg) { (void)i; (void)cfg; return 0; }
Adc_Sar_Ip_StatusType Adc_Sar_Ip_DoCalibration(uint32 i) { (void)i; return 0; }
void Adc_Sar_Ip_StartConversion(uint32 i, uint32 c) { (void)i; (void)c; }
uint32 Adc_Sar_Ip_GetStatusFlags(uint32 i) { (void)i; return 1U; }
void Adc_Sar_Ip_ClearStatusFlags(uint32 i, uint32 m) { (void)i; (void)m; }
uint16 Adc_Sar_Ip_GetConvData(uint32 i, uint32 ch) {
    double f = TARA_ADC;
    (void)i; (void)ch;
    if (pieza && servo_us > contacto_us) f += (servo_us - contacto_us) * 60.0;
    if (pico_lecturas > 0) {             /* ruido: una lectura (8 conversiones) al maximo */
        pico_lecturas--;
        f = 4095.0;
    }
    if (f > 4095.0) f = 4095.0;
    return (uint16)f;
}

/* ======================= Guion (hace de puente) ======================= */
typedef enum { P_ENVIAR, P_ESPERAR, P_NO_DEBE, P_PAUSA, P_HB, P_ESTOP, P_TRABAR, P_CAN_MUERTO,
               P_PIEZA, P_FUNC, P_TITULO, P_ABLANDAR, P_PICO } TipoPaso;
typedef int (*FuncPaso)(void);
typedef struct {
    TipoPaso tipo;
    char *txt;
    int n;                    /* timeout ms, motor, valor... */
    int v;
    FuncPaso f;
} Paso;

#define PASOS_MAX 4000
static Paso pasos[PASOS_MAX];
static int npasos = 0;
static int ip = 0;                /* paso actual */
static double paso_t0 = 0;
static int cursor = 0;            /* primera linea del log aun no revisada */
static int hb_on = 0;
static double hb_ult = 0;
static int fallas = 0;
static int pruebas_ok = 0;
static const char *titulo = "";

static void agregar(TipoPaso t, const char *txt, int n, int v, FuncPaso f) {
    Paso p = { t, txt ? strdup(txt) : 0, n, v, f };
    pasos[npasos++] = p;
}
#define ENVIAR(s) agregar(P_ENVIAR, s, 0, 0, 0)
#define ESPERAR(s, ms) agregar(P_ESPERAR, s, ms, 0, 0)
#define NO_DEBE(s, ms) agregar(P_NO_DEBE, s, ms, 0, 0)
#define PAUSA(ms) agregar(P_PAUSA, 0, ms, 0, 0)
#define HB(on) agregar(P_HB, 0, on, 0, 0)
#define ESTOP(on) agregar(P_ESTOP, 0, on, 0, 0)
#define TRABAR(m, on) agregar(P_TRABAR, 0, m, on, 0)
#define CAN_MUERTO(m, on) agregar(P_CAN_MUERTO, 0, m, on, 0)
#define PIEZA(on) agregar(P_PIEZA, 0, on, 0, 0)
#define ABLANDAR(us) agregar(P_ABLANDAR, 0, us, 0, 0)
#define PICO() agregar(P_PICO, 0, 0, 0, 0)
#define FUNC(fn) agregar(P_FUNC, 0, 0, 0, fn)
#define TITULO(s) agregar(P_TITULO, s, 0, 0, 0)

static void terminar(void) {
    int i;
    printf("\n================ RESULTADO ================\n");
    printf("pruebas OK: %d | fallas: %d | tiempo simulado: %.1f s | tramas CAN: %lu\n",
           pruebas_ok, fallas, ahora_s(), can_tramas);
    if (fallas) {
        printf("Ultimas lineas de la NXP:\n");
        for (i = log_n > 25 ? log_n - 25 : 0; i < log_n; i++)
            printf("  %9.3f %s\n", log_t[i], log_lin[i]);
    }
    printf(fallas ? "HAY FALLAS\n" : "TODO OK\n");
    exit(fallas ? 1 : 0);
}

static void fallo(const char *fmt, ...) {
    va_list ap;
    printf("\n*** FALLA en [%s] paso %d: ", titulo, ip);
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
    printf("\n");
    fallas++;
    terminar();
}

static int buscar(const char *prefijo, int desde) {
    int i;
    for (i = desde; i < log_n; i++)
        if (strncmp(log_lin[i], prefijo, strlen(prefijo)) == 0) return i;
    return -1;
}

static int en_escenario = 0;
static void escenario_tick(void) {
    if (en_escenario) return;
    en_escenario = 1;
    if (hb_on && ahora_s() - hb_ult >= 0.2) {
        hb_ult = ahora_s();
        enviar_linea("TRJ_HB");
    }
    while (ip < npasos) {
        Paso *p = &pasos[ip];
        double dt = ahora_s() - paso_t0;
        int k;
        switch (p->tipo) {
        case P_TITULO:
            titulo = p->txt;
            printf("\n---------- %s ----------\n", titulo);
            break;
        case P_ENVIAR:
            cursor = log_n;
            enviar_linea(p->txt);
            break;
        case P_ESPERAR:
            k = buscar(p->txt, cursor);
            if (k < 0) {
                if (dt * 1000.0 > p->n) fallo("no llego \"%s\" en %d ms", p->txt, p->n);
                en_escenario = 0;
                return;
            }
            cursor = k + 1;
            pruebas_ok++;
            break;
        case P_NO_DEBE:
            k = buscar(p->txt, cursor);
            if (k >= 0) fallo("aparecio \"%s\": %s", p->txt, log_lin[k]);
            if (dt * 1000.0 < p->n) {
                en_escenario = 0;
                return;
            }
            pruebas_ok++;
            break;
        case P_PAUSA:
            if (dt * 1000.0 < p->n) {
                en_escenario = 0;
                return;
            }
            break;
        case P_HB:
            hb_on = p->n;
            hb_ult = ahora_s();
            break;
        case P_ESTOP:
            estop_presionado = p->n;
            printf("%9.3f == boton de paro %s\n", ahora_s(), p->n ? "PRESIONADO" : "SUELTO");
            break;
        case P_TRABAR:
            mot[p->n].trabado = p->v;
            printf("%9.3f == M%d %s\n", ahora_s(), p->n + 1, p->v ? "TRABADO" : "libre");
            break;
        case P_CAN_MUERTO:
            mot[p->n].muerto = p->v;
            printf("%9.3f == M%d %s\n", ahora_s(), p->n + 1, p->v ? "SIN CAN" : "con CAN");
            break;
        case P_PIEZA:
            pieza = p->n;
            contacto_us = PIEZA_CONTACTO_US;
            printf("%9.3f == pieza %s\n", ahora_s(), p->n ? "PUESTA" : "QUITADA");
            break;
        case P_ABLANDAR:
            contacto_us += p->n;
            printf("%9.3f == la pieza se afloja %d us (contacto en %.0f us)\n", ahora_s(), p->n,
                   contacto_us);
            break;
        case P_PICO:
            pico_lecturas = 8;
            printf("%9.3f == ruido: una lectura del sensor al maximo\n", ahora_s());
            break;
        case P_FUNC:
            if (!p->f()) fallo("revision fallida");
            pruebas_ok++;
            break;
        }
        ip++;
        paso_t0 = ahora_s();
    }
    terminar();
}

/* ---------- trayectorias (como las arma el puente: puntos cada 200 ms) ---------- */
static const double INICIO[4] = { 0.0, -107.41, 152.10, -126.565 };   /* M3 recortado a 152.10 */
static const double DESTINO[4] = { 30.0, -77.41, 122.10, -96.565 };

static void agregar_trj(const double *a, const double *b, double dur_s, int real,
                        int esperar_fin) {
    char linea[128];
    int n = (int)(dur_s / 0.2 + 0.5) + 1, i, j;

    ENVIAR("TRJ_MODE=SIM");
    ESPERAR("TRJ_MODE_SIM_OK", 1000);
    snprintf(linea, sizeof linea, "TRJ_BEGIN=%d", n);
    ENVIAR(linea);
    ESPERAR("TRJ_BEGIN_OK", 1000);
    for (i = 0; i < n; i++) {
        double u = (double)i / (n - 1);
        double s = 0.5 - 0.5 * cos(3.14159265358979 * u);           /* perfil coseno: arranca y llega quieto */
        int len = snprintf(linea, sizeof linea, "TRJ_PT=%d,%d", i, (int)lround(u * dur_s * 1000));
        for (j = 0; j < 4; j++)
            len += snprintf(linea + len, sizeof linea - len, ",%.3f", a[j] + (b[j] - a[j]) * s);
        ENVIAR(linea);
        ESPERAR("TRJ_PT_OK", 1000);
    }
    ENVIAR("TRJ_ARM");
    ESPERAR("TRJ_ARM_OK", 1000);
    if (real) {
        ENVIAR("TRJ_MODE=REAL");
        ESPERAR("TRJ_MODE_REAL_BENCH_ARMED", 1000);
    }
    HB(1);
    ENVIAR("TRJ_START");
    ESPERAR(real ? "TRJ_STARTED_REAL_C1" : "TRJ_STARTED_SIM_NO_CAN", 1000);
    if (esperar_fin) {
        ESPERAR("TRJ_STATS", (int)(dur_s * 1000) + 4000);
        ESPERAR(real ? "TRJ_DONE_REAL" : "TRJ_DONE_SIM_NO_CAN", 500);
        HB(0);
    }
}

/* ---------- revisiones ---------- */
static double objetivo[4];
static int en_objetivo(void) {
    int k;
    for (k = 0; k < 4; k++) {
        double e = pos_motor(k) - objetivo[k];
        printf("           M%d %+8.2f (objetivo %+8.2f, error %+.2f)\n", k + 1, pos_motor(k),
               objetivo[k], e);
        if (fabs(e) > 0.8) return 0;
    }
    return 1;
}
static int chk_destino(void) { memcpy(objetivo, DESTINO, sizeof objetivo); return en_objetivo(); }
static int chk_inicio(void) {
    memcpy(objetivo, INICIO, sizeof objetivo);
    objetivo[2] = 152.10;
    return en_objetivo();
}
static double theta_guardada[4];
static int guardar_theta(void) {
    int k;
    for (k = 0; k < 4; k++) theta_guardada[k] = mot[k].theta;
    return 1;
}
static int chk_no_se_movio(void) {
    int k;
    for (k = 0; k < 4; k++)
        if (fabs(mot[k].theta - theta_guardada[k]) > 0.05) {
            printf("           M%d se movio %.3f deg\n", k + 1, mot[k].theta - theta_guardada[k]);
            return 0;
        }
    printf("           los 4 motores quietos (SIM no mueve nada)\n");
    return 1;
}
static int chk_motores_parados(void) {
    int k;
    for (k = 0; k < 4; k++) {
        printf("           M%d rpm %+.3f\n", k + 1, mot[k].rpm);
        if (fabs(mot[k].rpm) > 0.05) return 0;
    }
    return 1;
}
static int chk_status_listo(void) {
    int k, ok = 1;
    char clave[16];
    for (k = 1; k <= 4; k++) {
        int i;
        snprintf(clave, sizeof clave, "STAT M%d ", k);
        i = log_n - 1;
        while (i >= 0 && strncmp(log_lin[i], clave, strlen(clave)) != 0) i--;
        if (i < 0 || !strstr(log_lin[i], " EST=0 ") || !strstr(log_lin[i], " REF=1 ") ||
            !strstr(log_lin[i], " ERR=0 ")) ok = 0;
    }
    return ok;
}
static int chk_m4_err6(void) {
    int i = log_n - 1;
    while (i >= 0 && strncmp(log_lin[i], "STAT M4 ", 8) != 0) i--;
    return i >= 0 && strstr(log_lin[i], " ERR=6 ") != 0;
}
static double t_cierre;
static int marcar_t(void) { t_cierre = ahora_s(); return 1; }
static int chk_tiempo_cierre(void) {
    double d = ahora_s() - t_cierre;
    printf("           cierre hasta AGARRADO: %.2f s, servo %.0f us\n", d, servo_us);
    return d > 1.0 && d < 4.0 && servo_us >= PIEZA_CONTACTO_US && servo_us < PIEZA_CONTACTO_US + 60;
}

/* Inserta una trayectoria REAL desde donde quedo el brazo hasta INICIO. */
static int regresar(void) {
    Paso copia[PASOS_MAX];
    int resto = npasos - (ip + 1), k;
    double actual[4];
    memcpy(copia, &pasos[ip + 1], sizeof(Paso) * (size_t)resto);
    npasos = ip + 1;
    for (k = 0; k < 4; k++) actual[k] = pos_motor(k);
    if (actual[2] > 152.10) actual[2] = 152.10;
    agregar_trj(actual, INICIO, 4.0, 1, 1);
    FUNC(chk_inicio);
    memcpy(&pasos[npasos], copia, sizeof(Paso) * (size_t)resto);
    npasos += resto;
    return 1;
}

static void armar_guion(void) {
    TITULO("1. Arranque");
    ESPERAR("GRIP LISTO", 3000);
    ESPERAR("TLALOC V3.1", 500);
    PAUSA(500);
    ENVIAR("VERSION");
    ESPERAR("VERSION TLALOC 3.1", 500);
    ENVIAR("PING");
    ESPERAR("PONG", 500);
    ENVIAR("SYNC4=1,2,3,4");
    ESPERAR("ERR ORDEN DESCONOCIDA", 500);
    ENVIAR("STATUS");
    ESPERAR("SYNC ACT=0 ERR=0 BLOQ=0 RECOV=0 STOPMASK=0 WHY=0 ESTOP=0 BOTON=0", 500);
    FUNC(chk_status_listo);

    TITULO("2. Trayectoria en SIM (no debe mover nada)");
    FUNC(guardar_theta);
    agregar_trj(INICIO, DESTINO, 4.0, 0, 1);
    FUNC(chk_no_se_movio);

    TITULO("3. Dos trayectorias REAL seguidas, sin RECOVER entre ellas");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 1);
    FUNC(chk_destino);
    NO_DEBE("STOP LATCH", 300);
    agregar_trj(DESTINO, INICIO, 4.0, 1, 1);
    FUNC(chk_inicio);
    ENVIAR("STATUS");
    ESPERAR("SYNC ACT=0 ERR=0 BLOQ=0 RECOV=0", 500);

    TITULO("4. Gripper: agarrar, perder pieza, abrir, sin pieza, angulo, tara, umbral");
    PIEZA(1);
    FUNC(marcar_t);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP_OK CERRANDO", 300);
    ESPERAR("GRIP AGARRADO", 6000);
    FUNC(chk_tiempo_cierre);
    ENVIAR("GRIP_ESTADO");
    ESPERAR("GRIP_ESTADO EST=AGARRADO", 300);
    PIEZA(0);
    ESPERAR("GRIP PIEZA_PERDIDA", 500);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP SIN_PIEZA", 6000);
    ENVIAR("GRIP_ANG=40");
    ESPERAR("GRIP EN_POSICION ANG=40", 3000);
    ENVIAR("GRIP_ANG=99");
    ESPERAR("GRIP_ERR ORDEN", 300);
    ENVIAR("GRIP_TARA");
    ESPERAR("GRIP_TARA TARA=300", 300);
    ENVIAR("GRIP_UMBRAL=1500");
    ESPERAR("GRIP_OK U=1500", 300);
    ENVIAR("GRIP_FUERZA");
    ESPERAR("GRIP_FUERZA RAW=300 F=0 U=1500 H=375", 300);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);

    TITULO("4b. Histeresis: ruido, pieza que se afloja, limite de re-apriete");
    PIEZA(0);
    ENVIAR("GRIP_CERRAR");
    PAUSA(400);
    PICO();                       /* una lectura suelta arriba del umbral: NO debe agarrar */
    NO_DEBE("GRIP AGARRADO", 3500);
    ESPERAR("GRIP SIN_PIEZA", 1000);
    ENVIAR("GRIP_HIST=2000");     /* H debe ser menor que U */
    ESPERAR("GRIP_ERR ORDEN", 300);
    ENVIAR("GRIP_HIST=400");
    ESPERAR("GRIP_OK H=400 (REAPRIETA BAJO 1100)", 300);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);
    PIEZA(1);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP AGARRADO", 6000);
    ABLANDAR(4);                  /* F baja ~240: queda dentro de la banda, NO re-aprieta */
    NO_DEBE("GRIP REAPRETANDO", 500);
    ABLANDAR(8);                  /* F baja otros ~480: abajo de U-H -> re-aprieta hasta U */
    ESPERAR("GRIP REAPRETANDO", 500);
    ESPERAR("GRIP AGARRADO", 1000);
    ABLANDAR(15); ESPERAR("GRIP AGARRADO", 1500);
    ABLANDAR(15); ESPERAR("GRIP AGARRADO", 1500);
    ABLANDAR(15); ESPERAR("GRIP AGARRADO", 1500);
    ABLANDAR(15); ESPERAR("GRIP AGARRADO", 1500);
    ABLANDAR(15); ESPERAR("GRIP AGARRADO", 1500);
    ABLANDAR(15);                 /* ya paso de 100 us desde el primer contacto */
    ESPERAR("GRIP REAPRIETE_AL_LIMITE", 1500);
    ABLANDAR(5);
    NO_DEBE("GRIP REAPRETANDO", 500);   /* al limite: no vuelve a apretar */
    PIEZA(0);
    ESPERAR("GRIP PIEZA_PERDIDA", 500);
    ENVIAR("GRIP_ESTADO");
    ESPERAR("GRIP_ESTADO EST=SIN_PIEZA", 300);
    ENVIAR("GRIP_UMBRAL=1500");
    ESPERAR("GRIP_OK U=1500 H=375", 300);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);

    TITULO("5. Gripper cerrando DURANTE una trayectoria REAL");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    PIEZA(1);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP AGARRADO", 6000);
    ESPERAR("TRJ_DONE_REAL", 6000);
    HB(0);
    FUNC(chk_destino);
    agregar_trj(DESTINO, INICIO, 4.0, 1, 1);
    FUNC(chk_inicio);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);
    PIEZA(0);

    TITULO("6. Puente deja de mandar heartbeat -> paro enclavado");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    PAUSA(1500);
    HB(0);
    ESPERAR("STOP LATCH CAUSE=230 ACKMASK=15", 2000);
    ESPERAR("ERR TRJ WATCHDOG HOST", 200);
    ENVIAR("TRJ_BEGIN=2");
    ESPERAR("ERR TRJ_BEGIN", 500);
    ENVIAR("RECOVER");
    ESPERAR("ERR RECOVER NO_SEGURO", 500);
    PAUSA(3000);
    FUNC(chk_motores_parados);
    ENVIAR("RECOVER");
    ESPERAR("RECOVER OK", 500);
    FUNC(regresar);

    TITULO("7. STOP por software: el gripper sigue funcionando, RECOVER manual");
    ENVIAR("STOP");
    ESPERAR("STOP LATCH CAUSE=99 ACKMASK=15", 1000);
    PIEZA(1);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP AGARRADO", 6000);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);
    PIEZA(0);
    ENVIAR("STATUS");
    ESPERAR("SYNC ACT=0 ERR=0 BLOQ=1 RECOV=1 STOPMASK=15 WHY=99", 500);
    ENVIAR("RECOVER");
    ESPERAR("RECOVER OK", 500);
    ENVIAR("STATUS");
    ESPERAR("SYNC ACT=0 ERR=0 BLOQ=0 RECOV=0", 500);

    TITULO("8. Paro fisico DURANTE trayectoria REAL con el gripper cerrando");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    ENVIAR("GRIP_CERRAR");
    PAUSA(1500);
    ESTOP(1);
    ESPERAR("GRIP DETENIDO (PARO DE EMERGENCIA)", 1000);
    ESPERAR("STOP LATCH CAUSE=200 ACKMASK=15", 1000);
    ESPERAR("ALERTA PARO DE EMERGENCIA", 500);
    HB(0);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP_ERR PARO DE EMERGENCIA", 500);
    PAUSA(2000);
    FUNC(chk_motores_parados);
    ENVIAR("RECOVER");
    ESPERAR("ERR RECOVER: PARO DE EMERGENCIA PRESIONADO", 500);
    ESTOP(0);
    ESPERAR("PARO LIBERADO", 2000);
    PAUSA(1500);                  /* como el puente: reintenta RECOVER cada 1.5 s */
    ENVIAR("RECOVER");
    ESPERAR("RECOVER OK", 500);
    ENVIAR("GRIP_ABRIR");
    ESPERAR("GRIP ABIERTO", 3000);
    FUNC(regresar);

    TITULO("9. Un motor se traba durante la trayectoria -> paro por seguimiento");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    PAUSA(1500);
    TRABAR(2, 1);
    ESPERAR("STOP LATCH CAUSE=233 ACKMASK=15", 2000);
    ESPERAR("ERR TRJ ENCODER/TRACKING", 200);
    HB(0);
    TRABAR(2, 0);
    PAUSA(3000);
    ENVIAR("RECOVER");
    ESPERAR("RECOVER OK", 500);
    FUNC(regresar);

    TITULO("10. M4 deja de contestar CAN en reposo -> paro, M4 con ERR=6, RECOVER rechazado");
    CAN_MUERTO(3, 1);
    ESPERAR("STOP LATCH CAUSE=84", 3000);
    ESPERAR("ALERTA STOP SIN ACK COMPLETO", 500);
    PAUSA(3000);
    ENVIAR("STATUS");
    ESPERAR("SYNC ", 500);
    FUNC(chk_m4_err6);
    ENVIAR("RECOVER");
    ESPERAR("ERR RECOVER NO_SEGURO", 500);
    ESPERAR("RECOVCHK M4", 300);

    TITULO("11. Gripper con M4 sin CAN: no se congela (cada lectura de M4 espera 600 ms)");
    PIEZA(1);
    FUNC(marcar_t);
    ENVIAR("GRIP_CERRAR");
    ESPERAR("GRIP AGARRADO", 6000);
    FUNC(chk_tiempo_cierre);
}

static void armar_guion_v23(void) {
    TITULO("V2.3: arranque");
    ESPERAR("TLALOC V2.3", 3000);
    PAUSA(500);
    TITULO("V2.3: dos trayectorias REAL seguidas");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 1);
    FUNC(chk_destino);
    agregar_trj(DESTINO, INICIO, 4.0, 1, 1);
    FUNC(chk_inicio);
    TITULO("V2.3: heartbeat perdido");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    PAUSA(1500);
    HB(0);
    ESPERAR("STOP LATCH CAUSE=230 ACKMASK=15", 2000);
    PAUSA(3000);
    ENVIAR("RECOVER");
    ESPERAR("RECOVER OK", 500);
    FUNC(regresar);
    TITULO("V2.3: motor trabado");
    agregar_trj(INICIO, DESTINO, 4.0, 1, 0);
    PAUSA(1500);
    TRABAR(2, 1);
    ESPERAR("STOP LATCH CAUSE=233 ACKMASK=15", 2000);
    HB(0);
    TRABAR(2, 0);
}

extern int tlaloc_main(void);
int main(int argc, char **argv) {
    int k;
    if (argc > 1 && strcmp(argv[1], "-q") == 0) verbose = 0;
    setvbuf(stdout, 0, _IOLBF, 0);
    for (k = 0; k < 4; k++) mot[k].theta = THETA0[k];
    if (argc > 1 && strcmp(argv[argc - 1], "-v23") == 0) armar_guion_v23();
    else armar_guion();
    return tlaloc_main();
}
