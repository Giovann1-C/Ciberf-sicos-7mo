#include "roboclaw.h"

#include "amr_config.h"
#include "amr_hal.h"

uint16_t rc_crc16(const uint8_t *d, uint32_t n)
{
    uint16_t crc = 0;
    for (uint32_t i = 0; i < n; i++) {
        crc ^= (uint16_t)((uint16_t)d[i] << 8);
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

static rc_diag_t D[AMR_RC_UNITS];
static const rc_diag_t D_EMPTY;

const rc_diag_t *rc_diag(uint8_t unit) { return unit < AMR_RC_UNITS ? &D[unit] : &D_EMPTY; }
void rc_diag_reset(void) { for (uint32_t u = 0; u < AMR_RC_UNITS; u++) { D[u] = D_EMPTY; } }

/* Registra el resultado de una transaccion. Devuelve true si fue buena. */
static bool note(uint8_t unit, uint8_t cmd, uint8_t err, uint32_t n, const uint8_t *rx)
{
    if (unit >= AMR_RC_UNITS) { return err == RC_E_NONE; }
    rc_diag_t *d = &D[unit];
    switch (err) {
    case RC_E_NONE:    d->ok++;      return true;
    case RC_E_TIMEOUT: d->timeout++; break;
    case RC_E_PARTIAL: d->partial++; break;
    case RC_E_CRC:     d->crc++;     break;
    default:           d->nack++;    break;
    }
    d->last_err = err;
    d->last_cmd = cmd;
    d->last_n = (uint8_t)(n > 255u ? 255u : n);
    d->last_b0 = n > 0u ? rx[0] : 0u;
    return false;
}

static uint8_t len_err(uint32_t n) { return n == 0u ? (uint8_t)RC_E_TIMEOUT : (uint8_t)RC_E_PARTIAL; }

/* transaccion: manda tx y espera exactamente rx_len bytes. Devuelve los recibidos. */
static uint32_t xfer(uint8_t unit, const uint8_t *tx, uint32_t tx_len, uint8_t *rx, uint32_t rx_len)
{
    hal_rc_send(unit, tx, tx_len);
    uint32_t n = 0;
    while (n < rx_len && hal_rc_recv(unit, &rx[n], AMR_RC_TIMEOUT_MS) == 1u) { n++; }
    return n;
}

/* El CRC de la respuesta cubre lo enviado (direccion + comando) mas los datos recibidos. */
static bool reply_crc_ok(const uint8_t *tx, uint32_t tx_len, const uint8_t *rx, uint32_t data_len)
{
    uint8_t all[16];
    uint32_t n = 0;
    for (uint32_t i = 0; i < tx_len && n < sizeof(all); i++) { all[n++] = tx[i]; }
    for (uint32_t i = 0; i < data_len && n < sizeof(all); i++) { all[n++] = rx[i]; }
    const uint16_t got = (uint16_t)((rx[data_len] << 8) | rx[data_len + 1]);
    return rc_crc16(all, n) == got;
}

bool rc_read_encoder(uint8_t unit, uint8_t addr, uint8_t motor, int32_t *count)
{
    const uint8_t tx[2] = { addr, (uint8_t)(motor == 2u ? 17u : 16u) };
    uint8_t rx[7];
    const uint32_t n = xfer(unit, tx, 2, rx, 7);
    if (n != 7u) { return note(unit, tx[1], len_err(n), n, rx); }
    if (!reply_crc_ok(tx, 2, rx, 5)) { return note(unit, tx[1], RC_E_CRC, n, rx); }
    (void)note(unit, tx[1], RC_E_NONE, n, rx);
    *count = (int32_t)(((uint32_t)rx[0] << 24) | ((uint32_t)rx[1] << 16) |
                       ((uint32_t)rx[2] << 8) | rx[3]);
    return true;
}

bool rc_duty_m1m2(uint8_t unit, uint8_t addr, int16_t d1, int16_t d2)
{
    uint8_t tx[8] = { addr, 34u,
                      (uint8_t)((uint16_t)d1 >> 8), (uint8_t)d1,
                      (uint8_t)((uint16_t)d2 >> 8), (uint8_t)d2, 0, 0 };
    const uint16_t crc = rc_crc16(tx, 6);
    tx[6] = (uint8_t)(crc >> 8);
    tx[7] = (uint8_t)crc;
    uint8_t ack = 0;
    const uint32_t n = xfer(unit, tx, 8, &ack, 1);
    if (n != 1u) { return note(unit, 34u, RC_E_TIMEOUT, n, &ack); }
    return note(unit, 34u, ack == 0xFFu ? (uint8_t)RC_E_NONE : (uint8_t)RC_E_NACK, n, &ack);
}

bool rc_read_main_battery(uint8_t unit, uint8_t addr, uint16_t *decivolts)
{
    const uint8_t tx[2] = { addr, 24u };
    uint8_t rx[4];
    const uint32_t n = xfer(unit, tx, 2, rx, 4);
    if (n != 4u) { return note(unit, 24u, len_err(n), n, rx); }
    if (!reply_crc_ok(tx, 2, rx, 2)) { return note(unit, 24u, RC_E_CRC, n, rx); }
    (void)note(unit, 24u, RC_E_NONE, n, rx);
    *decivolts = (uint16_t)((rx[0] << 8) | rx[1]);
    return true;
}

bool rc_read_version(uint8_t unit, uint8_t addr, char ver[49])
{
    const uint8_t tx[2] = { addr, 21u };
    uint8_t all[2 + 49 + 2];
    uint32_t n = 0;
    all[n++] = tx[0];
    all[n++] = tx[1];
    hal_rc_send(unit, tx, 2);
    uint32_t len = 0;
    for (;;) {
        uint8_t b;
        if (hal_rc_recv(unit, &b, AMR_RC_TIMEOUT_MS * 4u) != 1u) { ver[len] = 0; return false; }
        all[n++] = b;
        if (len < 48u) { ver[len++] = (char)b; }
        if (b == 0u || n >= 2u + 49u) { break; }
    }
    ver[len < 49u ? len : 48u] = 0;
    uint8_t c[2];
    if (hal_rc_recv(unit, &c[0], AMR_RC_TIMEOUT_MS) != 1u || hal_rc_recv(unit, &c[1], AMR_RC_TIMEOUT_MS) != 1u) {
        return false;
    }
    return rc_crc16(all, n) == (uint16_t)((c[0] << 8) | c[1]);
}
