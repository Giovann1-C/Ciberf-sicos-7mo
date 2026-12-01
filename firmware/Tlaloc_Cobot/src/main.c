/*
 * TLALOC V3.1 - Cobot MoMa: brazo de 4 GDL + gripper.
 * NXP FRDM-A-S32K344 | motores GIM8108 por CAN0 | UART6 115200 (USB) con el puente ROS 2.
 *
 * El brazo se mueve SOLO con trayectorias TRJ: el puente manda todos los puntos, la NXP
 * interpola (Hermite) y ajusta la velocidad (C1) de los 4 motores cada ~30-60 ms.
 *
 * Ordenes por UART (una por linea, terminan en \n):
 *   PING                     -> PONG
 *   VERSION                  -> VERSION TLALOC 3.1
 *   STATUS                   -> STAT M1..M4 + linea SYNC (bloqueo, paro, causa)
 *   STOP                     -> frena los 4 motores y BLOQUEA (paro enclavado)
 *   RECOVER                  -> desbloquea si los 4 motores estan quietos y con datos frescos
 *   TRJ_MODE=SIM | TRJ_MODE=REAL, TRJ_BEGIN=n, TRJ_PT=i,ms,q1,q2,q3,q4,
 *   TRJ_ARM, TRJ_START, TRJ_HB, TRJ_ABORT        -> trayectoria (seccion TRAYECTORIA)
 *   GRIP_...                 -> gripper (gripper.h)
 *
 * Seguridad (sin cambios desde V2.2):
 *   - Paro fisico en PTA17 (NC a GND, activo en 1): si se QUITA la GND (boton presionado o
 *     cable cortado/suelto) -> broadcast C1=0 inmediato y bloqueo. Pull-up interno.
 *   - Boton RECOVER en PTB20 (NA a GND, activo en 0): hace lo mismo que la orden RECOVER
 *     (mismas revisiones de seguridad). Hay que soltarlo y volver a apretar para repetir.
 *   - Cualquier falla (CAN, encoder, seguimiento > 2.5 deg, sin heartbeat 1.2 s) frena y
 *     BLOQUEA. Solo RECOVER (manual) desbloquea, y solo con los motores quietos.
 *   - Al encender toma la posicion de cada motor como GUARDADO: encender con el brazo en
 *     GUARDADO.
 *
 * V3.0 (sobre V2.3): integra el gripper y quita lo que el sistema ya no usa (SYNC, SYNC4,
 * ALL, M#=, VEL, INFO, ACK, CLK_STATUS, TRJ_STATUS y los movimientos B2/C3/DA01).
 * El control de trayectorias, los paros y RECOVER funcionan igual que en V2.3.
 * V3.1: gripper con histeresis (GRIP_HIST) y atendido tambien durante las esperas de CAN.
 * V3.1-NC (2026-11-29): paro invertido. Antes paraba al LLEGAR GND; ahora para al QUITARSE.
 *   VERSION y el aviso de arranque siguen diciendo 3.1 (protocolo UART identico; los puentes
 *   leen la version de "TLALOC V3.1:" -> NO poner sufijos como "-NC" antes de los dos puntos).
 *   + boton fisico de RECOVER en PTB20.
 */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "Mcal.h"
#include "Clock_Ip.h"
#include "Siul2_Port_Ip.h"
#include "Siul2_Port_Ip_Cfg.h"
#include "Siul2_Dio_Ip.h"
#include "FlexCAN_Ip.h"
#include "OsIf.h"
#include "Lpuart_Uart_Ip.h"
#include "IntCtrl_Ip.h"

#include "gripper.h"

#define TLALOC_VERSION "3.1"

/* ======================= Comunicacion ======================= */
#define CAN_INST INST_FLEXCAN_0
#define MB_TX 0U
#define MB_RX 1U
#define CAN_TX_MS 200U
#define CAN_RX_A4_MS 200U           /* respuesta a la lectura de estado (A4) */
#define CAN_RX_C1_MS 350U           /* respuesta a la orden de velocidad (C1) */
#define CAN_BROADCAST_ID 0x00U
#define A4_INTENTOS 3U
#define A4_PAUSA_MS 6U
#define C1_ALTO_INTENTOS 2U
#define C1_ALTO_PAUSA_MS 12U
#define FALLOS_CAN_MAX 3U           /* lecturas seguidas sin respuesta -> motor perdido */
#define DATO_FRESCO_MS 1200U        /* lectura mas vieja que esto no sirve para mover */

#define UART_INST 6U
#define LINEA_MAX 96U
#define COLA_N 4U

/* ======================= Lazo principal ======================= */
#define PAUSA_POLL_MS 10U           /* entre lecturas de motores, en reposo */
#define PAUSA_CICLO_MS 20U
#define TRJ_PAUSA_POLL_MS 2U        /* con trayectoria activa: C1 cada ~30-60 ms */
#define TRJ_PAUSA_CICLO_MS 5U

/* ======================= Encoders ======================= */
#define CUENTAS_VUELTA 16384.0F
#define SALTO_MAX_DEG 180.0F        /* salto mayor entre lecturas = encoder corrupto */
#define RPM_QUIETO_ARRANQUE 2.0F    /* al tomar referencia el motor debe estar quieto */

/* ======================= RECOVER ======================= */
#define RECOVER_LECTURAS_ESTABLES 25U
#define RECOVER_FRESCO_MS 800U
#define RECOVER_RPM_MAX 1.20F
#define RECOVER_DELTA_DEG 0.65F

/* ============ Paro fisico (PTA17, NC a GND: activo en 1 = sin GND, falla segura) ============ */
#define ESTOP_MSCR 17U
#define ESTOP_PORT PTA_H_HALF
#define ESTOP_PIN 1U
#define ESTOP_NIVEL_ACTIVO 1U        /* 1 = pin sin GND (pull-up) -> PARO */
#define ESTOP_LIBERAR_CICLOS 10U
#define ESTOP_BROADCAST_VECES 2U

/* ============ Boton RECOVER (PTB20, NA a GND: activo en 0, pull-up interno) ============ */
#define BTNREC_MSCR 52U              /* PTB20 = 32 + 20 */
#define BTNREC_PORT PTB_H_HALF
#define BTNREC_PIN 4U                /* 20 - 16 */
#define BTNREC_NIVEL_ACTIVO 0U
#define BTNREC_ANTIRREBOTE_MS 50U    /* apretado estable este tiempo -> RECOVER */

/* ======================= Trayectoria ======================= */
#define TRJ_MAX_PUNTOS 64U
#define TRJ_MAX_MS 60000U
#define TRJ_MIN_TRAMO_MS 150U
#define TRJ_C1_PERIODO_MS 30U
#define TRJ_HEARTBEAT_MS 1200U      /* sin TRJ_HB del puente -> paro */
#define TRJ_ERR_MAX_DEG 2.50F       /* encoder vs curva -> paro */
#define TRJ_INICIO_ERR_DEG 0.75F
#define TRJ_FIN_ERR_DEG 0.80F
#define TRJ_FIN_RPM 0.80F
#define TRJ_FIN_ESPERA_MS 2500U
#define TRJ_KP_POR_S 3.0F
#define TRJ_RPM_MAX 4.0F            /* 24 deg/s */
#define TRJ_ACEL_RPM_S 3.0F         /* 18 deg/s^2 */
#define TRJ_SIM_REPORTE_MS 500U

