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

#define CAN_INST INST_FLEXCAN_0
#define MB_TX 0U
#define MB_RX 1U
#define UART_INST 6U
#define LINE_MAX 96U
#define QUEUE_N 4U

#define CAN_TX_MS 200U
#define CAN_RX_MS 200U
#define A4_ATTEMPTS 3U
#define A4_RETRY_PAUSE_MS 6U
#define B2_ATTEMPTS 2U
#define B2_RETRY_PAUSE_MS 12U
#define SYNC_A4_FRESH_MS 1200U

#define RECOVER_MIN_STOP_MS 0U
#define RECOVER_STABLE_READS 25U
#define RECOVER_STABLE_WINDOW_MS 0U
#define RECOVER_FRESH_MS 800U
#define RECOVER_MAX_RPM 1.20F
#define RECOVER_POS_DELTA 0.65F

#define C1_STOP_ATTEMPTS 2U
#define C1_RETRY_PAUSE_MS 12U
#define MAX_CONSECUTIVE_FAIL 3U

#define CYCLE_PAUSE_MS 20U
#define START_SPACING_MS 40U

#define COUNTS_REV 16384.0F
#define POS_TOL 0.8F
#define STOP_RPM 2.0F
#define STABLE_READS 3U
#define MAX_ENCODER_STEP 180.0F
#define MAX_MOVE 220.0F
#define MAX_MOVE_CYCLES 400U
#define RECUP_ERR5_LECTURAS 5U

#define SYNC_MAX_RPM 2.0F
#define SYNC_VEL_MIN_RPM 2.0F
#define SYNC_VEL_MAX_RPM 4.0F
#define SYNC_M2_MAX_RPM 5.0F
#define SYNC_M3_MAX_RPM 4.0F
#define SYNC_M4_MAX_RPM 4.0F
#define INDIVIDUAL_RPM 3.0F

#define M1_CAN_ID 0x01U
#define M1_POLL_ENABLE 1U
#define M1_MOTION_ENABLE 1U
#define M1_HOME_DEG 0.0F
#define M1_ENCODER_SIGN (-1.0F)
#define M1_LIMIT_MIN_DEG (-200.0F)
#define M1_LIMIT_MAX_DEG (200.0F)
#define M1_MAX_STEP_DEG 180.0F
#define M1_INDIVIDUAL_RPM 3.0F
#define M1_SYNC_MAX_RPM 4.0F

#define SYNC_MIN_RPM 0.20F
#define SYNC_STOP_RPM 0.80F
#define SYNC_TIMEOUT_MS 90000U
#define SYNC_B2_C3_TX_MS CAN_TX_MS
#define SYNC_B2_C3_RX_MS 350U

#define ESTOP_MSCR 17U
#define ESTOP_PORT PTA_H_HALF
#define ESTOP_PIN 1U
#define ESTOP_NIVEL_ACTIVO 0U
#define ESTOP_LIBERAR_CICLOS 10U
#define ESTOP_BROADCAST_VECES 2U
#define ESTOP_CAUSA 200U
#define CAN_BROADCAST_ID 0x00U

#define TRAJ_ENABLE_CAN_VELOCITY 1U
#define TRAJ_MAX_POINTS 64U
#define TRAJ_MAX_DURATION_MS 60000U
#define TRAJ_MIN_SEGMENT_MS 150U
#define TRAJ_CAN_PERIOD_MS 30U
#define TRAJ_HEARTBEAT_MS 1200U
#define TRAJ_TRACK_MAX_ERR_DEG 2.50F
#define TRAJ_START_MAX_ERR_DEG 0.75F
#define TRAJ_FINISH_ERR_DEG 0.80F
#define TRAJ_FINISH_RPM 0.80F
#define TRAJ_END_SETTLE_MS 2500U
#define TRAJ_KP_PER_S 3.0F
#define TRAJ_SPEED_LIMIT_RPM 4.0F
#define TRAJ_SIM_REPORT_PERIOD_MS 500U
#define TRAJ_ACCEL_LIMIT_RPM_S 3.0F
/* V2.3: con una trayectoria activa el lazo principal casi no espera,
   para mandar la velocidad C1 cada ~30-60 ms (antes ~130 ms). */
#define TRAJ_LOOP_POLL_PAUSE_MS 2U
#define TRAJ_LOOP_CYCLE_PAUSE_MS 5U
#define TLALOC_VERSION "2.3"

/*
 * TLALOC V2.3 - RELOJ DWT CORTEX-M7
 *
 * Cambios V2.3 (sobre V2.2, solo trayectorias TRJ):
 *  - Lazo mas rapido con TRJ activa (C1 cada ~30-60 ms en vez de ~130 ms).
 *  - Tope TRJ 4 RPM (24 deg/s), rampa 3 RPM/s, Kp 3/s.
 *  - TRJ_HB_OK devuelve las 4 posiciones (P100=...).
 *  - TRJ_STATS al terminar (periodo real del control).
 *  - Comando VERSION.
 *  Paros, RECOVER, SYNC4 y limites de seguimiento: SIN CAMBIOS.
 *
 * VERIFICAR CORE_CLK EN CLOCKS CONFIGURATION.
 * Cambiar si tu configuracion NO es 160 MHz.
 * No requiere agregar pines ni configurar STM/LPIT.
 *
 * El contador DWT de 32 bits debe consultarse
 * al menos una vez antes de su vuelta completa.
 */
#define TLALOC_CORE_HZ 160000000UL
#define TLALOC_CYCLES_PER_MS (TLALOC_CORE_HZ / 1000UL)

#define TLALOC_DEMCR_REG \
    (*(volatile uint32_t *)0xE000EDFCUL)
#define TLALOC_DWT_CTRL_REG \
    (*(volatile uint32_t *)0xE0001000UL)
#define TLALOC_DWT_CYCCNT_REG \
    (*(volatile uint32_t *)0xE0001004UL)
#define TLALOC_DWT_LAR_REG \
    (*(volatile uint32_t *)0xE0001FB0UL)

#define NUM_PINES \
    NUM_OF_CONFIGURED_PINS_PortContainer_0_BOARD_InitPeripherals
#define CONFIG_PINES \
    g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals

typedef struct {
    uint8_t id;
    float home;
    float sign;
    float lo;
    float hi;

    volatile float target;
    volatile float pos;
    volatile float encoderPrev;
    volatile float encoderNow;
    volatile float lastTarget;

    volatile float rpm;
    volatile float iq;
    volatile float jumpLast;
    volatile float jumpFault;

    volatile uint32_t encoderRaw;
    volatile uint32_t ref;
    volatile uint32_t state;
    volatile uint32_t err;
    volatile uint32_t rxOK;

    volatile uint32_t failsTotal;
    volatile uint32_t failsConsecutive;
    volatile uint32_t lastCANFail;
    volatile uint32_t retries;

    volatile uint32_t movements;
    volatile uint32_t moveCycles;
    volatile uint32_t stable;
    volatile uint32_t recuperaciones5;

    volatile uint32_t lastGoodMs;
    volatile uint32_t stopStable;
    volatile float stopPrevPos;
    volatile float stopAnchorPos;
    volatile uint32_t stopAnchorMs;
} Motor;

volatile Motor g_m1 = {
    .id = M1_CAN_ID,
    .home = M1_HOME_DEG,
    .sign = M1_ENCODER_SIGN,
    .lo = M1_LIMIT_MIN_DEG,
    .hi = M1_LIMIT_MAX_DEG,
    .target = M1_HOME_DEG,
    .pos = M1_HOME_DEG,
    .lastTarget = M1_HOME_DEG,
    .state = 9U,
    .ref = 0U
};

volatile Motor g_m2 = {
    .id = 2U,
    .home = -107.41F,
    .sign = -1.0F,
    .lo = -108.4F,
    .hi = 105.65F,
    .target = 0.0F,
    .pos = 0.0F,
    .lastTarget = -99999.0F
};

volatile Motor g_m3 = {
    .id = 3U,
    .home = 152.47F,
    .sign = 1.0F,
    .lo = -157.24F,
    .hi = 157.24F,
    .target = 0.0F,
    .pos = 0.0F,
    .lastTarget = -99999.0F
};

volatile Motor g_m4 = {
    .id = 4U,
    .home = -126.565F,
    .sign = -1.0F,
    .lo = -127.6F,
    .hi = 125.0F,
    .target = 0.0F,
    .pos = 0.0F,
    .lastTarget = -99999.0F
};

volatile uint32_t g_fase = 0U;
volatile uint32_t g_canTX = 0U;
volatile uint32_t g_canRX = 0U;
volatile uint32_t g_canFailReason = 0U;

volatile uint32_t g_syncActive = 0U;
volatile uint32_t g_syncBlocked = 0U;
volatile uint32_t g_syncSent = 0U;
volatile uint32_t g_syncError = 0U;

volatile uint32_t g_uartLines = 0U;
volatile uint32_t g_uartErrors = 0U;
volatile uint32_t g_uartOverflow = 0U;
volatile uint32_t g_uartInit = 99U;

volatile uint32_t g_c3SyncActive = 0U;
volatile uint32_t g_c3SyncError = 0U;
volatile uint32_t g_c3SyncDoneMs = 0U;
volatile uint32_t g_c3SyncSpreadMs = 0U;

volatile float g_syncRpm = SYNC_MAX_RPM;

volatile uint32_t g_bcFailReason = 0U;
volatile uint32_t g_b2Retries = 0U;
volatile uint32_t g_b2Fails = 0U;
volatile uint32_t g_b2LastReason = 0U;

volatile uint32_t g_recoveryPending = 0U;
volatile uint32_t g_stopAckMask = 0U;
volatile uint32_t g_abortCause = 0U;
volatile uint32_t g_stopLastBC = 0U;

static uint32_t s_stopStartedMs = 0U;

volatile uint32_t g_estop = 0U;
volatile uint32_t g_estopPedido = 0U;
volatile uint32_t g_estopEventos = 0U;

static uint32_t s_estopLibre = 0U;
static uint8_t s_estopAvisoLibre = 0U;

static float groupTarget[3];

static uint32_t s_ms = 0U;
static uint32_t s_clockCounter = 0U;
static uint32_t s_clockRem = 0U;
static uint8_t s_clockReady = 0U;
static uint32_t s_c3Started = 0U;

static uint8_t s_c3Mask = 0U;
static uint8_t s_c3FourMode = 0U;
static uint32_t s_c3Arrivals[4] = {
    0U, 0U, 0U, 0U
};

static Flexcan_Ip_MsgBuffType canRx;
static uint8_t uartByte = 0U;
static char rxPart[LINE_MAX];
static char rxQueue[QUEUE_N][LINE_MAX];

typedef struct {
    uint32_t ms;
    float q[4];
} TrajPoint;

static TrajPoint s_trajPoints[TRAJ_MAX_POINTS];
static uint32_t s_trajExpected = 0U;
static uint32_t s_trajReceived = 0U;
static uint32_t s_trajArmed = 0U;
static uint32_t s_trajActive = 0U;
static uint32_t s_trajStarted = 0U;
static uint32_t s_trajLastCmd = 0U;
static uint32_t s_trajLastReport = 0U;
static uint32_t s_trajHeartbeat = 0U;
static uint32_t s_trajDoneStable = 0U;
static uint32_t s_trajLastSegment = 0U;

static uint8_t s_trajRealEnabled = 0U;
static uint8_t s_trajActiveReal = 0U;
static float s_trajLastSpeed[4] = {
    0.0F, 0.0F, 0.0F, 0.0F
};
static uint32_t s_trajSpeedMs = 0U;
static uint32_t s_trajTicks = 0U;
static uint32_t s_trajLastTick = 0U;
static uint32_t s_trajTickMaxGap = 0U;
static uint32_t s_trajCmds = 0U;
static uint32_t s_trajCmdMaxGap = 0U;

