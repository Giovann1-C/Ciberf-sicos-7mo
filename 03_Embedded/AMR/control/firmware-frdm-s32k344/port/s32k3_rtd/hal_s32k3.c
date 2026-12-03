/* HAL de la FRDM-A-S32K344 con drivers RTD (S32 Design Studio).
 *
 * Estrategia para depender lo menos posible de la version del RTD:
 *  - LPUART: el RTD inicializa (Lpuart_Uart_Ip_Init con la config de Config Tools) y
 *    despues se leen/escriben los registros STAT/DATA por sondeo. Es lo que ya te
 *    funciono en la practica MQTT (IP_LPUART_6->STAT / DATA).
 *  - FlexCAN: API FlexCAN_Ip en modo polling.
 *  - Tiempo: contador de ciclos DWT (sin timers que configurar).
 * Las firmas de FlexCAN_Ip, Lpuart_Uart_Ip_Init y Siul2_Dio_Ip se revisaron contra el RTD
 * T40D34M70I0R0 instalado con S32DS 3.6.5. Lo que dependa de nombres generados por
 * Config Tools esta en amr_board.h. */
#include "amr_hal.h"

#include "amr_board.h"
#include "amr_config.h"   /* AMR_FIRMWARE_MODE, AMR_NUC_BAUD */
#include "Lpuart_Uart_Ip.h"
#include "Siul2_Dio_Ip.h"
#include "Siul2_Port_Ip.h"
#if AMR_CAN_ENABLED
#include "FlexCAN_Ip.h"
#endif
#if AMR_IMU_ENABLED
#include "Lpi2c_Ip.h"
#include "Lpi2c_Ip_Sa_PBcfg.h"     /* generado: declara AMR_IMU_I2C_CFG */
#endif

/* ---------------- tiempo: DWT ---------------- */
#define DEMCR      (*(volatile uint32_t *)0xE000EDFCu)
#define DWT_CTRL   (*(volatile uint32_t *)0xE0001000u)
#define DWT_CYCCNT (*(volatile uint32_t *)0xE0001004u)
static uint32_t s_last_cyc, s_ms, s_cyc_acc;

uint32_t hal_millis(void)
{
    /* acumula en ms aunque CYCCNT de la vuelta cada ~27 s a 160 MHz (hay que llamarla seguido) */
    const uint32_t c = DWT_CYCCNT;
    s_cyc_acc += c - s_last_cyc;
    s_last_cyc = c;
    const uint32_t per_ms = AMR_CPU_HZ / 1000u;
    while (s_cyc_acc >= per_ms) { s_cyc_acc -= per_ms; s_ms++; }
    return s_ms;
}

/* ---------------- LPUART por registros ---------------- */
#define ERR_FLAGS (LPUART_STAT_OR_MASK | LPUART_STAT_NF_MASK | LPUART_STAT_FE_MASK | LPUART_STAT_PF_MASK)

static void uart_enable(LPUART_Type *u)
{
    u->CTRL |= LPUART_CTRL_TE_MASK | LPUART_CTRL_RE_MASK;   /* en tu proyecto K312 RE no quedaba activo */
}

static bool uart_getc(LPUART_Type *u, uint8_t *b)
{
    const uint32_t st = u->STAT;
    if (st & ERR_FLAGS) { u->STAT = st & ERR_FLAGS; }        /* w1c: limpia errores */
    if (!(st & LPUART_STAT_RDRF_MASK)) { return false; }
    *b = (uint8_t)u->DATA;
    return true;
}

/* Cambia el baud de una LPUART ya inicializada por Config Tools, sin conocer su reloj: lo deduce de lo que
 * dejo el driver (baud configurado = reloj / (OSR * SBR)). Prueba OSR 16, 8 y 4 y se queda con el primero que
 * da error <= 2 %. Devuelve el baud real, o 0 si no pudo (entonces no toca nada). */