/* ======================= Causas de paro (WHY / CAUSE) ======================= */
#define CAUSA_STOP 99U
#define CAUSA_SIN_CAN 80U           /* + id del motor */
#define CAUSA_ESTOP 200U
#define CAUSA_TRJ_ABORT 220U
#define CAUSA_TRJ_A_SIM 226U
#define CAUSA_TRJ_HEARTBEAT 230U
#define CAUSA_TRJ_SEGUIMIENTO 231U  /* + indice 0..3 */
#define CAUSA_TRJ_C1 240U           /* + indice 0..3 */
#define CAUSA_TRJ_ALTO_FINAL 245U   /* + indice 0..3 */
#define CAUSA_TRJ_NO_LLEGO 249U

/* Estado de cada motor (EST) y error (ERR) */
#define EST_LISTO 0U
#define EST_EN_POSICION 2U
#define EST_SIN_CAN 6U
#define EST_SALTO_ENCODER 7U
#define EST_MOVIA_AL_ARRANCAR 8U
#define EST_SIN_REFERENCIA 9U
#define EST_FRENADO 10U

/* ======================= Reloj DWT (Cortex-M7) =======================
 * Verificar CORE_CLK = 160 MHz en Clocks Configuration. El contador de 32 bits
 * se consulta muchas veces por segundo (da la vuelta cada ~26 s). */
#define CORE_HZ 160000000UL
#define CICLOS_POR_MS (CORE_HZ / 1000UL)
#define DEMCR_REG (*(volatile uint32_t *)0xE000EDFCUL)
#define DWT_CTRL_REG (*(volatile uint32_t *)0xE0001000UL)
#define DWT_CYCCNT_REG (*(volatile uint32_t *)0xE0001004UL)
#define DWT_LAR_REG (*(volatile uint32_t *)0xE0001FB0UL)

#define NUM_PINES NUM_OF_CONFIGURED_PINS_PortContainer_0_BOARD_InitPeripherals
#define CONFIG_PINES g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals

/* ======================= Tipos y estado ======================= */
typedef struct {
    uint8_t id;            /* CAN id = numero de motor */
    float home;            /* posicion de GUARDADO (deg de motor) */
    float sign;            /* sentido del encoder */
    float lo, hi;          /* limites del motor (deg) */

    float pos;             /* posicion actual (deg), valida si ref = 1 */
    float target;          /* posicion de reposo/objetivo (OBJ100) */
    float encPrev, encNow; /* angulo del encoder en la vuelta (deg) */
    float rpm, iq;

    uint32_t ref, state, err;
    uint32_t rxOK;         /* lecturas buenas (el puente vigila que avance) */
    uint32_t fallosSeguidos;
    uint32_t ultimoBuenoMs;

    uint32_t quietoLecturas;   /* RECOVER: lecturas seguidas sin moverse */
    float quietoPos;
    uint32_t quietoDesdeMs;
} Motor;

/* M1..M4 = Joint_0..Joint_3. GUARDADO = posicion al encender. */
static Motor s_m[4] = {
    { .id = 1U, .home = 0.0F,     .sign = -1.0F, .lo = -200.0F,  .hi = 200.0F,
      .pos = 0.0F,     .target = 0.0F,     .state = EST_SIN_REFERENCIA },
    { .id = 2U, .home = -107.41F, .sign = -1.0F, .lo = -108.4F,  .hi = 105.65F,
      .pos = -107.41F, .target = -107.41F, .state = EST_SIN_REFERENCIA },
    { .id = 3U, .home = 152.47F,  .sign = 1.0F,  .lo = -157.24F, .hi = 157.24F,
      .pos = 152.47F,  .target = 152.47F,  .state = EST_SIN_REFERENCIA },
    { .id = 4U, .home = -126.565F, .sign = -1.0F, .lo = -127.6F, .hi = 125.0F,
      .pos = -126.565F, .target = -126.565F, .state = EST_SIN_REFERENCIA },
};

/* Limites del URDF / MoveIt (las trayectorias no pueden salir de aqui) */
static const float TRJ_LO[4] = { -200.0F, -107.41F, -157.24F, -126.565F };
static const float TRJ_HI[4] = {  200.0F,  105.65F,  152.10F,  125.0F };

/* Paro enclavado: BLOQ = RECOV = s_bloqueado hasta RECOVER */
static uint8_t s_bloqueado = 0U;
static uint32_t s_causa = 0U;
static uint32_t s_stopMask = 0U;
static uint32_t s_stopDesdeMs = 0U;

/* Paro fisico */
static uint8_t s_estop = 0U;
static uint8_t s_estopPedido = 0U;
static uint32_t s_estopEventos = 0U;
static uint32_t s_estopLibre = 0U;
static uint8_t s_estopAvisoLibre = 0U;

/* Boton RECOVER: s_btnRecArmado = 1 solo despues de verlo suelto (evita disparos al
   encender con el boton atorado y repetir mientras se mantiene apretado). */
static uint8_t s_btnRecArmado = 0U;
static uint8_t s_btnRecContando = 0U;
static uint32_t s_btnRecDesdeMs = 0U;

/* Reloj */
static uint32_t s_ms = 0U;
static uint32_t s_dwtPrev = 0U;
static uint32_t s_dwtResto = 0U;
static uint8_t s_relojOk = 0U;

/* CAN */
static Flexcan_Ip_MsgBuffType s_canRx;
static uint32_t s_canFalla = 0U;

/* UART: el callback arma lineas y las encola; el lazo las procesa */
static uint8_t s_uartByte = 0U;
static char s_rxParcial[LINEA_MAX];
static char s_rxCola[COLA_N][LINEA_MAX];
static volatile uint32_t s_rxLargo = 0U;
static volatile uint32_t s_colaIn = 0U;
static volatile uint32_t s_colaOut = 0U;
static volatile uint32_t s_uartDesborde = 0U;
static volatile uint32_t s_uartErrores = 0U;

/* Trayectoria */
typedef struct {
    uint32_t ms;
    float q[4];
} TrajPunto;

static TrajPunto s_trj[TRJ_MAX_PUNTOS];
static uint32_t s_trjEsperados = 0U;
static uint32_t s_trjRecibidos = 0U;
static uint8_t s_trjArmada = 0U;
static uint8_t s_trjActiva = 0U;
static uint8_t s_trjRealPermitido = 0U;
static uint8_t s_trjReal = 0U;
static uint32_t s_trjInicioMs = 0U;
static uint32_t s_trjUltimoC1Ms = 0U;
static uint32_t s_trjUltimoReporteMs = 0U;
static uint32_t s_trjHeartbeatMs = 0U;
static uint32_t s_trjFinEstable = 0U;
static float s_trjUltimaVel[4];
static uint32_t s_trjVelMs = 0U;
/* Estadisticas (TRJ_STATS) */
static uint32_t s_trjTicks = 0U;
static uint32_t s_trjUltimoTick = 0U;
static uint32_t s_trjTickMax = 0U;
static uint32_t s_trjC1 = 0U;
static uint32_t s_trjC1Max = 0U;

/* ======================= Utilidades ======================= */
static float AbsF(float v) {
    return v < 0.0F ? -v : v;
}

static float MinF(float a, float b) {
    return a < b ? a : b;
}