static const float s_trajROSLo[4] = {
    -200.0F, -107.41F, -157.24F, -126.565F
};
static const float s_trajROSHi[4] = {
    200.0F, 105.65F, 152.10F, 125.0F
};

static volatile uint32_t rxCount = 0U;
static volatile uint32_t queueHead = 0U;
static volatile uint32_t queueTail = 0U;

static float MinF(float a, float b) {
    return a < b ? a : b;
}

static float AbsF(float v) {
    return v < 0.0F ? -v : v;
}

static float WrapDelta(float a, float b) {
    float d = a - b;
    if (d > 180.0F) d -= 360.0F;
    else if (d < -180.0F) d += 360.0F;
    return d;
}

static int32_t ToCounts(float deg) {
    float n = deg * (COUNTS_REV / 360.0F);
    return n >= 0.0F
        ? (int32_t)(n + 0.5F)
        : (int32_t)(n - 0.5F);
}

/* ============================================================
   NUEVO RELOJ DWT
   ============================================================ */

static void ClockInit(void) {
    volatile uint32_t i;
    uint32_t first;

    TLALOC_DEMCR_REG |= (1UL << 24);
    TLALOC_DWT_LAR_REG = 0xC5ACCE55UL;
    TLALOC_DWT_CYCCNT_REG = 0U;
    TLALOC_DWT_CTRL_REG |= 1UL;

    first = TLALOC_DWT_CYCCNT_REG;

    for (i = 0U; i < 1000U; i++) {
        __asm volatile("nop");
    }

    s_clockCounter = TLALOC_DWT_CYCCNT_REG;
    s_clockRem = 0U;
    s_ms = 0U;

    s_clockReady = (
        (TLALOC_DWT_CTRL_REG & 1UL) != 0UL &&
        (TLALOC_DWT_CTRL_REG & (1UL << 25)) == 0UL &&
        s_clockCounter != first &&
        TLALOC_CYCLES_PER_MS != 0UL
    ) ? 1U : 0U;
}

static void ClockAdvance(void) {
    uint32_t now;
    uint32_t delta;
    uint64_t total;

    if (!s_clockReady) return;

    now = TLALOC_DWT_CYCCNT_REG;
    delta = now - s_clockCounter;
    s_clockCounter = now;

    total = (uint64_t)s_clockRem + (uint64_t)delta;
    s_ms += (uint32_t)(
        total / (uint64_t)TLALOC_CYCLES_PER_MS
    );
    s_clockRem = (uint32_t)(
        total % (uint64_t)TLALOC_CYCLES_PER_MS
    );
}

/* ============================================================
   PARO DE EMERGENCIA
   ============================================================ */

static void EStop_Init(void) {
    IP_SIUL2->MSCR[ESTOP_MSCR] =
        SIUL2_MSCR_IBE_MASK |
        SIUL2_MSCR_PUE_MASK |
        SIUL2_MSCR_PUS_MASK;
}

static uint8_t EStop_Presionado(void) {
    uint8_t a = (uint8_t)Siul2_Dio_Ip_ReadPin(
        ESTOP_PORT, ESTOP_PIN
    );
    uint8_t b = (uint8_t)Siul2_Dio_Ip_ReadPin(
        ESTOP_PORT, ESTOP_PIN
    );
    return (
        a == ESTOP_NIVEL_ACTIVO &&
        b == ESTOP_NIVEL_ACTIVO
    ) ? 1U : 0U;
}

static void EStop_Broadcast(void) {
    static const uint8_t p[5] = {
        0xC1U, 0U, 0U, 0U, 0U
    };
    Flexcan_Ip_DataInfoType tx = {0};
    uint8_t k;

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = 5U;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;

    for (k = 0U; k < ESTOP_BROADCAST_VECES; k++) {
        (void)FlexCAN_Ip_AbortTransfer(
            CAN_INST, MB_TX
        );
        (void)FlexCAN_Ip_SendBlocking(
            CAN_INST, MB_TX, &tx,
            CAN_BROADCAST_ID, p, CAN_TX_MS
        );
    }
}

static uint8_t EStop_Detectar(void) {
    if (g_estop || g_estopPedido) return 0U;
    if (!EStop_Presionado()) return 0U;

    g_estopPedido = 1U;
    EStop_Broadcast();
    return 1U;
}

static void WaitMs(uint32_t ms) {
    uint32_t n = OsIf_MicrosToTicks(
        ms * 1000U, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );
    uint32_t t = OsIf_GetCounter(
        FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );
    uint32_t sum = 0U;

    while (sum < n) {
        (void)EStop_Detectar();
        sum += OsIf_GetElapsed(
            &t, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
        );
    }
}

static void Say(const char *s) {
    (void)Lpuart_Uart_Ip_SyncSend(
        UART_INST, (const uint8_t *)s,
        (uint32_t)strlen(s), 1000000U
    );
}

/* ============================================================
   FLEXCAN
   ============================================================ */

static uint8_t CAN_Init(void) {
    Flexcan_Ip_DataInfoType info = {0};
    Flexcan_Ip_StatusType st;

    Clock_Ip_Init(&Clock_Ip_aClockConfig[0]);
    Siul2_Port_Ip_Init(NUM_PINES, CONFIG_PINES);
    EStop_Init();

    Siul2_Dio_Ip_WritePin(PTC_H_HALF, 5U, TRUE);
    Siul2_Dio_Ip_WritePin(PTC_H_HALF, 4U, TRUE);

    st = FlexCAN_Ip_Init(
        CAN_INST, &FlexCAN_State0, &FlexCAN_Config0
    );
    g_canTX = (uint32_t)st;
    if (st != FLEXCAN_STATUS_SUCCESS) return 0U;

    st = FlexCAN_Ip_SetStartMode(CAN_INST);
    g_canTX = (uint32_t)st;
    if (st != FLEXCAN_STATUS_SUCCESS) return 0U;

    (void)FlexCAN_Ip_SetRxIndividualMask(
        CAN_INST, MB_RX, 0x000U
    );

    info.msg_id_type = FLEXCAN_MSG_ID_STD;
    info.data_length = 8U;
    info.is_polling = TRUE;
    info.is_remote = FALSE;

    st = FlexCAN_Ip_ConfigRxMb(
        CAN_INST, MB_RX, &info, 0x000U
    );
    g_canRX = (uint32_t)st;

    return st == FLEXCAN_STATUS_SUCCESS ? 1U : 0U;
}

static uint8_t CAN_Query(
    uint8_t id, uint8_t command, uint8_t resp[8]
) {
    uint8_t data[1] = {command};
    Flexcan_Ip_DataInfoType tx = {0};
    Flexcan_Ip_DataInfoType ri = {0};
    Flexcan_Ip_StatusType st;

    uint32_t ticks;
    uint32_t start;
    uint32_t elapsed = 0U;
    uint32_t i;

    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_TX);

    ri.msg_id_type = FLEXCAN_MSG_ID_STD;
    ri.data_length = 8U;
    ri.is_polling = TRUE;
    ri.is_remote = FALSE;

    st = FlexCAN_Ip_ConfigRxMb(
        CAN_INST, MB_RX, &ri, id
    );
    if (st != FLEXCAN_STATUS_SUCCESS) {
        g_canFailReason = 1U;
        return 0U;
    }

    st = FlexCAN_Ip_Receive(
        CAN_INST, MB_RX, &canRx, TRUE
    );
    if (st != FLEXCAN_STATUS_SUCCESS) {
        g_canFailReason = 2U;
        return 0U;
    }

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = 1U;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;

    st = FlexCAN_Ip_SendBlocking(
        CAN_INST, MB_TX, &tx, id, data, CAN_TX_MS
    );
    g_canTX = (uint32_t)st;

    if (st != FLEXCAN_STATUS_SUCCESS) {
        (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
        g_canFailReason = 3U;
        return 0U;
    }

    ticks = OsIf_MicrosToTicks(
        CAN_RX_MS * 1000U,
        FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );
    start = OsIf_GetCounter(
        FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );

    while (elapsed < ticks) {
        (void)EStop_Detectar();
        FlexCAN_Ip_MainFunctionRead(CAN_INST, MB_RX);

        st = FlexCAN_Ip_GetTransferStatus(
            CAN_INST, MB_RX
        );
        g_canRX = (uint32_t)st;

        if (st == FLEXCAN_STATUS_SUCCESS) {
            if (
                canRx.msgId == id &&
                canRx.dataLen == 8U &&
                canRx.data[0] == command
            ) {
                for (i = 0U; i < 8U; i++) {
                    resp[i] = canRx.data[i];
                }
                g_canFailReason = 0U;
                return 1U;
            }

            (void)FlexCAN_Ip_Receive(
                CAN_INST, MB_RX, &canRx, TRUE
            );
        }

        elapsed += OsIf_GetElapsed(
            &start, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
        );
    }

    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    g_canFailReason = 4U;
    return 0U;
}

static uint8_t TargetValid(
    const volatile Motor *m, float target
);

static uint8_t CAN_ExchangeBC(
    uint8_t id, const uint8_t *payload,
    uint8_t len, uint8_t *reply,
    uint8_t expected
) {
    Flexcan_Ip_DataInfoType tx = {0};
    Flexcan_Ip_DataInfoType ri = {0};
    Flexcan_Ip_StatusType st;

    uint32_t ticks;
    uint32_t start;
    uint32_t elapsed = 0U;
    uint8_t i;
    uint8_t sawMismatch = 0U;

    g_bcFailReason = 0U;
    (void)EStop_Detectar();

    if (
        g_estop || g_estopPedido ||
        g_recoveryPending || g_syncBlocked
    ) {
        uint8_t zeroC1 = (
            len == 5U &&
            payload[0] == 0xC1U &&
            payload[1] == 0U &&
            payload[2] == 0U &&
            payload[3] == 0U &&
            payload[4] == 0U
        );

        if (!zeroC1) {
            g_bcFailReason = 6U;
            return 0U;
        }
    }

    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_TX);

    ri.msg_id_type = FLEXCAN_MSG_ID_STD;
    ri.data_length = 8U;
    ri.is_polling = TRUE;
    ri.is_remote = FALSE;

    st = FlexCAN_Ip_ConfigRxMb(
        CAN_INST, MB_RX, &ri, id
    );
    if (st != FLEXCAN_STATUS_SUCCESS) {
        g_bcFailReason = 1U;
        return 0U;
    }

    st = FlexCAN_Ip_Receive(
        CAN_INST, MB_RX, &canRx, TRUE
    );
    if (st != FLEXCAN_STATUS_SUCCESS) {
        g_bcFailReason = 2U;
        return 0U;
    }

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = len;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;

    st = FlexCAN_Ip_SendBlocking(
        CAN_INST, MB_TX, &tx,
        id, payload, SYNC_B2_C3_TX_MS
    );
    g_canTX = (uint32_t)st;

    if (st != FLEXCAN_STATUS_SUCCESS) {
        (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
        g_bcFailReason = 3U;
        return 0U;
    }

    ticks = OsIf_MicrosToTicks(
        SYNC_B2_C3_RX_MS * 1000U,
        FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );
    start = OsIf_GetCounter(
        FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
    );

    while (elapsed < ticks) {
        Flexcan_Ip_StatusType rs;

        (void)EStop_Detectar();
        FlexCAN_Ip_MainFunctionRead(CAN_INST, MB_RX);

        rs = FlexCAN_Ip_GetTransferStatus(
            CAN_INST, MB_RX
        );
        g_canRX = (uint32_t)rs;

        if (rs == FLEXCAN_STATUS_SUCCESS) {
            if (
                canRx.msgId == id &&
                canRx.dataLen == expected &&
                canRx.data[0] == payload[0]
            ) {
                for (i = 0U; i < expected; i++) {
                    reply[i] = canRx.data[i];
                }
                g_bcFailReason = 0U;
                return 1U;
            }

            sawMismatch = 1U;
            (void)FlexCAN_Ip_Receive(
                CAN_INST, MB_RX, &canRx, TRUE
            );
        }

        elapsed += OsIf_GetElapsed(
            &start, FLEXCAN_IP_SERVICE_TIMEOUT_TYPE
        );
    }

    (void)FlexCAN_Ip_AbortTransfer(CAN_INST, MB_RX);
    g_bcFailReason = sawMismatch ? 5U : 4U;
    return 0U;
}