/* baud real de la LPUART de la NUC tras hal_init (0 = no se reprogramo): mirala en el depurador */
uint32_t g_nuc_baud;
__attribute__((unused)) static uint32_t uart_set_baud(uint8_t inst, LPUART_Type *u, uint32_t target)
{
    uint32_t cur = 0u;
    Lpuart_Uart_Ip_GetBaudRate(inst, &cur);
    const uint32_t b = u->BAUD;
    const uint32_t sbr0 = (b & LPUART_BAUD_SBR_MASK) >> LPUART_BAUD_SBR_SHIFT;
    uint32_t osr0 = (b & LPUART_BAUD_OSR_MASK) >> LPUART_BAUD_OSR_SHIFT;
    osr0 = (osr0 == 0u) ? 16u : osr0 + 1u;
    if (cur == 0u || sbr0 == 0u || target == 0u) { return 0u; }
    const uint64_t fclk = (uint64_t)cur * osr0 * sbr0;              /* Hz del reloj de la LPUART */
    static const uint32_t osr_try[3] = {16u, 8u, 4u};
    for (int i = 0; i < 3; i++) {
        const uint32_t osr = osr_try[i];
        const uint32_t div = osr * target;
        const uint32_t sbr = (uint32_t)((fclk + div / 2u) / div);
        if (sbr < 1u || sbr > 8191u) { continue; }
        const uint32_t real = (uint32_t)(fclk / ((uint64_t)osr * sbr));
        const uint32_t err = real > target ? real - target : target - real;
        if (err * 50u > target) { continue; }                      /* > 2 % */
        const uint32_t ctrl = u->CTRL;
        u->CTRL = ctrl & ~(LPUART_CTRL_TE_MASK | LPUART_CTRL_RE_MASK);
        uint32_t nb = b & ~(LPUART_BAUD_SBR_MASK | LPUART_BAUD_OSR_MASK | LPUART_BAUD_BOTHEDGE_MASK);
        nb |= (sbr << LPUART_BAUD_SBR_SHIFT) | ((osr - 1u) << LPUART_BAUD_OSR_SHIFT);
        if (osr < 8u) { nb |= LPUART_BAUD_BOTHEDGE_MASK; }          /* obligatorio con OSR 4 a 7 */
        u->BAUD = nb;
        u->CTRL = ctrl | LPUART_CTRL_TE_MASK | LPUART_CTRL_RE_MASK;
        return real;
    }
    return 0u;
}

/* Cola de recepcion de la consola. El UART solo guarda 1 byte: si el lazo esta ocupado hablando con los
 * RoboClaw o escribiendo telemetria (bloquea varios ms), los bytes de un comando se perdian. Por eso
 * cada espera por hardware (TDRE, TC, respuesta del RoboClaw) vacia tambien el UART de la consola. */
#define NUC_RXQ_SIZE 512u
static volatile uint8_t  s_rxq[NUC_RXQ_SIZE];
static volatile uint32_t s_rxq_head, s_rxq_tail;

static void nuc_pump(void)
{
    uint8_t b;
    while (uart_getc(AMR_NUC_LPUART, &b)) {
        const uint32_t next = (s_rxq_head + 1u) % NUC_RXQ_SIZE;
        if (next != s_rxq_tail) { s_rxq[s_rxq_head] = b; s_rxq_head = next; }   /* si se llena, se pierde el byte */
    }
}

static void uart_putc(LPUART_Type *u, uint8_t b)
{
    /* espera acotada (20 ms): si el transmisor no libera TDRE, se pierde el byte en vez de colgar todo el firmware */
    const uint32_t t0 = DWT_CYCCNT;
    while (!(u->STAT & LPUART_STAT_TDRE_MASK)) {
        nuc_pump();
        if ((uint32_t)(DWT_CYCCNT - t0) > AMR_CPU_HZ / 50u) { return; }
    }
    u->DATA = b;
}

static LPUART_Type *rc_uart(uint8_t unit) { return unit == 0u ? AMR_RC0_LPUART : AMR_RC1_LPUART; }

/* Callback que algunas configuraciones del RTD exigen aunque no se use (nombre segun Config Tools) */
void Lpuart_Uart_Ip_Callback_Stub(const uint8 HwInstance, const Lpuart_Uart_Ip_EventType Event,
                                  const void *UserData)
{
    (void)HwInstance; (void)Event; (void)UserData;
}

