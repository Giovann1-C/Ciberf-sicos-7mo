/* I2C maestro en el LPI2C1, por registros. Mismo codigo que la prueba del 2026-11-24
 * (C:\S32Workspace\_respaldos\prueba_imu_main_2026-11-24.c).
 * 2026-11-28: cada espera llama hal_nuc_poll() para no perder bytes de la NUC mientras se lee la IMU
 * (sin esto saltaba el watchdog por segundos: las tramas CMD llegaban cortadas). */
#include "hal_i2c_s32k3.h"
#include "S32K344.h"
#include "amr_hal.h"     /* hal_millis */

#define I2C               IP_LPI2C_1

/* Comandos del registro MTDR */
#define CMD_TX            0u      /* transmitir DATA */
#define CMD_RX            1u      /* recibir DATA + 1 bytes */
#define CMD_STOP          2u      /* condicion de STOP */
#define CMD_START         4u      /* (repeated) START y transmitir la direccion en DATA */

#define MSR_ERR_FLAGS     (LPI2C_MSR_NDF_MASK | LPI2C_MSR_ALF_MASK | LPI2C_MSR_FEF_MASK | LPI2C_MSR_PLTF_MASK)
#define MSR_W1C_FLAGS     (LPI2C_MSR_EPF_MASK | LPI2C_MSR_SDF_MASK | MSR_ERR_FLAGS)

static uint32_t s_txfifo;         /* palabras del FIFO de transmision */

/* Reloj del LPI2C1: 40 MHz. PRESCALE = 0.
 *   SCL bajo  = (CLKLO + 1) / 40 MHz = 60 ciclos = 1.5 us   (fast mode: minimo 1.3 us)
 *   SCL alto  = (CLKHI + 1 + latencia) / 40 MHz >= 0.9 us   (minimo 0.6 us)
 *   Periodo ~ (CLKLO + CLKHI + 2 + latencia) ciclos ~ 108 ciclos -> ~370 kHz (la latencia depende del bus).
 *   SETHOLD = 28 -> 0.725 us (minimo 0.6 us); DATAVD = 14 -> 0.375 us (maximo 0.9 us).
 *   Filtro de picos de 2 ciclos (50 ns) en SCL y SDA. PINCFG = 0: 2 pines en drenaje abierto. */
void hal_i2c_init(void)
{
    I2C->MCR = LPI2C_MCR_RST_MASK;
    I2C->MCR = 0u;
    I2C->MCFGR1 = LPI2C_MCFGR1_PRESCALE(0u) | LPI2C_MCFGR1_PINCFG(0u);
    I2C->MCFGR2 = LPI2C_MCFGR2_FILTSCL(2u) | LPI2C_MCFGR2_FILTSDA(2u) | LPI2C_MCFGR2_BUSIDLE(0u);
    I2C->MCCR0 = LPI2C_MCCR0_CLKLO(59u) | LPI2C_MCCR0_CLKHI(35u) |
                 LPI2C_MCCR0_SETHOLD(28u) | LPI2C_MCCR0_DATAVD(14u);
    I2C->MFCR = 0u;
    I2C->MSR = MSR_W1C_FLAGS;
    I2C->MCR = LPI2C_MCR_MEN_MASK | LPI2C_MCR_DBGEN_MASK;
    s_txfifo = 1u << (I2C->PARAM & LPI2C_PARAM_MTXFIFO_MASK);
}

/* Despues de un error: vaciar FIFOs, limpiar banderas y, si el bus sigue ocupado, mandar STOP. */
static void i2c_recover(void)
{
    uint32_t t0;

    I2C->MSR = MSR_W1C_FLAGS;
    I2C->MCR |= LPI2C_MCR_RTF_MASK | LPI2C_MCR_RRF_MASK;
    if ((I2C->MSR & LPI2C_MSR_MBF_MASK) != 0u) {
        I2C->MTDR = LPI2C_MTDR_CMD(CMD_STOP);
        t0 = hal_millis();
        while ((I2C->MSR & LPI2C_MSR_SDF_MASK) == 0u && (uint32_t)(hal_millis() - t0) < 2u) {
            hal_nuc_poll();
        }
    }
    I2C->MSR = MSR_W1C_FLAGS;
}

/* Mete una palabra al FIFO de transmision, esperando lugar. */
static bool i2c_push(uint32_t cmd, uint32_t data)
{
    const uint32_t t0 = hal_millis();
    while ((I2C->MFSR & LPI2C_MFSR_TXCOUNT_MASK) >= s_txfifo) {
        hal_nuc_poll();
        if ((I2C->MSR & MSR_ERR_FLAGS) != 0u || (uint32_t)(hal_millis() - t0) >= HAL_I2C_TIMEOUT_MS) {
            return false;
        }
    }
    I2C->MTDR = LPI2C_MTDR_CMD(cmd) | LPI2C_MTDR_DATA(data);
    return true;
}

/* Espera el STOP. Falla si hubo NACK u otro error, o si se acabo el tiempo. */
static bool i2c_finish(void)
{
    const uint32_t t0 = hal_millis();
    for (;;) {
        hal_nuc_poll();
        const uint32_t msr = I2C->MSR;
        if ((msr & MSR_ERR_FLAGS) != 0u) {
            return false;
        }
        if ((msr & LPI2C_MSR_SDF_MASK) != 0u) {
            return true;
        }
        if ((uint32_t)(hal_millis() - t0) >= HAL_I2C_TIMEOUT_MS) {
            return false;
        }
    }
}

bool hal_i2c_probe(uint8_t addr)
{
    bool ok;

    I2C->MSR = MSR_W1C_FLAGS;
    ok = i2c_push(CMD_START, (uint32_t)addr << 1) && i2c_push(CMD_STOP, 0u) && i2c_finish();
    if (!ok) {
        i2c_recover();
    }
    return ok;
}

bool hal_i2c_write_reg(uint8_t addr, uint8_t reg, uint8_t val)
{
    bool ok;

    I2C->MSR = MSR_W1C_FLAGS;
    ok = i2c_push(CMD_START, (uint32_t)addr << 1) && i2c_push(CMD_TX, reg) &&
         i2c_push(CMD_TX, val) && i2c_push(CMD_STOP, 0u) && i2c_finish();
    if (!ok) {
        i2c_recover();
    }
    return ok;
}

bool hal_i2c_read_regs(uint8_t addr, uint8_t reg, uint8_t *buf, uint32_t n)
{
    uint32_t i = 0u;
    uint32_t t0;
    bool ok;

    I2C->MSR = MSR_W1C_FLAGS;
    ok = i2c_push(CMD_START, (uint32_t)addr << 1) && i2c_push(CMD_TX, reg) &&
         i2c_push(CMD_START, ((uint32_t)addr << 1) | 1u) && i2c_push(CMD_RX, n - 1u) &&
         i2c_push(CMD_STOP, 0u);

    t0 = hal_millis();
    while (ok && i < n) {
        hal_nuc_poll();
        const uint32_t d = I2C->MRDR;
        if ((d & LPI2C_MRDR_RXEMPTY_MASK) == 0u) {
            buf[i++] = (uint8_t)d;
        } else if ((I2C->MSR & MSR_ERR_FLAGS) != 0u || (uint32_t)(hal_millis() - t0) >= HAL_I2C_TIMEOUT_MS) {
            ok = false;
        }
    }
    ok = ok && i2c_finish();
    if (!ok) {
        i2c_recover();
    }
    return ok;
}