static uint8_t B2_SetPositionLimit(
    uint8_t id, float rpm
) {
    uint32_t v;
    uint8_t p[5];
    uint8_t r[8] = {0};
    uint8_t i, attempt, matched;
    char msg[112];

    if (rpm < SYNC_MIN_RPM || rpm > 100.0F)
        return 0U;

    v = (uint32_t)(rpm * 100.0F + 0.5F);

    p[0] = 0xB2U;
    p[1] = (uint8_t)v;
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)(v >> 16);
    p[4] = (uint8_t)(v >> 24);

    for (attempt = 0U; attempt < B2_ATTEMPTS; attempt++) {
        matched = CAN_ExchangeBC(id, p, 5U, r, 5U);

        if (matched) {
            for (i = 1U; i < 5U; i++) {
                if (r[i] != p[i]) {
                    matched = 0U;
                    g_bcFailReason = 5U;
                    break;
                }
            }
        }

        if (matched) {
            if (attempt != 0U) {
                (void)snprintf(
                    msg, sizeof(msg),
                    "CAN B2 M%u RECUPERADO EN INTENTO %u\n",
                    (unsigned)id,
                    (unsigned)(attempt + 1U)
                );
                Say(msg);
            }
            return 1U;
        }

        g_b2LastReason = g_bcFailReason;
        if (attempt + 1U < B2_ATTEMPTS) {
            g_b2Retries++;
            WaitMs(B2_RETRY_PAUSE_MS);
        }
    }

    g_b2Fails++;
    (void)snprintf(
        msg, sizeof(msg),
        "ERR B2 M%u SIN ACK/RESPUESTA "
        "LAST=%lu INTENTOS=%u\n",
        (unsigned)id,
        (unsigned long)g_b2LastReason,
        (unsigned)B2_ATTEMPTS
    );
    Say(msg);
    return 0U;
}

static uint8_t C3_MoveRelative(
    uint8_t id, int32_t counts
) {
    uint32_t bits = (uint32_t)counts;
    uint8_t p[5] = {
        0xC3U,
        (uint8_t)bits,
        (uint8_t)(bits >> 8),
        (uint8_t)(bits >> 16),
        (uint8_t)(bits >> 24)
    };
    uint8_t r[8] = {0};
    return CAN_ExchangeBC(id, p, 5U, r, 7U);
}

static uint8_t C1_Stop(uint8_t id) {
    uint8_t p[5] = {0xC1U, 0U, 0U, 0U, 0U};
    uint8_t r[8] = {0};
    return CAN_ExchangeBC(id, p, 5U, r, 5U);
}

static uint8_t C1_StopChecked(uint8_t id) {
    uint8_t k;

    for (k = 0U; k < C1_STOP_ATTEMPTS; k++) {
        if (C1_Stop(id)) return 1U;
        g_stopLastBC = g_bcFailReason;
        if (k + 1U < C1_STOP_ATTEMPTS)
            WaitMs(C1_RETRY_PAUSE_MS);
    }

    return 0U;
}

/* ============================================================
   RECOVER
   ============================================================ */

static uint32_t RecoveryMotorReasons(
    const volatile Motor *m
) {
    uint32_t why = 0U;

    if (!m->ref) why |= 1U;

    if (
        m->err != 0U &&
        m->err != 4U &&
        m->err != 5U
    ) why |= 2U;

    if ((s_ms - m->lastGoodMs) > RECOVER_FRESH_MS)
        why |= 4U;

    if (m->failsConsecutive >= 2U) why |= 8U;
    if (m->stopStable < RECOVER_STABLE_READS)
        why |= 16U;

    if (
        (s_ms - m->stopAnchorMs) <
        RECOVER_STABLE_WINDOW_MS
    ) why |= 32U;

    if (AbsF(m->rpm) > RECOVER_MAX_RPM)
        why |= 64U;

    if (
        AbsF(m->pos - m->stopAnchorPos) >
        RECOVER_POS_DELTA
    ) why |= 128U;

    if (m->pos < m->lo || m->pos > m->hi)
        why |= 256U;

    if (m->rxOK == 0U) why |= 512U;
    return why;
}

static uint8_t MotorsFreshAndStopped(void) {
    volatile Motor *m[4] = {
        &g_m1, &g_m2, &g_m3, &g_m4
    };
    uint8_t i;

    if (
        (s_ms - s_stopStartedMs) <
        RECOVER_MIN_STOP_MS
    ) return 0U;

    if (g_stopAckMask != 0x0FU) return 0U;

    for (i = 0U; i < 4U; i++) {
        if (RecoveryMotorReasons(m[i]) != 0U)
            return 0U;
    }

    return 1U;
}

static void PrintRecoveryDiagnostics(void) {
    volatile Motor *m[4] = {
        &g_m1, &g_m2, &g_m3, &g_m4
    };
    uint8_t i;
    char line[154];

    (void)snprintf(
        line, sizeof(line),
        "ERR RECOVER NO_SEGURO MASK=%lu "
        "STOP_AGE_MS=%lu; RECOVCHK SIGUE\n",
        (unsigned long)g_stopAckMask,
        (unsigned long)(s_ms - s_stopStartedMs)
    );
    Say(line);

    for (i = 0U; i < 4U; i++) {
        (void)snprintf(
            line, sizeof(line),
            "RECOVCHK M%u R=%lu REF=%lu ERR=%lu "
            "FCAN=%lu RPM100=%ld S=%lu "
            "WIN_MS=%lu DP100=%ld A4AGE=%lu\n",
            (unsigned)m[i]->id,
            (unsigned long)RecoveryMotorReasons(m[i]),
            (unsigned long)m[i]->ref,
            (unsigned long)m[i]->err,
            (unsigned long)m[i]->failsConsecutive,
            (long)(m[i]->rpm * 100.0F),
            (unsigned long)m[i]->stopStable,
            (unsigned long)(s_ms - m[i]->stopAnchorMs),
            (long)(
                (m[i]->pos - m[i]->stopAnchorPos) * 100.0F
            ),
            (unsigned long)(s_ms - m[i]->lastGoodMs)
        );
        Say(line);
    }
}

static void StopAllAndLatch(uint32_t cause) {
    volatile Motor *m[4] = {
        &g_m1, &g_m2, &g_m3, &g_m4
    };
    uint8_t i;
    uint8_t mask = 0U;
    char line[120];

    s_trajActive = 0U;
    s_trajArmed = 0U;
    s_trajExpected = 0U;
    s_trajReceived = 0U;
    s_trajRealEnabled = 0U;
    s_trajActiveReal = 0U;

    g_syncActive = 0U;
    g_syncSent = 0U;
    g_c3SyncActive = 0U;
    g_syncBlocked = 1U;
    g_recoveryPending = 1U;
    g_abortCause = cause;
    g_stopAckMask = 0U;

    s_stopStartedMs = s_ms;

    for (i = 0U; i < 4U; i++) {
        m[i]->stopStable = 0U;
        m[i]->stopPrevPos = m[i]->pos;
        m[i]->stopAnchorPos = m[i]->pos;
        m[i]->stopAnchorMs = s_ms;
        m[i]->stable = 0U;
        m[i]->moveCycles = 0U;

        if (m[i]->err == 0U)
            m[i]->state = 10U;
    }

    for (i = 0U; i < 4U; i++) {
        if (C1_StopChecked(m[i]->id))
            mask |= (uint8_t)(1U << i);
    }

    g_stopAckMask = mask;

    (void)snprintf(
        line, sizeof(line),
        "STOP LATCH CAUSE=%lu ACKMASK=%u "
        "(15=4 ACK) RECOVER=PENDIENTE\n",
        (unsigned long)cause,
        (unsigned)mask
    );
    Say(line);

    if (mask != 0x0FU) {
        Say(
            "ALERTA STOP SIN ACK COMPLETO; "
            "REENVIAR STOP Y VERIFICAR FISICAMENTE\n"
        );
    }
}