/* ---------------- CAN ---------------- */
#if AMR_CAN_ENABLED
static Flexcan_Ip_StateType s_can_state;
static Flexcan_Ip_MsgBuffType s_rx_std, s_rx_ext;
static bool s_tx_busy;

static void can_arm_rx(uint8_t mb, Flexcan_Ip_MsgBuffType *buf)
{
    (void)FlexCAN_Ip_Receive(AMR_CAN_INST, mb, buf, TRUE);          /* TRUE = polling */
}

static void can_init(void)
{
    /* TJA1043 en modo normal: STB y EN en alto (UM12406 tabla 11) */
    Siul2_Dio_Ip_WritePin(AMR_CAN_STB_PORT, AMR_CAN_STB_PIN, 1u);
    Siul2_Dio_Ip_WritePin(AMR_CAN_EN_PORT, AMR_CAN_EN_PIN, 1u);

    (void)FlexCAN_Ip_Init(AMR_CAN_INST, &s_can_state, &AMR_CAN_CFG);
    /* aceptar todos los identificadores: mascara 0 en cada buzon de RX */
    (void)FlexCAN_Ip_SetRxMaskType(AMR_CAN_INST, FLEXCAN_RX_MASK_INDIVIDUAL);
    (void)FlexCAN_Ip_SetRxIndividualMask(AMR_CAN_INST, AMR_CAN_MB_RX_STD, 0u);
    (void)FlexCAN_Ip_SetRxIndividualMask(AMR_CAN_INST, AMR_CAN_MB_RX_EXT, 0u);
    Flexcan_Ip_DataInfoType std = { .msg_id_type = FLEXCAN_MSG_ID_STD, .data_length = 8u,
                                    .fd_enable = FALSE, .is_polling = TRUE, .is_remote = FALSE };
    Flexcan_Ip_DataInfoType ext = std;
    ext.msg_id_type = FLEXCAN_MSG_ID_EXT;
    (void)FlexCAN_Ip_ConfigRxMb(AMR_CAN_INST, AMR_CAN_MB_RX_STD, &std, 0u);
    (void)FlexCAN_Ip_ConfigRxMb(AMR_CAN_INST, AMR_CAN_MB_RX_EXT, &ext, 0u);
    (void)FlexCAN_Ip_SetStartMode(AMR_CAN_INST);                  /* sale del modo freeze */
    can_arm_rx(AMR_CAN_MB_RX_STD, &s_rx_std);
    can_arm_rx(AMR_CAN_MB_RX_EXT, &s_rx_ext);
}
#endif

/* ---------------- I2C (IMU) ----------------
 * API Lpi2c_Ip, VERIFICADO contra RTD 7.0.0 (I2c_TS_T40D34M70I0R0, S32DS 3.6.5):
 *   void Lpi2c_Ip_MasterInit(uint8 Instance, const Lpi2c_Ip_MasterConfigType *ConfigPtr)  (el estado es interno)
 *   Lpi2c_Ip_Master{Send,Receive}DataBlocking(Instance, uint8 *Buff, Size, SendStop, Timeout)
 * Las Blocking sondean el periferico ellas mismas: no hace falta IRQ aunque Config Tools diga USING_INTERRUPTS.
 * Timeout: el .c lo pasa por OsIf_MicrosToTicks -> microsegundos (el comentario del .h dice ms, no es asi).
 * Un NACK (IMU ausente) cierra la transferencia solo; un TIMEOUT (bus trabado) la deja ocupada, por eso
 * se reinicializa el periferico en ese caso. */
#if AMR_IMU_ENABLED
static void i2c_init(void)
{
    Lpi2c_Ip_MasterInit(AMR_IMU_I2C_INST, &AMR_IMU_I2C_CFG);
}

static bool i2c_ok(Lpi2c_Ip_StatusType st)
{
    if (st == LPI2C_IP_SUCCESS_STATUS) {
        return true;
    }
    if (st == LPI2C_IP_TIMEOUT_STATUS) {
        Lpi2c_Ip_MasterDeinit(AMR_IMU_I2C_INST);
        i2c_init();
    }
    return false;
}