static float Limitar(float x, float lo, float hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

static float DeltaCircular(float a, float b) {
    float d = a - b;
    if (d > 180.0F) d -= 360.0F;
    else if (d < -180.0F) d += 360.0F;
    return d;
}

static void Say(const char *s) {
    (void)Lpuart_Uart_Ip_SyncSend(UART_INST, (const uint8_t *)s, (uint32_t)strlen(s), 1000000U);
}

/* ======================= Reloj DWT ======================= */
static void RelojInit(void) {
    volatile uint32_t i;
    uint32_t primero;

    DEMCR_REG |= (1UL << 24);
    DWT_LAR_REG = 0xC5ACCE55UL;
    DWT_CYCCNT_REG = 0U;
    DWT_CTRL_REG |= 1UL;
    primero = DWT_CYCCNT_REG;
    for (i = 0U; i < 1000U; i++) {
        __asm volatile("nop");
    }
    s_dwtPrev = DWT_CYCCNT_REG;
    s_dwtResto = 0U;
    s_ms = 0U;
    s_relojOk = ((DWT_CTRL_REG & 1UL) != 0UL && (DWT_CTRL_REG & (1UL << 25)) == 0UL &&
                 s_dwtPrev != primero) ? 1U : 0U;
}

static void RelojAvanzar(void) {
    uint32_t ahora, delta;
    uint64_t total;

    if (!s_relojOk) return;
    ahora = DWT_CYCCNT_REG;
    delta = ahora - s_dwtPrev;
    s_dwtPrev = ahora;
    total = (uint64_t)s_dwtResto + (uint64_t)delta;
    s_ms += (uint32_t)(total / (uint64_t)CICLOS_POR_MS);
    s_dwtResto = (uint32_t)(total % (uint64_t)CICLOS_POR_MS);
}

/* ======================= Paro fisico (deteccion) ======================= */
static void EStop_Init(void) {
    IP_SIUL2->MSCR[ESTOP_MSCR] = SIUL2_MSCR_IBE_MASK | SIUL2_MSCR_PUE_MASK | SIUL2_MSCR_PUS_MASK;
}

static void BtnRecover_Init(void) {
    IP_SIUL2->MSCR[BTNREC_MSCR] = SIUL2_MSCR_IBE_MASK | SIUL2_MSCR_PUE_MASK | SIUL2_MSCR_PUS_MASK;
}

static uint8_t EStop_Presionado(void) {
    uint8_t a = (uint8_t)Siul2_Dio_Ip_ReadPin(ESTOP_PORT, ESTOP_PIN);
    uint8_t b = (uint8_t)Siul2_Dio_Ip_ReadPin(ESTOP_PORT, ESTOP_PIN);
    return (a == ESTOP_NIVEL_ACTIVO && b == ESTOP_NIVEL_ACTIVO) ? 1U : 0U;
}

/* C1=0 a todos los motores sin esperar respuesta (lo mas rapido posible) */
static void EStop_Broadcast(void) {
    static const uint8_t alto[5] = { 0xC1U, 0U, 0U, 0U, 0U };
    Flexcan_Ip_DataInfoType tx = { 0 };
    uint8_t k;

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = 5U;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;
    for (k = 0U; k < ESTOP_BROADCAST_VECES; k++) {
        (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_TX);
        (void)FlexCAN_Ip_SendBlocking(CAN_INST, MB_TX, &tx, CAN_BROADCAST_ID, alto, CAN_TX_MS);
    }
}

/* Se llama en todas las esperas: el boton se atiende aunque el lazo este ocupado. */
static void EStop_Detectar(void) {
    if (s_estop || s_estopPedido || !EStop_Presionado()) return;
    s_estopPedido = 1U;
    EStop_Broadcast();
    Gripper_Paro();
}

static void EsperarMs(uint32_t ms) {
    uint32_t n = OsIf_MicrosToTicks(ms * 1000U, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    uint32_t t = OsIf_GetCounter(FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    uint32_t suma = 0U;

    while (suma < n) {
        EStop_Detectar();
        RelojAvanzar();
        Gripper_Servicio(s_ms);
        suma += OsIf_GetElapsed(&t, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    }
}

/* ======================= CAN ======================= */
static uint8_t CAN_Init(void) {
    Flexcan_Ip_DataInfoType info = { 0 };

    if (FlexCAN_Ip_Init(CAN_INST, &FlexCAN_State0, &FlexCAN_Config0) != FLEXCAN_STATUS_SUCCESS)
        return 0U;
    if (FlexCAN_Ip_SetStartMode(CAN_INST) != FLEXCAN_STATUS_SUCCESS)
        return 0U;
    (void)FlexCAN_Ip_SetRxIndividualMask(CAN_INST, MB_RX, 0x000U);
    info.msg_id_type = FLEXCAN_MSG_ID_STD;
    info.data_length = 8U;
    info.is_polling = TRUE;
    info.is_remote = FALSE;
    return FlexCAN_Ip_ConfigRxMb(CAN_INST, MB_RX, &info, 0x000U) == FLEXCAN_STATUS_SUCCESS
           ? 1U : 0U;
}

/*
 * Manda 'datos' al motor 'id' y espera su respuesta: mismo id, 'largoResp' bytes y el
 * mismo primer byte (codigo de orden). Devuelve 1 si llego.
 * s_canFalla: 1 config RX, 2 armar RX, 3 envio, 4 sin respuesta, 5 respuesta equivocada.
 */
static uint8_t CAN_Transaccion(uint8_t id, const uint8_t *datos, uint8_t largo,
                               uint8_t *resp, uint8_t largoResp, uint32_t esperaMs) {
    Flexcan_Ip_DataInfoType tx = { 0 };
    Flexcan_Ip_DataInfoType rx = { 0 };
    uint32_t ticks, inicio, pasado = 0U;
    uint8_t i, otra = 0U;

    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_TX);

    rx.msg_id_type = FLEXCAN_MSG_ID_STD;
    rx.data_length = 8U;
    rx.is_polling = TRUE;
    rx.is_remote = FALSE;
    if (FlexCAN_Ip_ConfigRxMb(CAN_INST, MB_RX, &rx, id) != FLEXCAN_STATUS_SUCCESS) {
        s_canFalla = 1U;
        return 0U;
    }
    if (FlexCAN_Ip_Receive(CAN_INST, MB_RX, &s_canRx, TRUE) != FLEXCAN_STATUS_SUCCESS) {
        s_canFalla = 2U;
        return 0U;
    }

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = largo;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;
    if (FlexCAN_Ip_SendBlocking(CAN_INST, MB_TX, &tx, id, datos, CAN_TX_MS) !=
        FLEXCAN_STATUS_SUCCESS) {
        (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
        s_canFalla = 3U;
        return 0U;
    }

    ticks = OsIf_MicrosToTicks(esperaMs * 1000U, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    inicio = OsIf_GetCounter(FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    while (pasado < ticks) {
        EStop_Detectar();
        RelojAvanzar();
        Gripper_Servicio(s_ms);        /* el gripper no se congela si un motor tarda */
        FlexCAN_Ip_MainFunctionRead(CAN_INST, MB_RX);
        if (FlexCAN_Ip_GetTransferStatus(CAN_INST, MB_RX) == FLEXCAN_STATUS_SUCCESS) {
            if (s_canRx.msgId == id && s_canRx.dataLen == largoResp &&
                s_canRx.data[0] == datos[0]) {
                for (i = 0U; i < largoResp; i++) resp[i] = s_canRx.data[i];
                s_canFalla = 0U;
                return 1U;
            }
            otra = 1U;
            (void)FlexCAN_Ip_Receive(CAN_INST, MB_RX, &s_canRx, TRUE);
        }
        pasado += OsIf_GetElapsed(&inicio, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE);
    }
    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    s_canFalla = otra ? 5U : 4U;
    return 0U;
}

/* Velocidad C1 (rpm del motor, con signo). Bloqueado o en paro solo se permite 0. */
static uint8_t C1_Enviar(uint8_t id, float rpm) {
    int32_t escala = (int32_t)(rpm * 100.0F + (rpm >= 0.0F ? 0.5F : -0.5F));
    uint32_t bits = (uint32_t)escala;
    uint8_t p[5] = { 0xC1U, (uint8_t)bits, (uint8_t)(bits >> 8),
                     (uint8_t)(bits >> 16), (uint8_t)(bits >> 24) };
    uint8_t r[8] = { 0 };

    EStop_Detectar();
    if ((s_bloqueado || s_estop || s_estopPedido) && escala != 0) return 0U;
    return CAN_Transaccion(id, p, 5U, r, 5U, CAN_RX_C1_MS);
}

static uint8_t C1_Alto(uint8_t id) {
    uint8_t k;

    for (k = 0U; k < C1_ALTO_INTENTOS; k++) {
        if (C1_Enviar(id, 0.0F)) return 1U;
        if (k + 1U < C1_ALTO_INTENTOS) EsperarMs(C1_ALTO_PAUSA_MS);
    }
    return 0U;
}

/* ======================= Paro enclavado ======================= */
static void TrajLimpiar(void) {
    s_trjEsperados = 0U;
    s_trjRecibidos = 0U;
    s_trjArmada = 0U;
    s_trjActiva = 0U;
    s_trjFinEstable = 0U;
    s_trjRealPermitido = 0U;
    s_trjReal = 0U;
}

/* Frena los 4 motores (C1=0 con confirmacion) y bloquea hasta RECOVER. */
static void PararYBloquear(uint32_t causa) {
    char txt[120];
    uint8_t i, mask = 0U;

    TrajLimpiar();
    s_bloqueado = 1U;
    s_causa = causa;
    s_stopMask = 0U;
    s_stopDesdeMs = s_ms;
    for (i = 0U; i < 4U; i++) {
        s_m[i].quietoLecturas = 0U;
        s_m[i].quietoPos = s_m[i].pos;
        s_m[i].quietoDesdeMs = s_ms;
        if (s_m[i].err == 0U) s_m[i].state = EST_FRENADO;
    }
    for (i = 0U; i < 4U; i++) {
        if (C1_Alto(s_m[i].id)) mask |= (uint8_t)(1U << i);
    }
    s_stopMask = mask;

    (void)snprintf(txt, sizeof(txt),
                   "STOP LATCH CAUSE=%lu ACKMASK=%u (15=4 ACK) RECOVER=PENDIENTE\n",
                   (unsigned long)causa, (unsigned)mask);
    Say(txt);
    if (mask != 0x0FU)
        Say("ALERTA STOP SIN ACK COMPLETO; REENVIAR STOP Y VERIFICAR FISICAMENTE\n");
}

static void EStop_Servicio(void) {
    char txt[150];

    if (!s_estop) {
        EStop_Detectar();
        if (s_estopPedido) {
            PararYBloquear(CAUSA_ESTOP);
            s_estop = 1U;
            s_estopPedido = 0U;
            s_estopEventos++;
            s_estopLibre = 0U;
            s_estopAvisoLibre = 0U;
            (void)snprintf(txt, sizeof(txt),
                           "ALERTA PARO DE EMERGENCIA PTA17; MOTORES FRENADOS CON ENERGIA; "
                           "SOLTAR BOTON Y RECOVER EVENTOS=%lu\n",
                           (unsigned long)s_estopEventos);
            Say(txt);
        }
        return;
    }
    if (EStop_Presionado()) {
        s_estopLibre = 0U;
        s_estopAvisoLibre = 0U;
    } else if (s_estopLibre < ESTOP_LIBERAR_CICLOS) {
        s_estopLibre++;
    } else if (!s_estopAvisoLibre) {
        s_estopAvisoLibre = 1U;
        Say("PARO LIBERADO: BOTON SUELTO; USAR RECOVER\n");
    }
}

/* ======================= RECOVER ======================= */
/* Bits de por que un motor NO se puede desbloquear (RECOVCHK R=...). 0 = listo. */
static uint32_t RecoverRazones(const Motor *m) {
    uint32_t r = 0U;

    if (!m->ref) r |= 1U;                                            /* sin referencia */
    if (m->err != 0U) r |= 2U;                                       /* con error */
    if (s_ms - m->ultimoBuenoMs > RECOVER_FRESCO_MS) r |= 4U;        /* dato viejo */
    if (m->fallosSeguidos >= 2U) r |= 8U;                            /* CAN fallando */
    if (m->quietoLecturas < RECOVER_LECTURAS_ESTABLES) r |= 16U;     /* aun no estable */
    if (AbsF(m->rpm) > RECOVER_RPM_MAX) r |= 64U;                    /* girando */
    if (AbsF(m->pos - m->quietoPos) > RECOVER_DELTA_DEG) r |= 128U;  /* se movio */
    if (m->pos < m->lo || m->pos > m->hi) r |= 256U;                 /* fuera de limites */
    if (m->rxOK == 0U) r |= 512U;                                    /* nunca contesto */
    return r;
}

static void Recover(void) {
    char txt[160];
    uint8_t i, listo = (s_stopMask == 0x0FU) ? 1U : 0U;

    if (!s_bloqueado) {
        Say("ERR RECOVER: NO HAY PARADA PENDIENTE; USAR STOP PRIMERO\n");
        return;
    }
    if (s_estop && (EStop_Presionado() || s_estopLibre < ESTOP_LIBERAR_CICLOS)) {
        Say("ERR RECOVER: PARO DE EMERGENCIA PRESIONADO; SOLTAR BOTON\n");
        return;
    }
    RelojAvanzar();
    for (i = 0U; i < 4U; i++) {
        if (RecoverRazones(&s_m[i]) != 0U) listo = 0U;
    }
    if (!listo) {
        (void)snprintf(txt, sizeof(txt),
                       "ERR RECOVER NO_SEGURO MASK=%lu STOP_AGE_MS=%lu; RECOVCHK SIGUE\n",
                       (unsigned long)s_stopMask, (unsigned long)(s_ms - s_stopDesdeMs));
        Say(txt);
        for (i = 0U; i < 4U; i++) {
            const Motor *m = &s_m[i];
            (void)snprintf(txt, sizeof(txt),
                           "RECOVCHK M%u R=%lu REF=%lu ERR=%lu FCAN=%lu RPM100=%ld S=%lu "
                           "DP100=%ld A4AGE=%lu\n",
                           (unsigned)m->id, (unsigned long)RecoverRazones(m),
                           (unsigned long)m->ref, (unsigned long)m->err,
                           (unsigned long)m->fallosSeguidos, (long)(m->rpm * 100.0F),
                           (unsigned long)m->quietoLecturas,
                           (long)((m->pos - m->quietoPos) * 100.0F),
                           (unsigned long)(s_ms - m->ultimoBuenoMs));
            Say(txt);
        }
        return;
    }
    for (i = 0U; i < 4U; i++) {
        s_m[i].target = s_m[i].pos;
        s_m[i].state = EST_EN_POSICION;
    }
    s_bloqueado = 0U;
    s_estop = 0U;
    s_estopLibre = 0U;
    s_estopAvisoLibre = 0U;
    Say("RECOVER OK: 4 MOTORES DETENIDOS; REFERENCIAS ACTUALES CONSERVADAS\n");
}

/* Boton fisico de RECOVER: un RECOVER por cada apretada (flanco con antirrebote). */
static void BtnRecover_Servicio(void) {
    uint8_t a = (uint8_t)Siul2_Dio_Ip_ReadPin(BTNREC_PORT, BTNREC_PIN);
    uint8_t b = (uint8_t)Siul2_Dio_Ip_ReadPin(BTNREC_PORT, BTNREC_PIN);
    uint8_t apretado = (a == BTNREC_NIVEL_ACTIVO && b == BTNREC_NIVEL_ACTIVO) ? 1U : 0U;

    if (!apretado) {
        s_btnRecArmado = 1U;
        s_btnRecContando = 0U;
        return;
    }
    if (!s_btnRecArmado) return;
    if (!s_btnRecContando) {
        s_btnRecContando = 1U;
        s_btnRecDesdeMs = s_ms;
        return;
    }
    if (s_ms - s_btnRecDesdeMs < BTNREC_ANTIRREBOTE_MS) return;
    s_btnRecArmado = 0U;            /* hasta que lo suelten */
    s_btnRecContando = 0U;
    Say("BOTON RECOVER PTB20\n");
    Recover();
}

/* ======================= Lectura de motores (A4) ======================= */
static void Decodificar(Motor *m, const uint8_t d[8]) {
    uint16_t crudoI = (uint16_t)d[2] | ((uint16_t)d[3] << 8U);
    uint16_t crudoV = (uint16_t)d[4] | ((uint16_t)d[5] << 8U);
    uint16_t crudoP = (uint16_t)d[6] | ((uint16_t)d[7] << 8U);
    float delta;

    m->iq = (float)((int16_t)crudoI) * 0.001F;
    m->rpm = (float)((int16_t)crudoV) * 0.01F;
    m->encNow = (float)crudoP * (360.0F / CUENTAS_VUELTA);
    if (!m->ref) return;

    delta = DeltaCircular(m->encNow, m->encPrev);
    if (AbsF(delta) > SALTO_MAX_DEG) {
        m->ref = 0U;
        m->state = EST_SALTO_ENCODER;
        m->err = EST_SALTO_ENCODER;
        return;
    }
    m->pos += delta * m->sign;
    m->encPrev = m->encNow;
}

/* Primera lectura: la posicion actual es GUARDADO (por eso se enciende en GUARDADO). */
static void TomarReferencia(Motor *m) {
    if (AbsF(m->rpm) > RPM_QUIETO_ARRANQUE) {
        m->state = EST_MOVIA_AL_ARRANCAR;
        m->err = EST_MOVIA_AL_ARRANCAR;
        return;
    }
    m->encPrev = m->encNow;
    m->pos = m->home;
    m->target = m->home;
    m->ref = 1U;
    m->state = EST_LISTO;
    m->err = 0U;
}

static void LeerMotor(Motor *m) {
    static const uint8_t A4[1] = { 0xA4U };
    uint8_t d[8] = { 0 };
    uint8_t k;

    for (k = 0U; k < A4_INTENTOS; k++) {
        if (CAN_Transaccion(m->id, A4, 1U, d, 8U, CAN_RX_A4_MS)) break;
        if (k + 1U < A4_INTENTOS) EsperarMs(A4_PAUSA_MS);
    }

    if (k < A4_INTENTOS) {
        RelojAvanzar();
        Decodificar(m, d);
        m->rxOK++;
        m->ultimoBuenoMs = s_ms;
        m->fallosSeguidos = 0U;
        if (s_bloqueado) {         /* RECOVER exige lecturas seguidas sin movimiento */
            if (AbsF(m->rpm) > RECOVER_RPM_MAX ||
                AbsF(m->pos - m->quietoPos) > RECOVER_DELTA_DEG) {
                m->quietoPos = m->pos;
                m->quietoDesdeMs = s_ms;
                m->quietoLecturas = 0U;
            } else if (m->quietoLecturas < RECOVER_LECTURAS_ESTABLES) {
                m->quietoLecturas++;
            }
        }
        if (!m->ref && m->err == 0U && !s_bloqueado) TomarReferencia(m);
        return;
    }

    m->fallosSeguidos++;
    if (m->fallosSeguidos >= FALLOS_CAN_MAX && m->err != EST_SIN_CAN) {
        m->ref = 0U;
        m->state = EST_SIN_CAN;
        m->err = EST_SIN_CAN;
        if (!s_bloqueado) PararYBloquear(CAUSA_SIN_CAN + m->id);
    }
}

/* Listo para empezar una trayectoria: reloj, sin bloqueo y los 4 motores sanos. */
static uint8_t ListoParaMover(void) {
    uint8_t i;

    if (!s_relojOk || s_bloqueado || s_trjActiva || s_estop || s_estopPedido) return 0U;
    for (i = 0U; i < 4U; i++) {
        const Motor *m = &s_m[i];
        if (!m->ref || m->err != 0U || m->state == EST_FRENADO ||
            m->fallosSeguidos >= FALLOS_CAN_MAX || m->rxOK == 0U ||
            s_ms - m->ultimoBuenoMs > DATO_FRESCO_MS)
            return 0U;
    }
    return 1U;
}

/* ======================= STATUS ======================= */
static void Status(void) {
    char txt[200];
    uint8_t i;
    uint32_t conError = 0U;

    for (i = 0U; i < 4U; i++) {
        const Motor *m = &s_m[i];
        if (m->err != 0U) conError++;
        (void)snprintf(txt, sizeof(txt),
                       "STAT M%u POS100=%ld OBJ100=%ld EST=%lu ERR=%lu REF=%lu RX=%lu "
                       "FCAN=%lu RPM100=%ld IQmA=%ld\n",
                       (unsigned)m->id, (long)(m->pos * 100.0F), (long)(m->target * 100.0F),
                       (unsigned long)m->state, (unsigned long)m->err, (unsigned long)m->ref,
                       (unsigned long)m->rxOK, (unsigned long)m->fallosSeguidos,
                       (long)(m->rpm * 100.0F), (long)(m->iq * 1000.0F));
        Say(txt);
    }
    (void)snprintf(txt, sizeof(txt),
                   "SYNC ACT=%u ERR=%lu BLOQ=%u RECOV=%u STOPMASK=%lu WHY=%lu ESTOP=%u "
                   "BOTON=%u UARTERR=%lu\n",
                   (unsigned)s_trjActiva, (unsigned long)conError, (unsigned)s_bloqueado,
                   (unsigned)s_bloqueado, (unsigned long)s_stopMask, (unsigned long)s_causa,
                   (unsigned)s_estop, (unsigned)EStop_Presionado(),
                   (unsigned long)(s_uartErrores + s_uartDesborde));
    Say(txt);
}

/* ======================= TRAYECTORIA ======================= */
static uint8_t TrajPuntoValido(const TrajPunto *p) {
    uint8_t j;

    for (j = 0U; j < 4U; j++) {
        if (p->q[j] < TRJ_LO[j] || p->q[j] > TRJ_HI[j] ||
            p->q[j] < s_m[j].lo || p->q[j] > s_m[j].hi)
            return 0U;
    }
    return 1U;
}

/* Pendiente en el nodo (Hermite monotono): 0 en extremos y cuando cambia el sentido. */
static float TrajPendiente(uint32_t nodo, uint32_t j) {
    float a, b, dt0, dt1;

    if (nodo == 0U || nodo + 1U >= s_trjEsperados) return 0.0F;
    dt0 = (float)(s_trj[nodo].ms - s_trj[nodo - 1U].ms) * 0.001F;
    dt1 = (float)(s_trj[nodo + 1U].ms - s_trj[nodo].ms) * 0.001F;
    if (dt0 <= 0.0F || dt1 <= 0.0F) return 0.0F;
    a = (s_trj[nodo].q[j] - s_trj[nodo - 1U].q[j]) / dt0;
    b = (s_trj[nodo + 1U].q[j] - s_trj[nodo].q[j]) / dt1;
    if (a * b <= 0.0F) return 0.0F;
    return a > 0.0F ? MinF(a, b) : -MinF(-a, -b);
}

/* Posicion q (deg) y velocidad v (deg/s) de la curva en el instante ms. */
static void TrajMuestra(uint32_t ms, float q[4], float v[4], uint32_t *tramo) {
    uint32_t i, j;
    float dt, u, u2, u3, h00, h10, h01, h11;

    if (ms >= s_trj[s_trjEsperados - 1U].ms) {
        *tramo = s_trjEsperados - 2U;
        for (j = 0U; j < 4U; j++) {
            q[j] = s_trj[s_trjEsperados - 1U].q[j];
            v[j] = 0.0F;
        }
        return;
    }
    for (i = 0U; i + 2U < s_trjEsperados && ms >= s_trj[i + 1U].ms; i++) {
    }
    *tramo = i;

    dt = (float)(s_trj[i + 1U].ms - s_trj[i].ms) * 0.001F;
    u = (float)(ms - s_trj[i].ms) / (float)(s_trj[i + 1U].ms - s_trj[i].ms);
    u2 = u * u;
    u3 = u2 * u;
    h00 = 2.0F * u3 - 3.0F * u2 + 1.0F;
    h10 = u3 - 2.0F * u2 + u;
    h01 = -2.0F * u3 + 3.0F * u2;
    h11 = u3 - u2;
    for (j = 0U; j < 4U; j++) {
        float q0 = s_trj[i].q[j];
        float q1 = s_trj[i + 1U].q[j];
        float m0 = TrajPendiente(i, j);
        float m1 = TrajPendiente(i + 1U, j);
        q[j] = h00 * q0 + h10 * dt * m0 + h01 * q1 + h11 * dt * m1;
        v[j] = ((6.0F * u2 - 6.0F * u) * q0 + (3.0F * u2 - 4.0F * u + 1.0F) * dt * m0 +
                (-6.0F * u2 + 6.0F * u) * q1 + (3.0F * u2 - 2.0F * u) * dt * m1) / dt;
    }
}

/* Toda la curva (21 muestras por tramo) dentro de limites y de la velocidad maxima. */
static uint8_t TrajValidar(void) {
    uint32_t i, j, k, tramo;
    float q[4], v[4];

    if (s_trjEsperados < 2U || s_trjRecibidos != s_trjEsperados) return 0U;
    if (s_trj[0].ms != 0U || s_trj[s_trjEsperados - 1U].ms > TRJ_MAX_MS) return 0U;
    for (i = 0U; i < s_trjEsperados; i++) {
        if (!TrajPuntoValido(&s_trj[i])) return 0U;
        if (i > 0U && s_trj[i].ms - s_trj[i - 1U].ms < TRJ_MIN_TRAMO_MS) return 0U;
    }
    for (i = 0U; i + 1U < s_trjEsperados; i++) {
        uint32_t a = s_trj[i].ms;
        uint32_t b = s_trj[i + 1U].ms;
        for (k = 0U; k <= 20U; k++) {
            TrajMuestra(a + (b - a) * k / 20U, q, v, &tramo);
            for (j = 0U; j < 4U; j++) {
                if (q[j] < TRJ_LO[j] - 0.0005F || q[j] > TRJ_HI[j] + 0.0005F ||
                    AbsF(v[j]) > TRJ_RPM_MAX * 6.0F * 0.98F)
                    return 0U;
            }
        }
    }
    return 1U;
}

static void TrajPararYBloquear(uint32_t causa, const char *texto) {
    EStop_Broadcast();
    PararYBloquear(causa);
    Say(texto);
}

static void TrajEstadisticas(void) {
    char txt[120];

    (void)snprintf(txt, sizeof(txt), "TRJ_STATS MS=%lu TICKS=%lu TICKMAX=%lu C1=%lu C1MAX=%lu\n",
                   (unsigned long)(s_ms - s_trjInicioMs), (unsigned long)s_trjTicks,
                   (unsigned long)s_trjTickMax, (unsigned long)s_trjC1,
                   (unsigned long)s_trjC1Max);
    Say(txt);
}

/* Un paso del control: se llama en cada vuelta del lazo mientras hay trayectoria. */
static void TrajTick(void) {
    uint32_t ahora, tramo, j;
    float q[4], v[4];

    if (!s_trjActiva) return;
    RelojAvanzar();
    ahora = s_ms;
    if (s_trjTicks > 0U && ahora - s_trjUltimoTick > s_trjTickMax)
        s_trjTickMax = ahora - s_trjUltimoTick;
    s_trjTicks++;
    s_trjUltimoTick = ahora;

    if (s_estop || s_estopPedido || s_bloqueado) {
        TrajLimpiar();
        return;
    }
    TrajMuestra(ahora - s_trjInicioMs, q, v, &tramo);

    /* --- SIM: solo reporta la curva, no manda nada por CAN --- */
    if (!s_trjReal) {
        if (ahora - s_trjUltimoReporteMs >= TRJ_SIM_REPORTE_MS) {
            char txt[140];
            s_trjUltimoReporteMs = ahora;
            (void)snprintf(txt, sizeof(txt), "TRJ_SIM TIME=%lu SEG=%lu Q100=%ld,%ld,%ld,%ld\n",
                           (unsigned long)(ahora - s_trjInicioMs), (unsigned long)tramo,
                           (long)(q[0] * 100.0F), (long)(q[1] * 100.0F),
                           (long)(q[2] * 100.0F), (long)(q[3] * 100.0F));
            Say(txt);
        }
        if (ahora - s_trjInicioMs >= s_trj[s_trjEsperados - 1U].ms) {
            TrajLimpiar();
            TrajEstadisticas();
            Say("TRJ_DONE_SIM_NO_CAN\n");
        }
        return;
    }

    /* --- REAL: vigilancia --- */
    if (ahora - s_trjHeartbeatMs > TRJ_HEARTBEAT_MS) {
        TrajPararYBloquear(CAUSA_TRJ_HEARTBEAT, "ERR TRJ WATCHDOG HOST; STOP LATCH\n");
        return;
    }
    for (j = 0U; j < 4U; j++) {
        const Motor *m = &s_m[j];
        if (!m->ref || m->err || m->fallosSeguidos ||
            ahora - m->ultimoBuenoMs > DATO_FRESCO_MS ||
            m->pos < m->lo - 0.20F || m->pos > m->hi + 0.20F ||
            m->pos < TRJ_LO[j] - 0.60F || m->pos > TRJ_HI[j] + 0.60F ||
            AbsF(m->rpm) > 1.5F * TRJ_RPM_MAX ||
            AbsF(q[j] - m->pos) > TRJ_ERR_MAX_DEG) {
            TrajPararYBloquear(CAUSA_TRJ_SEGUIMIENTO + j, "ERR TRJ ENCODER/TRACKING; STOP LATCH\n");
            return;
        }
    }

    /* --- REAL: velocidad = curva + Kp * error, con tope y rampa --- */
    if (ahora - s_trjUltimoC1Ms >= TRJ_C1_PERIODO_MS) {
        float dt = (float)(ahora - s_trjVelMs) * 0.001F;
        float maxDelta;

        s_trjUltimoC1Ms = ahora;
        if (s_trjC1 > 0U && ahora - s_trjVelMs > s_trjC1Max) s_trjC1Max = ahora - s_trjVelMs;
        s_trjC1++;
        dt = Limitar(dt, 0.001F, 0.25F);
        maxDelta = TRJ_ACEL_RPM_S * dt;

        for (j = 0U; j < 4U; j++) {
            Motor *m = &s_m[j];
            float vel = v[j] / 6.0F + TRJ_KP_POR_S * (q[j] - m->pos) / 6.0F;   /* rpm */
            vel = Limitar(vel, -TRJ_RPM_MAX, TRJ_RPM_MAX);
            vel = Limitar(vel, s_trjUltimaVel[j] - maxDelta, s_trjUltimaVel[j] + maxDelta);
            if (!C1_Enviar(m->id, vel * m->sign)) {
                TrajPararYBloquear(CAUSA_TRJ_C1 + j, "ERR TRJ CAN C1; STOP LATCH\n");
                return;
            }
            s_trjUltimaVel[j] = vel;
        }
        s_trjVelMs = ahora;
    }

    /* --- REAL: final (3 vueltas seguidas en el punto y quietos) --- */
    if (ahora - s_trjInicioMs >= s_trj[s_trjEsperados - 1U].ms) {
        uint8_t bien = 1U;

        for (j = 0U; j < 4U; j++) {
            if (AbsF(s_m[j].pos - q[j]) > TRJ_FIN_ERR_DEG || AbsF(s_m[j].rpm) > TRJ_FIN_RPM)
                bien = 0U;
        }
        s_trjFinEstable = bien ? s_trjFinEstable + 1U : 0U;
        if (s_trjFinEstable >= 3U) {
            for (j = 0U; j < 4U; j++) {
                if (!C1_Enviar(s_m[j].id, 0.0F)) {
                    TrajPararYBloquear(CAUSA_TRJ_ALTO_FINAL + j, "ERR TRJ CAN C1; STOP LATCH\n");
                    return;
                }
                s_m[j].target = s_m[j].pos;
                s_m[j].state = EST_EN_POSICION;
            }
            TrajLimpiar();
            TrajEstadisticas();
            Say("TRJ_DONE_REAL\n");
            return;
        }
        if (ahora - s_trjInicioMs > s_trj[s_trjEsperados - 1U].ms + TRJ_FIN_ESPERA_MS) {
            TrajPararYBloquear(CAUSA_TRJ_NO_LLEGO, "ERR TRJ FINAL NO ALCANZADO; STOP LATCH\n");
        }
    }
}

/* "123," -> 123 (y avanza el puntero) */
static uint8_t LeerU32(const char **pp, uint32_t *v, char sep) {
    char *fin;
    unsigned long n;

    if (**pp < '0' || **pp > '9') return 0U;
    n = strtoul(*pp, &fin, 10);
    if (fin == *pp || *fin != sep || n > 1000000UL) return 0U;
    *v = (uint32_t)n;
    *pp = (sep == '\0') ? fin : fin + 1;
    return 1U;
}

static uint8_t LeerFloat(const char **pp, float *v, char sep) {
    char *fin;
    float x = strtof(*pp, &fin);

    if (fin == *pp || *fin != sep || !(x >= -1000.0F && x <= 1000.0F)) return 0U;
    *v = x;
    *pp = (sep == '\0') ? fin : fin + 1;
    return 1U;
}

static void TrajOrden(const char *s) {
    uint32_t j;

    if (strcmp(s, "TRJ_MODE=SIM") == 0) {
        if (s_trjReal) {
            PararYBloquear(CAUSA_TRJ_A_SIM);
            Say("TRJ_MODE_SIM_STOP_LATCH\n");
        } else {
            s_trjRealPermitido = 0U;
            Say("TRJ_MODE_SIM_OK\n");
        }
        return;
    }

    if (strcmp(s, "TRJ_MODE=REAL") == 0) {
        if (s_trjActiva || !s_trjArmada || !ListoParaMover() || EStop_Presionado()) {
            Say("ERR TRJ_MODE_REAL NOT_READY\n");
            return;
        }
        for (j = 0U; j < 4U; j++) {
            if (AbsF(s_m[j].rpm) > TRJ_FIN_RPM || s_m[j].fallosSeguidos != 0U) {
                Say("ERR TRJ_MODE_REAL MOTOR_NOT_STOPPED\n");
                return;
            }
        }
        s_trjRealPermitido = 1U;
        Say("TRJ_MODE_REAL_BENCH_ARMED\n");
        return;
    }

    if (strncmp(s, "TRJ_BEGIN=", 10U) == 0) {
        char *fin;
        unsigned long n = strtoul(s + 10, &fin, 10);

        if (s_trjActiva || !ListoParaMover() || fin == s + 10 || *fin != '\0' ||
            n < 2UL || n > TRJ_MAX_PUNTOS) {
            Say("ERR TRJ_BEGIN BUSY/COUNT\n");
            return;
        }
        TrajLimpiar();
        s_trjEsperados = (uint32_t)n;
        Say("TRJ_BEGIN_OK\n");
        return;
    }

    if (strncmp(s, "TRJ_PT=", 7U) == 0) {
        const char *p = s + 7;
        uint32_t indice, ms;
        TrajPunto punto;

        if (s_trjActiva || s_trjArmada || !s_trjEsperados ||
            !LeerU32(&p, &indice, ',') || !LeerU32(&p, &ms, ',') ||
            indice != s_trjRecibidos || indice >= s_trjEsperados) {
            Say("ERR TRJ_PT ORDER/HEADER\n");
            return;
        }
        for (j = 0U; j < 4U; j++) {
            if (!LeerFloat(&p, &punto.q[j], j == 3U ? '\0' : ',')) {
                Say("ERR TRJ_PT FORMAT\n");
                return;
            }
        }
        punto.ms = ms;
        if (ms > TRJ_MAX_MS || !TrajPuntoValido(&punto) || (indice == 0U && ms != 0U) ||
            (indice > 0U && (ms <= s_trj[indice - 1U].ms ||
                             ms - s_trj[indice - 1U].ms < TRJ_MIN_TRAMO_MS))) {
            Say("ERR TRJ_PT LIMIT/TIME\n");
            return;
        }
        s_trj[indice] = punto;
        s_trjRecibidos++;
        Say("TRJ_PT_OK\n");
        return;
    }

    if (strcmp(s, "TRJ_ARM") == 0) {
        if (s_trjActiva || !ListoParaMover() || !TrajValidar()) {
            Say("ERR TRJ_ARM INVALID\n");
            return;
        }
        s_trjArmada = 1U;
        Say("TRJ_ARM_OK\n");
        return;
    }

    if (strcmp(s, "TRJ_START") == 0) {
        if (!s_trjArmada || s_trjActiva || !ListoParaMover() || EStop_Presionado()) {
            Say("ERR TRJ_START NOT_READY\n");
            return;
        }
        for (j = 0U; j < 4U; j++) {
            if (AbsF(s_trj[0].q[j] - s_m[j].pos) > TRJ_INICIO_ERR_DEG ||
                AbsF(s_m[j].rpm) > TRJ_FIN_RPM) {
                Say("ERR TRJ_START ENCODER MISMATCH\n");
                return;
            }
        }
        RelojAvanzar();
        s_trjActiva = 1U;
        s_trjReal = s_trjRealPermitido;
        s_trjArmada = 0U;
        s_trjInicioMs = s_ms;
        s_trjUltimoC1Ms = s_ms - TRJ_C1_PERIODO_MS;
        s_trjHeartbeatMs = s_ms;
        s_trjUltimoReporteMs = s_ms;
        s_trjFinEstable = 0U;
        s_trjVelMs = s_ms;
        s_trjTicks = 0U;
        s_trjUltimoTick = s_ms;
        s_trjTickMax = 0U;
        s_trjC1 = 0U;
        s_trjC1Max = 0U;
        for (j = 0U; j < 4U; j++) s_trjUltimaVel[j] = 0.0F;
        Say(s_trjReal ? "TRJ_STARTED_REAL_C1\n" : "TRJ_STARTED_SIM_NO_CAN\n");
        return;
    }

    if (strcmp(s, "TRJ_HB") == 0) {
        char txt[80];

        if (!s_trjActiva) {
            Say("ERR TRJ_HB IDLE\n");
            return;
        }
        s_trjHeartbeatMs = s_ms;
        (void)snprintf(txt, sizeof(txt), "TRJ_HB_OK P100=%ld,%ld,%ld,%ld\n",
                       (long)(s_m[0].pos * 100.0F), (long)(s_m[1].pos * 100.0F),
                       (long)(s_m[2].pos * 100.0F), (long)(s_m[3].pos * 100.0F));
        Say(txt);
        return;
    }

    if (strcmp(s, "TRJ_ABORT") == 0) {
        if (s_trjReal) {
            PararYBloquear(CAUSA_TRJ_ABORT);
            Say("TRJ_ABORT_STOP_LATCH\n");
        } else {
            TrajLimpiar();
            Say("TRJ_ABORTED_NO_MOTION\n");
        }
        return;
    }

    Say("ERR TRJ UNKNOWN\n");
}

/* ======================= UART ======================= */
/* Callback de recepcion (interrupcion LPUART6, configurado en Lpuart_Uart_Ip_Sa_PBcfg.c) */
void UART6_RxCallback(const uint8 HwInstance, const Lpuart_Uart_Ip_EventType Event,
                      const void *UserData) {
    uint8_t c;
    uint32_t sig, i;

    (void)UserData;
    if (HwInstance != UART_INST) return;
    if (Event == LPUART_UART_IP_EVENT_RX_FULL) {
        c = s_uartByte;
        if (c == (uint8_t)'\n') {
            if (s_rxLargo > 0U) {
                sig = (s_colaIn + 1U) % COLA_N;
                if (sig != s_colaOut) {
                    for (i = 0U; i < s_rxLargo; i++) s_rxCola[s_colaIn][i] = s_rxParcial[i];
                    s_rxCola[s_colaIn][s_rxLargo] = '\0';
                    s_colaIn = sig;
                } else {
                    s_uartDesborde++;
                }
            }
            s_rxLargo = 0U;
        } else if (c != (uint8_t)'\r') {
            if (s_rxLargo < LINEA_MAX - 1U) {
                s_rxParcial[s_rxLargo++] = (char)c;
            } else {
                s_rxLargo = 0U;
                s_uartDesborde++;
            }
        }
        Lpuart_Uart_Ip_SetRxBuffer(UART_INST, &s_uartByte, 1U);
    } else if (Event == LPUART_UART_IP_EVENT_ERROR) {
        s_uartErrores++;
    }
}

static uint8_t UART_Init(void) {
    Lpuart_Uart_Ip_Init(UART_INST, &Lpuart_Uart_Ip_xHwConfigPB_6);
    IntCtrl_Ip_Init(&IntCtrlConfig_0);
    return Lpuart_Uart_Ip_AsyncReceive(UART_INST, &s_uartByte, 1U) ==
           LPUART_UART_IP_STATUS_SUCCESS ? 1U : 0U;
}

static void Interpretar(const char *s) {
    if (strcmp(s, "PING") == 0) {
        Say("PONG\n");
    } else if (strcmp(s, "VERSION") == 0) {
        Say("VERSION TLALOC " TLALOC_VERSION "\n");
    } else if (strcmp(s, "STATUS") == 0) {
        Status();
    } else if (strncmp(s, "TRJ_", 4U) == 0) {
        TrajOrden(s);
    } else if (strncmp(s, "GRIP_", 5U) == 0) {
        Gripper_Orden(s, (s_estop || s_estopPedido) ? 0U : 1U);
    } else if (strcmp(s, "STOP") == 0) {
        PararYBloquear(CAUSA_STOP);
        Say("STOP SOLICITADO: ESPERAR 5 MUESTRAS; RECOVER MANUAL\n");
    } else if (strcmp(s, "RECOVER") == 0) {
        Recover();
    } else {
        Say("ERR ORDEN DESCONOCIDA (PING VERSION STATUS STOP RECOVER TRJ_* GRIP_*)\n");
    }
}

static void ProcesarUART(void) {
    char linea[LINEA_MAX];

    while (s_colaOut != s_colaIn) {
        (void)memcpy(linea, s_rxCola[s_colaOut], LINEA_MAX);
        linea[LINEA_MAX - 1U] = '\0';
        s_colaOut = (s_colaOut + 1U) % COLA_N;
        Interpretar(linea);
    }
}

/* ======================= MAIN ======================= */
int main(void) {
    uint8_t i;

    Clock_Ip_Init(&Clock_Ip_aClockConfig[0]);
    Siul2_Port_Ip_Init(NUM_PINES, CONFIG_PINES);
    EStop_Init();
    BtnRecover_Init();
    Siul2_Dio_Ip_WritePin(PTC_H_HALF, 5U, TRUE);   /* PTC21 y PTC20 en 1 (transceptor CAN) */
    Siul2_Dio_Ip_WritePin(PTC_H_HALF, 4U, TRUE);

    if (!CAN_Init() || !UART_Init()) {
        for (;;) {
        }       /* sin CAN o sin UART no hay nada seguro que hacer */
    }
    RelojInit();
    if (!s_relojOk)
        Say("ERR CLOCK DWT NO AVANZA; TODOS LOS MOVIMIENTOS BLOQUEADOS\n");
    (void)Gripper_Init(Say);
    Say("LISTO: BRAZO 4 MOTORES + GRIPPER; ARRANQUE DESDE GUARDADO\n");
    Say("TLALOC V" TLALOC_VERSION ": BRAZO TRJ + GRIPPER (PARO NC EN PTA17, RECOVER EN PTB20)\n");

    for (;;) {
        uint32_t pausaPoll = s_trjActiva ? TRJ_PAUSA_POLL_MS : PAUSA_POLL_MS;
        uint32_t pausaCiclo = s_trjActiva ? TRJ_PAUSA_CICLO_MS : PAUSA_CICLO_MS;

        RelojAvanzar();
        EStop_Servicio();
        BtnRecover_Servicio();
        ProcesarUART();
        for (i = 0U; i < 4U; i++) {
            LeerMotor(&s_m[i]);
            if (i < 3U) EsperarMs(pausaPoll);
        }
        RelojAvanzar();
        TrajTick();
        EStop_Servicio();
        BtnRecover_Servicio();
        ProcesarUART();
        EsperarMs(pausaCiclo);
    }
}