static void EStop_Servicio(void) {
    char line[150];

    if (!g_estop) {
        (void)EStop_Detectar();

        if (g_estopPedido) {
            StopAllAndLatch(ESTOP_CAUSA);
            g_estop = 1U;
            g_estopPedido = 0U;
            g_estopEventos++;
            s_estopLibre = 0U;
            s_estopAvisoLibre = 0U;

            (void)snprintf(
                line, sizeof(line),
                "ALERTA PARO DE EMERGENCIA PTA17; "
                "MOTORES FRENADOS CON ENERGIA; "
                "SOLTAR BOTON Y RECOVER EVENTOS=%lu\n",
                (unsigned long)g_estopEventos
            );
            Say(line);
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
        Say(
            "PARO LIBERADO: BOTON SUELTO; "
            "USAR RECOVER\n"
        );
    }
}

/* ============================================================
   SINCRONIZACION ORIGINAL
   ============================================================ */

static void C3_SyncAbort(uint32_t why) {
    uint8_t hadC3 = s_c3Mask != 0U;
    g_c3SyncActive = 0U;
    g_c3SyncError = why;

    if (!hadC3) {
        Say(
            s_c3FourMode
            ? "ERR SYNC4 B2 SIN_MOVIMIENTO; REVISAR STATUS\n"
            : "ERR SYNC3 B2 SIN_MOVIMIENTO; REVISAR STATUS\n"
        );
        return;
    }

    StopAllAndLatch(why);
    Say(
        s_c3FourMode
        ? "ALERTA SYNC4 ABORTADO; STOP ENVIADO; "
          "REQUIERE RECOVER\n"
        : "ALERTA SYNC3 ABORTADO; STOP ENVIADO; "
          "REQUIERE RECOVER\n"
    );
}

static uint8_t GlobalReady(void) {
    volatile Motor *m[4] = {
        &g_m1, &g_m2, &g_m3, &g_m4
    };
    uint8_t i;

    if (
        !s_clockReady ||
        g_syncBlocked ||
        s_trajActive ||
        g_recoveryPending ||
        g_syncActive ||
        g_c3SyncActive ||
        g_estop ||
        g_estopPedido
    ) return 0U;

    for (i = 0U; i < 4U; i++) {
        if (
            !m[i]->ref ||
            m[i]->err != 0U ||
            m[i]->state == 1U ||
            m[i]->state == 10U ||
            m[i]->target != m[i]->lastTarget ||
            m[i]->failsConsecutive >= MAX_CONSECUTIVE_FAIL ||
            m[i]->rxOK == 0U ||
            (s_ms - m[i]->lastGoodMs) > SYNC_A4_FRESH_MS
        ) return 0U;
    }

    return 1U;
}

static uint8_t C3_StartSync(
    float a, float b, float c
) {
    volatile Motor *motors[3] = {
        &g_m2, &g_m3, &g_m4
    };
    float targets[3] = {a, b, c};
    float dist[3];
    float rpm[3];
    float rpmCap[3] = {
        SYNC_M2_MAX_RPM,
        SYNC_M3_MAX_RPM,
        SYNC_M4_MAX_RPM
    };

    float biggest = 0.0F;
    float cap = g_syncRpm;
    uint8_t i;
    char line[110];

    if (!GlobalReady()) {
        Say("ERR SYNC3 PREFLIGHT GLOBAL; STATUS\n");
        return 0U;
    }

    for (i = 0U; i < 3U; i++) {
        volatile Motor *m = motors[i];

        if (
            !TargetValid(m, targets[i]) ||
            m->failsConsecutive >= MAX_CONSECUTIVE_FAIL ||
            m->rxOK == 0U ||
            (s_ms - m->lastGoodMs) > SYNC_A4_FRESH_MS ||
            AbsF(m->rpm) > SYNC_STOP_RPM
        ) {
            (void)snprintf(
                line, sizeof(line),
                "ERR SYNC3 PREFLIGHT M%u REF=%lu ERR=%lu "
                "EST=%lu RPM100=%ld FCAN=%lu DELTA100=%ld\n",
                (unsigned)m->id,
                (unsigned long)m->ref,
                (unsigned long)m->err,
                (unsigned long)m->state,
                (long)(m->rpm * 100.0F),
                (unsigned long)m->failsConsecutive,
                (long)((targets[i] - m->pos) * 100.0F)
            );
            Say(line);
            return 0U;
        }

        dist[i] = AbsF(targets[i] - m->pos);
        if (dist[i] > biggest) biggest = dist[i];
    }

    if (biggest > POS_TOL) {
        for (i = 0U; i < 3U; i++) {
            if (dist[i] > POS_TOL) {
                cap = MinF(
                    cap, rpmCap[i] * biggest / dist[i]
                );
            }
        }
    }

    for (i = 0U; i < 3U; i++) {
        rpm[i] = (
            biggest > POS_TOL && dist[i] > POS_TOL
        ) ? cap * dist[i] / biggest : 0.0F;

        if (rpm[i] > 0.0F && rpm[i] < SYNC_MIN_RPM)
            rpm[i] = SYNC_MIN_RPM;

        s_c3Arrivals[i] = 0U;
    }

    s_c3FourMode = 0U;
    g_c3SyncActive = 1U;
    g_c3SyncError = 0U;
    s_c3Started = s_ms;
    s_c3Mask = 0U;

    for (i = 0U; i < 3U; i++) {
        if (
            rpm[i] > 0.0F &&
            !B2_SetPositionLimit(motors[i]->id, rpm[i])
        ) {
            C3_SyncAbort(10U + i);
            return 0U;
        }
    }

    for (i = 0U; i < 3U; i++) {
        volatile Motor *m = motors[i];
        int32_t counts;

        if (dist[i] <= POS_TOL) {
            m->target = targets[i];
            m->lastTarget = targets[i];
            m->state = 2U;
            continue;
        }

        counts = ToCounts(
            (targets[i] - m->pos) * m->sign
        );

        s_c3Mask |= (uint8_t)(1U << i);

        if (!C3_MoveRelative(m->id, counts)) {
            (void)snprintf(
                line, sizeof(line),
                "ERR C3 M%u LAST=%lu; STOP REQUERIDO\n",
                (unsigned)m->id,
                (unsigned long)g_bcFailReason
            );
            Say(line);
            C3_SyncAbort(20U + i);
            return 0U;
        }

        m->target = targets[i];
        m->lastTarget = targets[i];
        m->state = 1U;
        m->moveCycles = 0U;
        m->stable = 0U;

        (void)snprintf(
            line, sizeof(line),
            "SYNC3 M%u RPM100=%ld\n",
            (unsigned)m->id,
            (long)(rpm[i] * 100.0F)
        );
        Say(line);
    }

    Say("ACEPTADO SYNC3 (B2+C3); ESPERANDO LLEGADA\n");
    return 1U;
}

static void C3_UpdateSync(void) {
    volatile Motor *motors[4] = {
        &g_m2, &g_m3, &g_m4, &g_m1
    };
    uint8_t n = s_c3FourMode ? 4U : 3U;
    uint32_t first = 0xFFFFFFFFUL;
    uint32_t last = 0U;
    uint8_t i;
    uint8_t done = 1U;
    uint8_t count = 0U;
    char line[110];

    if (!g_c3SyncActive) return;

    if (s_ms - s_c3Started > SYNC_TIMEOUT_MS) {
        C3_SyncAbort(30U);
        return;
    }

    for (i = 0U; i < n; i++) {
        volatile Motor *m = motors[i];

        if (
            m->err ||
            !m->ref ||
            m->failsConsecutive >= MAX_CONSECUTIVE_FAIL ||
            m->pos < m->lo - 0.5F ||
            m->pos > m->hi + 0.5F
        ) {
            C3_SyncAbort(31U + i);
            return;
        }

        if (s_c3Mask & (1U << i)) {
            if (
                m->state == 2U &&
                s_c3Arrivals[i] == 0U
            ) {
                s_c3Arrivals[i] = s_ms;
                (void)snprintf(
                    line, sizeof(line),
                    s_c3FourMode
                    ? "DONE SYNC4 M%u\n"
                    : "DONE SYNC M%u\n",
                    (unsigned)m->id
                );
                Say(line);
            }
            if (m->state != 2U) done = 0U;
        }
    }

    if (!done) return;

    for (i = 0U; i < n; i++) {
        if (s_c3Arrivals[i]) {
            if (s_c3Arrivals[i] < first)
                first = s_c3Arrivals[i];
            if (s_c3Arrivals[i] > last)
                last = s_c3Arrivals[i];
            count++;
        }
    }

    g_c3SyncSpreadMs = (
        count > 1U && last >= first
    ) ? last - first : 0U;
    g_c3SyncDoneMs = s_ms;
    g_c3SyncActive = 0U;

    (void)snprintf(
        line, sizeof(line),
        s_c3FourMode
        ? "SYNC4 COMPLETADO SPREAD_MS=%lu\n"
        : "SYNC3 COMPLETADO SPREAD_MS=%lu\n",
        (unsigned long)g_c3SyncSpreadMs
    );
    Say(line);
}

static uint8_t ParseC3Sync(const char *s) {
    float v[3];
    char *end;
    const char *p = s + 5;
    uint8_t i;

    for (i = 0U; i < 3U; i++) {
        if (*p == '\0') return 0U;

        v[i] = strtof(p, &end);
        if (
            end == p ||
            !(v[i] >= -1000.0F && v[i] <= 1000.0F)
        ) return 0U;

        if (i < 2U) {
            if (*end != ',') return 0U;
            p = end + 1;
        } else if (*end != '\0') return 0U;
    }

    return C3_StartSync(v[0], v[1], v[2]);
}

static uint8_t C3_StartSync4(
    float v1, float v2, float v3, float v4
) {
    volatile Motor *m[4] = {
        &g_m2, &g_m3, &g_m4, &g_m1
    };
    float tgt[4] = {v2, v3, v4, v1};
    float caps[4] = {
        SYNC_M2_MAX_RPM,
        SYNC_M3_MAX_RPM,
        SYNC_M4_MAX_RPM,
        M1_SYNC_MAX_RPM
    };

    float d[4], r[4];
    float biggest = 0.0F;
    float cap = g_syncRpm;
    uint8_t i;
    char msg[144];

    if (!M1_POLL_ENABLE || !M1_MOTION_ENABLE) {
        Say("ERR SYNC4 M1 NO HABILITADO; CALIBRAR PRIMERO\n");
        return 0U;
    }

    if (!GlobalReady()) {
        Say("ERR SYNC4 PREFLIGHT GLOBAL; STATUS\n");
        return 0U;
    }

    for (i = 0U; i < 4U; i++) {
        if (
            !TargetValid(m[i], tgt[i]) ||
            m[i]->failsConsecutive >= MAX_CONSECUTIVE_FAIL ||
            m[i]->rxOK == 0U ||
            (s_ms - m[i]->lastGoodMs) > SYNC_A4_FRESH_MS ||
            AbsF(m[i]->rpm) > SYNC_STOP_RPM ||
            (
                m[i]->id == M1_CAN_ID &&
                AbsF(tgt[i] - m[i]->pos) > M1_MAX_STEP_DEG
            )
        ) {
            (void)snprintf(
                msg, sizeof(msg),
                "ERR SYNC4 PREFLIGHT M%u REF=%lu "
                "ERR=%lu EST=%lu RPM100=%ld DELTA100=%ld\n",
                (unsigned)m[i]->id,
                (unsigned long)m[i]->ref,
                (unsigned long)m[i]->err,
                (unsigned long)m[i]->state,
                (long)(m[i]->rpm * 100.0F),
                (long)((tgt[i] - m[i]->pos) * 100.0F)
            );
            Say(msg);
            return 0U;
        }

        d[i] = AbsF(tgt[i] - m[i]->pos);
        if (d[i] > biggest) biggest = d[i];
    }

    if (biggest > POS_TOL) {
        for (i = 0U; i < 4U; i++) {
            if (d[i] > POS_TOL)
                cap = MinF(cap, caps[i] * biggest / d[i]);
        }
    }

    for (i = 0U; i < 4U; i++) {
        r[i] = (
            biggest > POS_TOL && d[i] > POS_TOL
        ) ? cap * d[i] / biggest : 0.0F;

        if (r[i] > 0.0F && r[i] < SYNC_MIN_RPM)
            r[i] = SYNC_MIN_RPM;

        s_c3Arrivals[i] = 0U;
    }

    s_c3FourMode = 1U;
    g_c3SyncActive = 1U;
    g_c3SyncError = 0U;
    s_c3Started = s_ms;
    s_c3Mask = 0U;

    for (i = 0U; i < 4U; i++) {
        if (
            r[i] > 0.0F &&
            !B2_SetPositionLimit(m[i]->id, r[i])
        ) {
            C3_SyncAbort(40U + i);
            return 0U;
        }
    }

    for (i = 0U; i < 4U; i++) {
        int32_t n;

        if (d[i] <= POS_TOL) {
            m[i]->target = tgt[i];
            m[i]->lastTarget = tgt[i];
            m[i]->state = 2U;
            continue;
        }

        n = ToCounts(
            (tgt[i] - m[i]->pos) * m[i]->sign
        );
        s_c3Mask |= (uint8_t)(1U << i);

        if (!C3_MoveRelative(m[i]->id, n)) {
            (void)snprintf(
                msg, sizeof(msg),
                "ERR C3 M%u LAST=%lu; STOP REQUERIDO\n",
                (unsigned)m[i]->id,
                (unsigned long)g_bcFailReason
            );
            Say(msg);
            C3_SyncAbort(50U + i);
            return 0U;
        }

        m[i]->target = tgt[i];
        m[i]->lastTarget = tgt[i];
        m[i]->state = 1U;
        m[i]->moveCycles = 0U;
        m[i]->stable = 0U;

        (void)snprintf(
            msg, sizeof(msg),
            "SYNC4 M%u RPM100=%ld\n",
            (unsigned)m[i]->id,
            (long)(r[i] * 100.0F)
        );
        Say(msg);
    }

    Say("ACEPTADO SYNC4 (B2+C3); ESPERANDO LLEGADA\n");
    return 1U;
}

static uint8_t ParseC3Sync4(const char *s) {
    float x[4];
    uint8_t i;
    char *end;
    const char *p = s + 6;

    for (i = 0U; i < 4U; i++) {
        x[i] = strtof(p, &end);

        if (
            end == p ||
            !(x[i] >= -1000.0F && x[i] <= 1000.0F)
        ) return 0U;

        if (i < 3U) {
            if (*end != ',') return 0U;
            p = end + 1;
        } else if (*end != '\0') return 0U;
    }

    return C3_StartSync4(
        x[0], x[1], x[2], x[3]
    );
}

/* ============================================================
   ENCODERS Y MOVIMIENTO INDIVIDUAL
   ============================================================ */

static void Decode(
    volatile Motor *m, const uint8_t d[8]
) {
    uint16_t rawI = (
        (uint16_t)d[2] | ((uint16_t)d[3] << 8U)
    );
    uint16_t rawV = (
        (uint16_t)d[4] | ((uint16_t)d[5] << 8U)
    );
    uint16_t rawP = (
        (uint16_t)d[6] | ((uint16_t)d[7] << 8U)
    );

    float enc;
    float delta;

    m->iq = (float)((int16_t)rawI) * 0.001F;
    m->rpm = (float)((int16_t)rawV) * 0.01F;
    m->encoderRaw = rawP;

    enc = (float)rawP * (360.0F / COUNTS_REV);
    m->encoderNow = enc;

    if (m->ref == 0U) return;

    delta = WrapDelta(enc, m->encoderPrev);
    m->jumpLast = delta;

    if (AbsF(delta) > MAX_ENCODER_STEP) {
        m->jumpFault = delta;
        m->ref = 0U;
        m->state = 7U;
        m->err = 7U;
        return;
    }

    m->pos += delta * m->sign;
    m->encoderPrev = enc;
}

static void SetInitialReference(volatile Motor *m) {
    if (
        m->id == M1_CAN_ID &&
        !M1_MOTION_ENABLE
    ) {
        m->ref = 0U;
        m->state = 9U;
        return;
    }

    if (AbsF(m->rpm) > STOP_RPM) {
        m->ref = 0U;
        m->state = 8U;
        m->err = 8U;
        return;
    }

    m->encoderPrev = m->encoderNow;
    m->pos = m->home;
    m->target = m->home;
    m->lastTarget = m->home;
    m->ref = 1U;
    m->state = 0U;
    m->err = 0U;
    m->stable = 0U;
}

static uint8_t SendRelative(
    volatile Motor *m, int32_t counts
) {
    uint32_t u = (uint32_t)counts;
    uint8_t payload[6] = {
        0xDAU, 0x01U,
        (uint8_t)u,
        (uint8_t)(u >> 8),
        (uint8_t)(u >> 16),
        (uint8_t)(u >> 24)
    };
    Flexcan_Ip_DataInfoType tx = {0};
    Flexcan_Ip_StatusType st;

    (void)EStop_Detectar();
    if (g_estop || g_estopPedido) return 0U;

    tx.msg_id_type = FLEXCAN_MSG_ID_STD;
    tx.data_length = 6U;
    tx.is_polling = TRUE;
    tx.is_remote = FALSE;

    st = FlexCAN_Ip_SendBlocking(
        CAN_INST, MB_TX, &tx,
        m->id, payload, CAN_TX_MS
    );
    g_canTX = (uint32_t)st;

    if (st == FLEXCAN_STATUS_SUCCESS) {
        m->movements++;
        return 1U;
    }

    return 0U;
}

static void Supervise(volatile Motor *m) {
    if (
        !m->ref || g_recoveryPending ||
        m->state == 10U || m->err != 0U
    ) return;

    if (m->state != 1U) return;

    if (
        AbsF(m->lastTarget - m->pos) <= POS_TOL &&
        AbsF(m->rpm) <= (
            g_c3SyncActive ? SYNC_STOP_RPM : STOP_RPM
        )
    ) {
        m->stable++;
        if (m->stable >= STABLE_READS) {
            m->state = 2U;
            m->stable = 0U;
            return;
        }
    } else {
        m->stable = 0U;
    }

    if (g_c3SyncActive) return;

    m->moveCycles++;
    if (m->moveCycles >= MAX_MOVE_CYCLES) {
        m->state = 5U;
        m->err = 5U;
        m->stable = 0U;
        StopAllAndLatch(70U + (uint32_t)m->id);
        Say(
            "ALERTA TIMEOUT ERR5; STOP; REQUIERE RECOVER\n"
        );
    }
}

static uint8_t SendTarget(
    volatile Motor *m, float target
) {
    float delta;
    int32_t n;

    if (
        m->ref == 0U ||
        m->err != 0U ||
        m->state == 1U
    ) return 0U;

    if (!(target >= m->lo && target <= m->hi))
        return 0U;

    delta = target - m->pos;

    if (
        AbsF(delta) > MAX_MOVE ||
        (
            m->id == M1_CAN_ID &&
            (
                !M1_MOTION_ENABLE ||
                AbsF(delta) > M1_MAX_STEP_DEG
            )
        )
    ) return 0U;

    n = ToCounts(delta * m->sign);

    if (AbsF(delta) <= POS_TOL || n == 0) {
        m->lastTarget = target;
        m->state = 2U;
        m->stable = 0U;
        return 1U;
    }

    if (
        !B2_SetPositionLimit(
            m->id,
            m->id == M1_CAN_ID
            ? M1_INDIVIDUAL_RPM
            : INDIVIDUAL_RPM
        )
    ) {
        m->state = 4U;
        m->err = 4U;
        Say("ERR B2 INDIVIDUAL: SIN ACK; DA01 CANCELADO\n");
        return 0U;
    }

    if (SendRelative(m, n) == 0U) {
        m->state = 4U;
        m->err = 4U;
        return 0U;
    }

    {
        char msg[94];
        (void)snprintf(
            msg, sizeof(msg),
            "M%u DA01 VELOCIDAD_ESTANDAR RPM100=%ld\n",
            (unsigned)m->id,
            (long)(
                (
                    m->id == M1_CAN_ID
                    ? M1_INDIVIDUAL_RPM
                    : INDIVIDUAL_RPM
                ) * 100.0F
            )
        );
        Say(msg);
    }

    m->lastTarget = target;
    m->state = 1U;
    m->moveCycles = 0U;
    m->stable = 0U;
    return 1U;
}

static void PollMotor(
    volatile Motor *m, uint8_t data[8]
) {
    uint32_t k;
    uint8_t ok = 0U;

    for (k = 0U; k < A4_ATTEMPTS; k++) {
        if (CAN_Query(m->id, 0xA4U, data)) {
            ok = 1U;
            break;
        }

        if (k + 1U < A4_ATTEMPTS) {
            m->retries++;
            WaitMs(A4_RETRY_PAUSE_MS);
        }
    }

    if (ok) {
        ClockAdvance();
        Decode(m, data);

        m->rxOK++;
        m->lastGoodMs = s_ms;
        m->failsConsecutive = 0U;

        if (g_recoveryPending) {
            if (
                AbsF(m->rpm) > RECOVER_MAX_RPM ||
                AbsF(m->pos - m->stopAnchorPos) >
                    RECOVER_POS_DELTA
            ) {
                m->stopAnchorPos = m->pos;
                m->stopAnchorMs = s_ms;
                m->stopStable = 0U;
            } else if (
                m->stopStable < RECOVER_STABLE_READS
            ) {
                m->stopStable++;
            }
            m->stopPrevPos = m->pos;
        }

        if (
            m->ref == 0U &&
            m->err == 0U &&
            !g_recoveryPending
        ) {
            SetInitialReference(m);
        }

        Supervise(m);

        if (
            g_syncActive == 0U &&
            g_c3SyncActive == 0U &&
            !s_trajActive &&
            !g_recoveryPending &&
            !g_syncBlocked &&
            m->ref != 0U &&
            m->err == 0U &&
            m->state != 1U &&
            m->target != m->lastTarget
        ) {
            (void)SendTarget(m, m->target);
        }
    } else {
        m->failsTotal++;
        m->failsConsecutive++;
        m->lastCANFail = g_canFailReason;

        if (m->err == 5U) m->stable = 0U;

        if (
            m->failsConsecutive >= MAX_CONSECUTIVE_FAIL &&
            m->err != 6U
        ) {
            m->ref = 0U;
            m->state = 6U;
            m->err = 6U;
            m->stable = 0U;

            if (!g_recoveryPending)
                StopAllAndLatch(80U + (uint32_t)m->id);
        }
    }
}

/* ============================================================
   UART6
   ============================================================ */

void UART6_RxCallback(
    const uint8 HwInstance,
    const Lpuart_Uart_Ip_EventType Event,
    const void *UserData
) {
    uint8_t c;
    uint32_t n;
    uint32_t i;

    (void)UserData;

    if (HwInstance != UART_INST) return;

    if (Event == LPUART_UART_IP_EVENT_RX_FULL) {
        c = uartByte;

        if (c == (uint8_t)'\n') {
            if (rxCount > 0U) {
                n = (queueHead + 1U) % QUEUE_N;

                if (n != queueTail) {
                    for (i = 0U; i < rxCount; i++) {
                        rxQueue[queueHead][i] = rxPart[i];
                    }
                    rxQueue[queueHead][rxCount] = '\0';
                    queueHead = n;
                    g_uartLines++;
                } else {
                    g_uartOverflow++;
                }
            }
            rxCount = 0U;
        } else if (c != (uint8_t)'\r') {
            if (rxCount < LINE_MAX - 1U) {
                rxPart[rxCount++] = (char)c;
            } else {
                rxCount = 0U;
                g_uartOverflow++;
            }
        }

        Lpuart_Uart_Ip_SetRxBuffer(
            UART_INST, &uartByte, 1U
        );
    } else if (Event == LPUART_UART_IP_EVENT_ERROR) {
        g_uartErrors++;
    }
}

static uint8_t UART_Init(void) {
    Lpuart_Uart_Ip_StatusType st;

    Lpuart_Uart_Ip_Init(
        UART_INST, &Lpuart_Uart_Ip_xHwConfigPB_6
    );
    IntCtrl_Ip_Init(&IntCtrlConfig_0);

    st = Lpuart_Uart_Ip_AsyncReceive(
        UART_INST, &uartByte, 1U
    );
    g_uartInit = (uint32_t)st;

    return (
        st == LPUART_UART_IP_STATUS_SUCCESS
    ) ? 1U : 0U;
}

static void SayMotor(const volatile Motor *m) {
    char line[256];

    (void)snprintf(
        line, sizeof(line),
        "STAT M%u POS100=%ld OBJ100=%ld "
        "EST=%lu ERR=%lu REF=%lu RX=%lu "
        "FCAN=%lu FAIL=%lu LAST=%lu RETRY=%lu "
        "IQmA=%ld RPM100=%ld RAW=%lu "
        "JUMP100=%ld BADJUMP100=%ld REC5=%lu\n",
        (unsigned)m->id,
        (long)(m->pos * 100.0F),
        (long)(m->target * 100.0F),
        (unsigned long)m->state,
        (unsigned long)m->err,
        (unsigned long)m->ref,
        (unsigned long)m->rxOK,
        (unsigned long)m->failsConsecutive,
        (unsigned long)m->failsTotal,
        (unsigned long)m->lastCANFail,
        (unsigned long)m->retries,
        (long)(m->iq * 1000.0F),
        (long)(m->rpm * 100.0F),
        (unsigned long)m->encoderRaw,
        (long)(m->jumpLast * 100.0F),
        (long)(m->jumpFault * 100.0F),
        (unsigned long)m->recuperaciones5
    );
    Say(line);
}

static uint8_t TargetValid(
    const volatile Motor *m, float target
) {
    return (
        m->ref != 0U &&
        m->err == 0U &&
        m->state != 1U &&
        target >= m->lo &&
        target <= m->hi &&
        AbsF(target - m->pos) <= MAX_MOVE
    ) ? 1U : 0U;
}

/* ============================================================
   INTERPOLADOR
   ============================================================ */

static volatile Motor *TrajMotor(uint32_t i) {
    switch (i) {
        case 0U: return &g_m1;
        case 1U: return &g_m2;
        case 2U: return &g_m3;
        default: return &g_m4;
    }
}

static float TrajClamp(float x, float lo, float hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

static void TrajClear(void) {
    s_trajExpected = 0U;
    s_trajReceived = 0U;
    s_trajArmed = 0U;
    s_trajActive = 0U;
    s_trajDoneStable = 0U;
    s_trajLastSegment = 0U;
    s_trajRealEnabled = 0U;
    s_trajActiveReal = 0U;
}

static uint8_t TrajReadU32(
    const char **pp, uint32_t *v, char sep
) {
    char *end;
    unsigned long n;

    if (**pp < '0' || **pp > '9') return 0U;

    n = strtoul(*pp, &end, 10);

    if (
        end == *pp ||
        *end != sep ||
        n > 1000000UL
    ) return 0U;

    *v = (uint32_t)n;
    *pp = sep == '\0' ? end : end + 1;
    return 1U;
}

static uint8_t TrajReadF(
    const char **pp, float *v, char sep
) {
    char *end;
    float x = strtof(*pp, &end);

    if (
        end == *pp ||
        *end != sep ||
        !(x >= -1000.0F && x <= 1000.0F)
    ) return 0U;

    *v = x;
    *pp = sep == '\0' ? end : end + 1;
    return 1U;
}

static uint8_t TrajPointValid(const TrajPoint *p) {
    uint32_t j;

    for (j = 0U; j < 4U; j++) {
        volatile Motor *m = TrajMotor(j);
        if (
            p->q[j] < s_trajROSLo[j] ||
            p->q[j] > s_trajROSHi[j] ||
            p->q[j] < m->lo ||
            p->q[j] > m->hi
        ) return 0U;
    }
    return 1U;
}

static float TrajSlope(
    uint32_t node, uint32_t motor
) {
    float a, b, dt0, dt1;

    if (
        node == 0U ||
        node + 1U >= s_trajExpected
    ) return 0.0F;

    dt0 = (float)(
        s_trajPoints[node].ms -
        s_trajPoints[node - 1U].ms
    ) * 0.001F;

    dt1 = (float)(
        s_trajPoints[node + 1U].ms -
        s_trajPoints[node].ms
    ) * 0.001F;

    if (dt0 <= 0.0F || dt1 <= 0.0F)
        return 0.0F;

    a = (
        s_trajPoints[node].q[motor] -
        s_trajPoints[node - 1U].q[motor]
    ) / dt0;

    b = (
        s_trajPoints[node + 1U].q[motor] -
        s_trajPoints[node].q[motor]
    ) / dt1;

    if (a * b <= 0.0F) return 0.0F;

    return a > 0.0F ? MinF(a, b) : -MinF(-a, -b);
}

static void TrajSample(
    uint32_t ms,
    float q[4],
    float vdegps[4],
    uint32_t *segment
) {
    uint32_t i, j;

    if (ms >= s_trajPoints[s_trajExpected - 1U].ms) {
        *segment = s_trajExpected - 2U;

        for (j = 0U; j < 4U; j++) {
            q[j] = s_trajPoints[s_trajExpected - 1U].q[j];
            vdegps[j] = 0.0F;
        }
        return;
    }

    for (
        i = 0U;
        i + 2U < s_trajExpected &&
        ms >= s_trajPoints[i + 1U].ms;
        i++
    ) {
    }

    *segment = i;

    {
        float dt = (float)(
            s_trajPoints[i + 1U].ms -
            s_trajPoints[i].ms
        ) * 0.001F;

        float u = (float)(
            ms - s_trajPoints[i].ms
        ) / (float)(
            s_trajPoints[i + 1U].ms -
            s_trajPoints[i].ms
        );

        float u2 = u * u;
        float u3 = u2 * u;

        float h00 = 2.0F*u3 - 3.0F*u2 + 1.0F;
        float h10 = u3 - 2.0F*u2 + u;
        float h01 = -2.0F*u3 + 3.0F*u2;
        float h11 = u3 - u2;

        for (j = 0U; j < 4U; j++) {
            float q0 = s_trajPoints[i].q[j];
            float q1 = s_trajPoints[i + 1U].q[j];
            float m0 = TrajSlope(i, j);
            float m1 = TrajSlope(i + 1U, j);

            q[j] = h00*q0 +
                   h10*dt*m0 +
                   h01*q1 +
                   h11*dt*m1;

            vdegps[j] = (
                (6.0F*u2-6.0F*u)*q0 +
                (3.0F*u2-4.0F*u+1.0F)*dt*m0 +
                (-6.0F*u2+6.0F*u)*q1 +
                (3.0F*u2-2.0F*u)*dt*m1
            ) / dt;
        }
    }
}

static uint8_t TrajValidate(void) {
    uint32_t i, j, k, segment;
    float q[4], v[4];

    if (
        s_trajExpected < 2U ||
        s_trajReceived != s_trajExpected
    ) return 0U;

    if (
        s_trajPoints[0].ms != 0U ||
        s_trajPoints[s_trajExpected - 1U].ms >
            TRAJ_MAX_DURATION_MS
    ) return 0U;

    for (i = 0U; i < s_trajExpected; i++) {
        if (!TrajPointValid(&s_trajPoints[i]))
            return 0U;

        if (
            i > 0U &&
            s_trajPoints[i].ms -
            s_trajPoints[i - 1U].ms <
                TRAJ_MIN_SEGMENT_MS
        ) return 0U;
    }

    for (i = 0U; i + 1U < s_trajExpected; i++) {
        uint32_t a = s_trajPoints[i].ms;
        uint32_t b = s_trajPoints[i + 1U].ms;

        for (k = 0U; k <= 20U; k++) {
            uint32_t t = a + (b - a)*k/20U;
            TrajSample(t, q, v, &segment);

            for (j = 0U; j < 4U; j++) {
                if (
                    q[j] < s_trajROSLo[j] - 0.0005F ||
                    q[j] > s_trajROSHi[j] + 0.0005F ||
                    AbsF(v[j]) >
                        TRAJ_SPEED_LIMIT_RPM * 6.0F * 0.98F
                ) return 0U;
            }
        }
    }

    return 1U;
}

#if TRAJ_ENABLE_CAN_VELOCITY

static uint8_t TrajSendVelocity(
    uint8_t id, float motorRpm
) {
    int32_t scaled;
    uint32_t bits;
    uint8_t p[5];
    uint8_t r[8] = {0};

    if (
        g_estop ||
        g_estopPedido ||
        g_recoveryPending ||
        g_syncBlocked ||
        !s_trajActiveReal ||
        !s_trajActive
    ) return 0U;

    scaled = (int32_t)(
        motorRpm * 100.0F +
        (motorRpm >= 0.0F ? 0.5F : -0.5F)
    );
    bits = (uint32_t)scaled;

    p[0] = 0xC1U;
    p[1] = (uint8_t)bits;
    p[2] = (uint8_t)(bits >> 8);
    p[3] = (uint8_t)(bits >> 16);
    p[4] = (uint8_t)(bits >> 24);

    return CAN_ExchangeBC(id, p, 5U, r, 5U);
}

static void TrajStopAndLatch(uint32_t cause) {
    EStop_Broadcast();
    StopAllAndLatch(cause);
}

#endif

static void TrajSayStats(void) {
    char msg[120];

    (void)snprintf(
        msg, sizeof(msg),
        "TRJ_STATS MS=%lu TICKS=%lu TICKMAX=%lu "
        "C1=%lu C1MAX=%lu\n",
        (unsigned long)(s_ms - s_trajStarted),
        (unsigned long)s_trajTicks,
        (unsigned long)s_trajTickMaxGap,
        (unsigned long)s_trajCmds,
        (unsigned long)s_trajCmdMaxGap
    );
    Say(msg);
}

static void TrajTick(void) {
    uint32_t now, seg;
    uint32_t j;
    float q[4], vdegps[4];

    if (!s_trajActive) return;

    ClockAdvance();
    now = s_ms;

    if (s_trajTicks > 0U && now - s_trajLastTick > s_trajTickMaxGap)
        s_trajTickMaxGap = now - s_trajLastTick;
    s_trajTicks++;
    s_trajLastTick = now;

    if (
        g_estop ||
        g_estopPedido ||
        g_syncBlocked ||
        g_recoveryPending
    ) {
        TrajClear();
        return;
    }

    TrajSample(
        now - s_trajStarted, q, vdegps, &seg
    );

    if (!s_trajActiveReal) {
        if (
            now - s_trajLastReport >=
            TRAJ_SIM_REPORT_PERIOD_MS
        ) {
            char msg[140];
            s_trajLastReport = now;

            (void)snprintf(
                msg, sizeof(msg),
                "TRJ_SIM TIME=%lu SEG=%lu "
                "Q100=%ld,%ld,%ld,%ld\n",
                (unsigned long)(now-s_trajStarted),
                (unsigned long)seg,
                (long)(q[0]*100.0F),
                (long)(q[1]*100.0F),
                (long)(q[2]*100.0F),
                (long)(q[3]*100.0F)
            );
            Say(msg);
        }

        if (
            now - s_trajStarted >=
            s_trajPoints[s_trajExpected-1U].ms
        ) {
            TrajClear();
            TrajSayStats();
            Say("TRJ_DONE_SIM_NO_CAN\n");
        }
        return;
    }

#if TRAJ_ENABLE_CAN_VELOCITY

    if (
        now - s_trajHeartbeat >
        TRAJ_HEARTBEAT_MS
    ) {
        TrajStopAndLatch(230U);
        Say("ERR TRJ WATCHDOG HOST; STOP LATCH\n");
        return;
    }

    for (j = 0U; j < 4U; j++) {
        volatile Motor *m = TrajMotor(j);

        if (
            !m->ref ||
            m->err ||
            m->failsConsecutive ||
            now-m->lastGoodMs > SYNC_A4_FRESH_MS ||
            m->pos < m->lo-0.20F ||
            m->pos > m->hi+0.20F ||
            m->pos < s_trajROSLo[j]-0.60F ||
            m->pos > s_trajROSHi[j]+0.60F ||
            AbsF(m->rpm) >
                1.5F*TRAJ_SPEED_LIMIT_RPM ||
            AbsF(q[j]-m->pos) >
                TRAJ_TRACK_MAX_ERR_DEG
        ) {
            TrajStopAndLatch(231U+j);
            Say(
                "ERR TRJ ENCODER/TRACKING; STOP LATCH\n"
            );
            return;
        }
    }

    if (
        now - s_trajLastCmd >= TRAJ_CAN_PERIOD_MS
    ) {
        float dt = (float)(
            now - s_trajSpeedMs
        ) * 0.001F;
        float maxDelta;

        s_trajLastCmd = now;

        if (s_trajCmds > 0U && now - s_trajSpeedMs > s_trajCmdMaxGap)
            s_trajCmdMaxGap = now - s_trajSpeedMs;
        s_trajCmds++;

        if (dt > 0.25F) dt = 0.25F;
        if (dt < 0.001F) dt = 0.001F;

        maxDelta = TRAJ_ACCEL_LIMIT_RPM_S * dt;

        for (j = 0U; j < 4U; j++) {
            volatile Motor *m = TrajMotor(j);

            float speed = (
                vdegps[j] / 6.0F +
                TRAJ_KP_PER_S *
                (q[j]-m->pos) / 6.0F
            );

            speed = TrajClamp(
                speed,
                -TRAJ_SPEED_LIMIT_RPM,
                TRAJ_SPEED_LIMIT_RPM
            );

            speed = TrajClamp(
                speed,
                s_trajLastSpeed[j]-maxDelta,
                s_trajLastSpeed[j]+maxDelta
            );

            if (
                !TrajSendVelocity(
                    m->id, speed*m->sign
                )
            ) {
                TrajStopAndLatch(240U+j);
                Say("ERR TRJ CAN C1; STOP LATCH\n");
                return;
            }

            s_trajLastSpeed[j] = speed;
        }

        s_trajSpeedMs = now;
    }

    if (
        now - s_trajStarted >=
        s_trajPoints[s_trajExpected-1U].ms
    ) {
        uint8_t good = 1U;

        for (j = 0U; j < 4U; j++) {
            volatile Motor *m = TrajMotor(j);

            if (
                AbsF(m->pos-q[j]) >
                    TRAJ_FINISH_ERR_DEG ||
                AbsF(m->rpm) >
                    TRAJ_FINISH_RPM
            ) good = 0U;
        }

        s_trajDoneStable = good
            ? s_trajDoneStable + 1U
            : 0U;

        if (s_trajDoneStable >= 3U) {
            for (j = 0U; j < 4U; j++) {
                volatile Motor *m = TrajMotor(j);

                if (!TrajSendVelocity(m->id, 0.0F)) {
                    TrajStopAndLatch(245U+j);
                    return;
                }

                m->target = m->pos;
                m->lastTarget = m->pos;
                m->state = 2U;
            }

            TrajClear();
            TrajSayStats();
            Say("TRJ_DONE_REAL\n");
            return;
        }

        if (
            now - s_trajStarted >
            s_trajPoints[s_trajExpected-1U].ms +
                TRAJ_END_SETTLE_MS
        ) {
            TrajStopAndLatch(249U);
            Say(
                "ERR TRJ FINAL NO ALCANZADO; STOP LATCH\n"
            );
            return;
        }
    }
#endif
}

/* ============================================================
   COMANDOS DE TRAYECTORIA
   ============================================================ */

static void TrajInterpret(const char *s) {
    if (strcmp(s, "TRJ_MODE=SIM") == 0) {
        if (s_trajActiveReal) {
            StopAllAndLatch(226U);
            Say("TRJ_MODE_SIM_STOP_LATCH\n");
        } else {
            s_trajRealEnabled = 0U;
            Say("TRJ_MODE_SIM_OK\n");
        }
        return;
    }

    if (strcmp(s, "TRJ_MODE=REAL") == 0) {
        uint32_t j;

        if (
            !TRAJ_ENABLE_CAN_VELOCITY ||
            s_trajActive ||
            !s_trajArmed ||
            !GlobalReady() ||
            EStop_Presionado()
        ) {
            Say("ERR TRJ_MODE_REAL NOT_READY\n");
            return;
        }

        for (j = 0U; j < 4U; j++) {
            volatile Motor *m = TrajMotor(j);

            if (
                AbsF(m->rpm) > TRAJ_FINISH_RPM ||
                m->failsConsecutive ||
                !m->ref ||
                m->err
            ) {
                Say(
                    "ERR TRJ_MODE_REAL MOTOR_NOT_STOPPED\n"
                );
                return;
            }
        }

        s_trajRealEnabled = 1U;
        Say("TRJ_MODE_REAL_BENCH_ARMED\n");
        return;
    }

    if (strncmp(s, "TRJ_BEGIN=", 10U) == 0) {
        char *end;
        unsigned long n = strtoul(s+10, &end, 10);

        if (
            s_trajActive ||
            !GlobalReady() ||
            end == s+10 ||
            *end != '\0' ||
            n < 2UL ||
            n > TRAJ_MAX_POINTS
        ) {
            Say("ERR TRJ_BEGIN BUSY/COUNT\n");
            return;
        }

        TrajClear();
        s_trajExpected = (uint32_t)n;
        Say("TRJ_BEGIN_OK\n");
        return;
    }

    if (strncmp(s, "TRJ_PT=", 7U) == 0) {
        const char *p = s+7;
        uint32_t index, ms, j;
        TrajPoint point;

        if (
            s_trajActive ||
            s_trajArmed ||
            !s_trajExpected ||
            !TrajReadU32(&p, &index, ',') ||
            !TrajReadU32(&p, &ms, ',') ||
            index != s_trajReceived ||
            index >= s_trajExpected
        ) {
            Say("ERR TRJ_PT ORDER/HEADER\n");
            return;
        }

        for (j = 0U; j < 4U; j++) {
            if (
                !TrajReadF(
                    &p, &point.q[j],
                    j == 3U ? '\0' : ','
                )
            ) {
                Say("ERR TRJ_PT FORMAT\n");
                return;
            }
        }

        point.ms = ms;

        if (
            ms > TRAJ_MAX_DURATION_MS ||
            !TrajPointValid(&point) ||
            (index == 0U && ms != 0U) ||
            (
                index > 0U &&
                ms - s_trajPoints[index-1U].ms <
                    TRAJ_MIN_SEGMENT_MS
            ) ||
            (
                index > 0U &&
                ms <= s_trajPoints[index-1U].ms
            )
        ) {
            Say("ERR TRJ_PT LIMIT/TIME\n");
            return;
        }

        s_trajPoints[index] = point;
        s_trajReceived++;
        Say("TRJ_PT_OK\n");
        return;
    }

    if (strcmp(s, "TRJ_ARM") == 0) {
        if (
            s_trajActive ||
            !GlobalReady() ||
            !TrajValidate()
        ) {
            Say("ERR TRJ_ARM INVALID\n");
            return;
        }
        s_trajArmed = 1U;
        Say("TRJ_ARM_OK\n");
        return;
    }

    if (strcmp(s, "TRJ_START") == 0) {
        uint32_t j;

        if (
            !s_trajArmed ||
            s_trajActive ||
            !GlobalReady() ||
            EStop_Presionado()
        ) {
            Say("ERR TRJ_START NOT_READY\n");
            return;
        }

        for (j = 0U; j < 4U; j++) {
            volatile Motor *m = TrajMotor(j);

            if (
                AbsF(s_trajPoints[0].q[j]-m->pos) >
                    TRAJ_START_MAX_ERR_DEG ||
                AbsF(m->rpm) > SYNC_STOP_RPM
            ) {
                Say("ERR TRJ_START ENCODER MISMATCH\n");
                return;
            }
        }

        ClockAdvance();
        s_trajActive = 1U;
        s_trajActiveReal =
            s_trajRealEnabled ? 1U : 0U;
        s_trajArmed = 0U;
        s_trajStarted = s_ms;
        s_trajLastCmd = s_ms-TRAJ_CAN_PERIOD_MS;
        s_trajHeartbeat = s_ms;
        s_trajLastReport = s_ms;
        s_trajDoneStable = 0U;
        s_trajSpeedMs = s_ms;
        s_trajTicks = 0U;
        s_trajLastTick = s_ms;
        s_trajTickMaxGap = 0U;
        s_trajCmds = 0U;
        s_trajCmdMaxGap = 0U;

        for (j = 0U; j < 4U; j++)
            s_trajLastSpeed[j] = 0.0F;

        Say(
            s_trajActiveReal
            ? "TRJ_STARTED_REAL_C1\n"
            : "TRJ_STARTED_SIM_NO_CAN\n"
        );
        return;
    }

    if (strcmp(s, "TRJ_HB") == 0) {
        if (s_trajActive) {
            char msg[80];

            s_trajHeartbeat = s_ms;
            (void)snprintf(
                msg, sizeof(msg),
                "TRJ_HB_OK P100=%ld,%ld,%ld,%ld\n",
                (long)(g_m1.pos*100.0F),
                (long)(g_m2.pos*100.0F),
                (long)(g_m3.pos*100.0F),
                (long)(g_m4.pos*100.0F)
            );
            Say(msg);
        } else {
            Say("ERR TRJ_HB IDLE\n");
        }
        return;
    }

    if (strcmp(s, "TRJ_ABORT") == 0) {
        if (s_trajActiveReal) {
            StopAllAndLatch(220U);
            Say("TRJ_ABORT_STOP_LATCH\n");
        } else {
            TrajClear();
            Say("TRJ_ABORTED_NO_MOTION\n");
        }
        return;
    }

    if (strcmp(s, "TRJ_STATUS") == 0) {
        char msg[112];

        (void)snprintf(
            msg, sizeof(msg),
            "TRJ_STATUS MODE=%s ACTIVE=%lu ARMED=%lu "
            "RX=%lu TOTAL=%lu TIME=%lu\n",
            s_trajActiveReal ? "REAL_ACTIVE" :
                (
                    s_trajRealEnabled
                    ? "REAL_ARMED" : "SIM_LOCKED"
                ),
            (unsigned long)s_trajActive,
            (unsigned long)s_trajArmed,
            (unsigned long)s_trajReceived,
            (unsigned long)s_trajExpected,
            (unsigned long)(
                s_trajActive ? s_ms-s_trajStarted : 0U
            )
        );
        Say(msg);
        return;
    }

    Say("ERR TRJ UNKNOWN\n");
}

/* ============================================================
   ALL LEGACY
   ============================================================ */

static uint8_t StartAll(
    float a, float b, float c
) {
    if (
        !GlobalReady() ||
        !TargetValid(&g_m2, a) ||
        !TargetValid(&g_m3, b) ||
        !TargetValid(&g_m4, c)
    ) return 0U;

    groupTarget[0] = a;
    groupTarget[1] = b;
    groupTarget[2] = c;

    g_m2.target = a;
    g_m3.target = b;
    g_m4.target = c;

    g_syncSent = 0U;
    g_syncError = 0U;
    g_syncActive = 1U;
    return 1U;
}

static void SyncFail(uint32_t why) {
    g_syncError = why;
    StopAllAndLatch(100U+why);
    Say("ALERTA SYNC LEGACY STOP; REQUIERE RECOVER\n");
}

static void UpdateAll(void) {
    if (g_syncActive == 0U) return;

    if (
        g_m2.err || g_m3.err || g_m4.err ||
        !g_m2.ref || !g_m3.ref || !g_m4.ref
    ) {
        SyncFail(1U);
        return;
    }

    if (g_syncSent != 0U) {
        if (
            g_m2.state == 1U ||
            g_m3.state == 1U ||
            g_m4.state == 1U
        ) return;

        if (
            g_m2.state == 2U &&
            g_m3.state == 2U &&
            g_m4.state == 2U
        ) {
            g_syncActive = 0U;
            Say("SYNC COMPLETADO (LLEGADA FINAL)\n");
        } else {
            SyncFail(5U);
        }
        return;
    }

    if (
        g_m2.failsConsecutive ||
        g_m3.failsConsecutive ||
        g_m4.failsConsecutive
    ) return;

    if (!SendTarget(&g_m2, groupTarget[0])) {
        SyncFail(2U);
        return;
    }
    WaitMs(START_SPACING_MS);

    if (!SendTarget(&g_m3, groupTarget[1])) {
        SyncFail(3U);
        return;
    }
    WaitMs(START_SPACING_MS);

    if (!SendTarget(&g_m4, groupTarget[2])) {
        SyncFail(4U);
        return;
    }

    g_syncSent = 1U;
}

static uint8_t ParseAll(const char *s) {
    float v[3];
    char *end;
    uint32_t i;
    const char *p = s+4;

    for (i = 0U; i < 3U; i++) {
        if (*p == '\0') return 0U;

        v[i] = strtof(p, &end);
        if (
            end == p ||
            !(v[i] >= -1000.0F && v[i] <= 1000.0F)
        ) return 0U;

        if (i < 2U) {
            if (*end != ',') return 0U;
            p = end+1;
        } else if (*end != '\0') return 0U;
    }
    return StartAll(v[0], v[1], v[2]);
}

/* ============================================================
   INTERPRETADOR UART
   ============================================================ */

static void Interpret(const char *s) {
    volatile Motor *m = 0;
    float target;
    char *end;

    if (strcmp(s, "CLK_STATUS") == 0) {
        char line[120];
        ClockAdvance();

        (void)snprintf(
            line, sizeof(line),
            "CLK_STATUS READY=%u MS=%lu "
            "CORE_HZ=%lu DWT=%lu\n",
            (unsigned)s_clockReady,
            (unsigned long)s_ms,
            (unsigned long)TLALOC_CORE_HZ,
            (unsigned long)TLALOC_DWT_CYCCNT_REG
        );
        Say(line);
        return;
    }

    if (strcmp(s, "PING") == 0) {
        Say("PONG\n");
        return;
    }

    if (strcmp(s, "VERSION") == 0) {
        Say("VERSION TLALOC " TLALOC_VERSION "\n");
        return;
    }

    if (strncmp(s, "TRJ_", 4U) == 0) {
        TrajInterpret(s);
        return;
    }

    if (
        (s_trajExpected != 0U || s_trajActive) &&
        strcmp(s, "STATUS") != 0 &&
        strcmp(s, "INFO") != 0 &&
        strcmp(s, "STOP") != 0 &&
        strcmp(s, "STOPSYNC") != 0 &&
        strcmp(s, "RECOVER") != 0
    ) {
        Say("ERR TRJ_RESERVED: USE TRJ_ABORT FIRST\n");
        return;
    }

    if (strcmp(s, "STATUS") == 0) {
        char line[200];

        SayMotor(&g_m2);
        SayMotor(&g_m3);
        SayMotor(&g_m4);
        SayMotor(&g_m1);

        (void)snprintf(
            line, sizeof(line),
            "SYNC ACT=%lu ENVIADO=%lu "
            "ERR=%lu BLOQ=%lu B2F=%lu "
            "B2R=%lu B2LAST=%lu "
            "RECOV=%lu STOPMASK=%lu WHY=%lu "
            "ESTOP=%lu BOTON=%lu VEL100=%ld\n",
            (unsigned long)g_syncActive,
            (unsigned long)g_syncSent,
            (unsigned long)g_syncError,
            (unsigned long)g_syncBlocked,
            (unsigned long)g_b2Fails,
            (unsigned long)g_b2Retries,
            (unsigned long)g_b2LastReason,
            (unsigned long)g_recoveryPending,
            (unsigned long)g_stopAckMask,
            (unsigned long)g_abortCause,
            (unsigned long)g_estop,
            (unsigned long)EStop_Presionado(),
            (long)(g_syncRpm*100.0F)
        );
        Say(line);
        return;
    }

    if (strcmp(s, "INFO") == 0) {
        char msg[125];
        (void)snprintf(
            msg, sizeof(msg),
            "INFO SYNC_MAXRPM100=%ld INDIV_RPM100=%ld "
            "B2C3=1 LEGACY_DA01=1\n",
            (long)(g_syncRpm*100.0F),
            (long)(INDIVIDUAL_RPM*100.0F)
        );
        Say(msg);
        return;
    }

    if (strncmp(s, "VEL=", 4U) == 0) {
        char msg[80];
        float v = strtof(s+4, &end);

        if (
            end == s+4 ||
            *end != '\0' ||
            !(v >= SYNC_VEL_MIN_RPM &&
              v <= SYNC_VEL_MAX_RPM)
        ) {
            Say("ERR VEL: RANGO 2.0 A 4.0 RPM\n");
            return;
        }

        if (g_syncActive || g_c3SyncActive || s_trajActive) {
            Say("ERR VEL: EN MOVIMIENTO\n");
            return;
        }

        g_syncRpm = v;
        (void)snprintf(
            msg, sizeof(msg),
            "VEL OK RPM100=%ld\n",
            (long)(g_syncRpm*100.0F)
        );
        Say(msg);
        return;
    }

    if (strncmp(s, "SYNC4=", 6U) == 0) {
        if (!ParseC3Sync4(s)) {
            Say("ERR SYNC4: REVISAR STATUS / M1 / B2 / C3\n");
        }
        return;
    }

    if (strncmp(s, "SYNC=", 5U) == 0) {
        if (!ParseC3Sync(s)) {
            Say("ERR SYNC3: REVISAR STATUS / B2 / C3\n");
        }
        return;
    }

    if (
        strcmp(s, "STOP") == 0 ||
        strcmp(s, "STOPSYNC") == 0
    ) {
        StopAllAndLatch(99U);
        Say(
            "STOP SOLICITADO: ESPERAR "
            "5 MUESTRAS; RECOVER MANUAL\n"
        );
        return;
    }

    if (strcmp(s, "RECOVER") == 0) {
        volatile Motor *motors[4] = {
            &g_m1, &g_m2, &g_m3, &g_m4
        };
        uint8_t i;

        if (!g_recoveryPending) {
            Say(
                "ERR RECOVER: NO HAY PARADA "
                "PENDIENTE; USAR STOP PRIMERO\n"
            );
            return;
        }

        if (
            g_estop &&
            (
                EStop_Presionado() ||
                s_estopLibre < ESTOP_LIBERAR_CICLOS
            )
        ) {
            Say(
                "ERR RECOVER: PARO DE EMERGENCIA "
                "PRESIONADO; SOLTAR BOTON\n"
            );
            return;
        }

        ClockAdvance();

        if (!MotorsFreshAndStopped()) {
            PrintRecoveryDiagnostics();
            return;
        }

        for (i = 0U; i < 4U; i++) {
            motors[i]->target = motors[i]->pos;
            motors[i]->lastTarget = motors[i]->pos;
            motors[i]->state = 2U;
            motors[i]->err = 0U;
            motors[i]->stable = 0U;
            motors[i]->moveCycles = 0U;
        }

        g_syncActive = 0U;
        g_c3SyncActive = 0U;
        g_syncSent = 0U;
        g_syncBlocked = 0U;
        g_recoveryPending = 0U;
        g_syncError = 0U;
        g_c3SyncError = 0U;
        g_estop = 0U;
        s_estopLibre = 0U;
        s_estopAvisoLibre = 0U;

        Say(
            "RECOVER OK: 4 MOTORES DETENIDOS; "
            "REFERENCIAS ACTUALES CONSERVADAS\n"
        );
        return;
    }

    if (strcmp(s, "ACK") == 0) {
        if (
            g_recoveryPending ||
            g_syncActive ||
            g_c3SyncActive ||
            !GlobalReady()
        ) {
            Say(
                "ERR ACK: SISTEMA NO LISTO; "
                "SI HUBO ABORTO USAR STOP Y RECOVER\n"
            );
            return;
        }
        Say("ACK OK: SISTEMA LISTO\n");
        return;
    }

    if (strncmp(s, "ALL=", 4U) == 0) {
        if (ParseAll(s)) {
            Say("ACEPTADO ALL; MOVIMIENTO FINAL ENVIANDOSE\n");
        } else {
            Say("ERR ALL: REVISAR STATUS, REF, ERR, BLOQ\n");
            SayMotor(&g_m2);
            SayMotor(&g_m3);
            SayMotor(&g_m4);
        }
        return;
    }

    if (!GlobalReady()) {
        Say(
            "ERR SYSTEM BLOQUEADO/OCUPADO; STATUS STOP RECOVER\n"
        );
        return;
    }

    if (
        strlen(s) < 4U ||
        s[0] != 'M' ||
        s[2] != '='
    ) {
        Say("ERR FORMATO\n");
        return;
    }

    if (s[1] == '1') {
        if (!M1_POLL_ENABLE || !M1_MOTION_ENABLE) {
            Say("ERR M1 DESHABILITADO: CALIBRAR PRIMERO\n");
            return;
        }
        m = &g_m1;
    } else if (s[1] == '2') {
        m = &g_m2;
    } else if (s[1] == '3') {
        m = &g_m3;
    } else if (s[1] == '4') {
        m = &g_m4;
    }

    if (m == 0) {
        Say("ERR MOTOR\n");
        return;
    }

    target = strtof(s+3, &end);

    if (
        end == s+3 ||
        *end != '\0' ||
        !(target >= m->lo && target <= m->hi) ||
        AbsF(target-m->pos) > MAX_MOVE
    ) {
        Say("ERR ANGULO/LIMITE/TRAYECTO\n");
        return;
    }

    if (m->ref == 0U || m->err != 0U) {
        Say("ERR MOTOR SIN REFERENCIA O CON FALLO\n");
        return;
    }

    if (
        m->id == M1_CAN_ID &&
        AbsF(target-m->pos) > M1_MAX_STEP_DEG
    ) {
        Say("ERR M1 PASO MAX 90 GRADOS\n");
        return;
    }

    m->target = target;
    Say("ACEPTADO INDIVIDUAL (NO ES LLEGADA)\n");
}

static void ProcessUART(void) {
    char line[LINE_MAX];
    uint32_t i;
    uint32_t idx;

    while (queueTail != queueHead) {
        idx = queueTail;

        for (i = 0U; i < LINE_MAX; i++) {
            line[i] = rxQueue[idx][i];
            if (line[i] == '\0') break;
        }

        line[LINE_MAX-1U] = '\0';
        queueTail = (idx+1U) % QUEUE_N;
        Interpret(line);
    }
}

/* ============================================================
   MAIN TLALOC V2.3
   ============================================================ */

int main(void) {
    uint8_t data[8] = {0};
    g_fase = 10U;

    if (CAN_Init() == 0U) {
        g_fase = 90U;
        for (;;) {
        }
    }

    if (UART_Init() == 0U) {
        g_fase = 91U;
        for (;;) {
        }
    }

    g_fase = 40U;
    ClockInit();

    if (!s_clockReady) {
        Say(
            "ERR CLOCK DWT NO AVANZA; "
            "TODOS LOS MOVIMIENTOS BLOQUEADOS\n"
        );
    } else {
        Say(
            "CLOCK DWT INICIADO; "
            "VERIFICAR CLK_STATUS VS TIEMPO REAL\n"
        );
    }

    Say("LISTO: M234 FUNCIONAL + M1 ACTIVO SYNC4\n");
    Say(
        "LISTO: ARRANQUE DESDE GUARDADO; "
        "VEL=2..4 RPM; PING STATUS ACK\n"
    );
    Say(
        "TLALOC V2.3: DWT CLOCK; "
        "TRJ SIM_LOCKED; CLK_STATUS\n"
    );

    for (;;) {
        /* V2.3: con TRJ activa casi sin pausas (control mas fino) */
        uint32_t pausaPoll = s_trajActive
            ? TRAJ_LOOP_POLL_PAUSE_MS : 10U;
        uint32_t pausaCiclo = s_trajActive
            ? TRAJ_LOOP_CYCLE_PAUSE_MS : CYCLE_PAUSE_MS;

        ClockAdvance();
        EStop_Servicio();
        ProcessUART();

        PollMotor(&g_m2, data);
        WaitMs(pausaPoll);
        PollMotor(&g_m3, data);
        WaitMs(pausaPoll);
        PollMotor(&g_m4, data);

        if (M1_POLL_ENABLE) {
            WaitMs(pausaPoll);
            PollMotor(&g_m1, data);
        }

        ClockAdvance();
        C3_UpdateSync();
        TrajTick();
        UpdateAll();
        EStop_Servicio();
        ProcessUART();
        WaitMs(pausaCiclo);
    }
}