bool hal_i2c_write(uint8_t addr7, const uint8_t *tx, uint32_t n)
{
    uint8 buf[8];                       /* el RTD pide uint8* no const; la IMU escribe 2 bytes */
    if (n == 0u || n > sizeof buf) {
        return false;
    }
    for (uint32_t i = 0u; i < n; i++) {
        buf[i] = tx[i];
    }
    Lpi2c_Ip_MasterSetSlaveAddr(AMR_IMU_I2C_INST, addr7, FALSE);
    return i2c_ok(Lpi2c_Ip_MasterSendDataBlocking(AMR_IMU_I2C_INST, buf, n, TRUE, AMR_IMU_I2C_TIMEOUT));
}

bool hal_i2c_read_reg(uint8_t addr7, uint8_t reg, uint8_t *rx, uint32_t n)
{
    uint8 r = reg;
    Lpi2c_Ip_MasterSetSlaveAddr(AMR_IMU_I2C_INST, addr7, FALSE);
    if (!i2c_ok(Lpi2c_Ip_MasterSendDataBlocking(AMR_IMU_I2C_INST, &r, 1u, FALSE, AMR_IMU_I2C_TIMEOUT))) {
        return false;
    }
    return i2c_ok(Lpi2c_Ip_MasterReceiveDataBlocking(AMR_IMU_I2C_INST, rx, n, TRUE, AMR_IMU_I2C_TIMEOUT));
}
#else
bool hal_i2c_write(uint8_t addr7, const uint8_t *tx, uint32_t n) { (void)addr7; (void)tx; (void)n; return false; }
bool hal_i2c_read_reg(uint8_t addr7, uint8_t reg, uint8_t *rx, uint32_t n)
{
    (void)addr7; (void)reg; (void)rx; (void)n; return false;
}
#endif

/* ---------------- interfaz ---------------- */
void hal_init(void)
{
    DEMCR |= (1u << 24);          /* TRCENA */
    DWT_CYCCNT = 0;
    DWT_CTRL |= 1u;               /* CYCCNTENA */
    s_last_cyc = DWT_CYCCNT;

    Lpuart_Uart_Ip_Init(AMR_NUC_LPUART_INST, &AMR_NUC_LPUART_CFG);
    uart_enable(AMR_NUC_LPUART);
#if AMR_FIRMWARE_MODE == AMR_MODE_RUN && AMR_NUC_BAUD != 0
    g_nuc_baud = uart_set_baud(AMR_NUC_LPUART_INST, AMR_NUC_LPUART, AMR_NUC_BAUD);
#endif
    Lpuart_Uart_Ip_Init(AMR_RC0_LPUART_INST, &AMR_RC0_LPUART_CFG);
    uart_enable(AMR_RC0_LPUART);
#if AMR_RC1_LPUART_INST != AMR_RC0_LPUART_INST
    Lpuart_Uart_Ip_Init(AMR_RC1_LPUART_INST, &AMR_RC1_LPUART_CFG);
    uart_enable(AMR_RC1_LPUART);
#endif
#if AMR_CAN_ENABLED
    can_init();
#endif
#if AMR_IMU_ENABLED
    i2c_init();
#endif
}

uint32_t hal_nuc_read(uint8_t *buf, uint32_t max)
{
    uint32_t n = 0;
    nuc_pump();
    while (n < max && s_rxq_tail != s_rxq_head) {
        buf[n++] = s_rxq[s_rxq_tail];
        s_rxq_tail = (s_rxq_tail + 1u) % NUC_RXQ_SIZE;
    }
    return n;
}

void hal_nuc_write(const uint8_t *buf, uint32_t len)
{
    /* 46 B a 500000 baud = 0.9 ms bloqueado; a 115200 son 4 ms. Aceptable en un lazo de 10 ms */
    for (uint32_t i = 0; i < len; i++) { uart_putc(AMR_NUC_LPUART, buf[i]); }
}

void hal_rc_send(uint8_t unit, const uint8_t *tx, uint32_t tx_len)
{
    LPUART_Type *u = rc_uart(unit);
    uint8_t junk;
    while (uart_getc(u, &junk)) { }                         /* descarta respuestas viejas */
    for (uint32_t i = 0; i < tx_len; i++) { uart_putc(u, tx[i]); }
    while (!(u->STAT & LPUART_STAT_TC_MASK)) { nuc_pump(); }   /* espera a que salga el ultimo bit */
}

uint32_t hal_rc_recv(uint8_t unit, uint8_t *byte, uint32_t timeout_ms)
{
    LPUART_Type *u = rc_uart(unit);
    const uint32_t t0 = hal_millis();
    for (;;) {
        if (uart_getc(u, byte)) { return 1u; }
        nuc_pump();
        if ((uint32_t)(hal_millis() - t0) > timeout_ms) { return 0u; }
    }
}

bool hal_can_send(const amr_can_frame_t *f)
{
#if AMR_CAN_ENABLED
    if (s_tx_busy) {
        FlexCAN_Ip_MainFunctionWrite(AMR_CAN_INST, AMR_CAN_MB_TX);
        if (FlexCAN_Ip_GetTransferStatus(AMR_CAN_INST, AMR_CAN_MB_TX) == FLEXCAN_STATUS_BUSY) { return false; }
        s_tx_busy = false;
    }
    Flexcan_Ip_DataInfoType info = { .msg_id_type = f->ext ? FLEXCAN_MSG_ID_EXT : FLEXCAN_MSG_ID_STD,
                                     .data_length = f->dlc, .fd_enable = FALSE,
                                     .is_polling = TRUE, .is_remote = FALSE };
    if (FlexCAN_Ip_Send(AMR_CAN_INST, AMR_CAN_MB_TX, &info, f->id, f->data) != FLEXCAN_STATUS_SUCCESS) {
        return false;
    }
    s_tx_busy = true;
    return true;
#else
    (void)f;
    return false;
#endif
}

bool hal_can_poll(amr_can_frame_t *f)
{
#if AMR_CAN_ENABLED
    if (s_tx_busy) {
        FlexCAN_Ip_MainFunctionWrite(AMR_CAN_INST, AMR_CAN_MB_TX);
        if (FlexCAN_Ip_GetTransferStatus(AMR_CAN_INST, AMR_CAN_MB_TX) != FLEXCAN_STATUS_BUSY) { s_tx_busy = false; }
    }
    const uint8_t mbs[2] = { AMR_CAN_MB_RX_STD, AMR_CAN_MB_RX_EXT };
    Flexcan_Ip_MsgBuffType *bufs[2] = { &s_rx_std, &s_rx_ext };
    for (int k = 0; k < 2; k++) {
        FlexCAN_Ip_MainFunctionRead(AMR_CAN_INST, mbs[k]);
        if (FlexCAN_Ip_GetTransferStatus(AMR_CAN_INST, mbs[k]) == FLEXCAN_STATUS_SUCCESS) {
            f->id = bufs[k]->msgId;
            f->ext = (k == 1);
            f->dlc = bufs[k]->dataLen > 8u ? 8u : (uint8_t)bufs[k]->dataLen;
            for (int i = 0; i < 8; i++) { f->data[i] = i < f->dlc ? bufs[k]->data[i] : 0u; }
            can_arm_rx(mbs[k], bufs[k]);
            return true;
        }
    }
#else
    (void)f;
#endif
    return false;
}

bool hal_estop_active(void)
{
#ifdef AMR_ESTOP_PORT
    return Siul2_Dio_Ip_ReadPin(AMR_ESTOP_PORT, AMR_ESTOP_PIN) == AMR_ESTOP_ACTIVE_LEVEL;
#else
    return false;
#endif
}

void hal_led(uint8_t idx, bool on)
{
    const uint8_t level = (on == (AMR_LED_ACTIVE_LEVEL != 0u)) ? 1u : 0u;
    switch (idx) {
#ifdef AMR_LED0_PORT
    case 0: Siul2_Dio_Ip_WritePin(AMR_LED0_PORT, AMR_LED0_PIN, level); break;
#endif
#ifdef AMR_LED1_PORT
    case 1: Siul2_Dio_Ip_WritePin(AMR_LED1_PORT, AMR_LED1_PIN, level); break;
#endif
#ifdef AMR_LED2_PORT
    case 2: Siul2_Dio_Ip_WritePin(AMR_LED2_PORT, AMR_LED2_PIN, level); break;
#endif
    default: break;
    }
}
