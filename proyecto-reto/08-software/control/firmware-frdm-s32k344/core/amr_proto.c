#include "amr_proto.h"

#include <string.h>

uint16_t amr_crc16(const uint8_t *d, uint32_t n)
{
    uint16_t crc = 0xFFFFu;
    for (uint32_t i = 0; i < n; i++) {
        crc ^= (uint16_t)((uint16_t)d[i] << 8);
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

static void put_u16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void put_u32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}
static uint16_t get_u16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t get_u32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
/* float IEEE-754 de 32 bits, little-endian (Cortex-M7 y x86 lo son) */
static void put_f32(uint8_t *p, float f) { uint32_t u; memcpy(&u, &f, 4); put_u32(p, u); }
static float get_f32(const uint8_t *p) { uint32_t u = get_u32(p); float f; memcpy(&f, &u, 4); return f; }

uint32_t amr_encode(uint8_t type, const uint8_t *payload, uint8_t plen, uint8_t *out)
{
    out[0] = AMR_SYNC0;
    out[1] = AMR_SYNC1;
    out[2] = (uint8_t)(1u + plen);
    out[3] = type;
    if (plen) { memcpy(&out[4], payload, plen); }
    put_u16(&out[4 + plen], amr_crc16(&out[2], 2u + plen));
    return 6u + plen;
}

uint32_t amr_encode_state(const amr_state_t *s, uint8_t *out)
{
    uint8_t p[AMR_STATE_SIZE];
    put_u32(&p[0], s->t_ms);
    for (int i = 0; i < 4; i++) { put_f32(&p[4 + 4 * i], s->w[i]); }
    for (int i = 0; i < 4; i++) { put_u32(&p[20 + 4 * i], (uint32_t)s->ticks[i]); }
    put_u16(&p[36], s->flags);
    put_u16(&p[38], s->vbat_mv);
    return amr_encode(AMR_T_STATE, p, AMR_STATE_SIZE, out);
}

uint32_t amr_encode_imu(const amr_imu_t *m, uint8_t *out)
{
    uint8_t p[AMR_IMU_SIZE];
    put_u32(&p[0], m->t_ms);
    for (int i = 0; i < 4; i++) { put_u16(&p[4 + 2 * i], (uint16_t)m->quat[i]); }
    for (int i = 0; i < 3; i++) { put_u16(&p[12 + 2 * i], (uint16_t)m->gyro[i]); }
    for (int i = 0; i < 3; i++) { put_u16(&p[18 + 2 * i], (uint16_t)m->acc[i]); }
    for (int i = 0; i < 3; i++) { put_u16(&p[24 + 2 * i], (uint16_t)m->lia[i]); }
    p[30] = m->calib;
    p[31] = m->state;
    return amr_encode(AMR_T_IMU, p, AMR_IMU_SIZE, out);
}

uint32_t amr_encode_can(uint8_t type, uint32_t id, uint8_t dlc, const uint8_t data[8], uint8_t *out)
{
    uint8_t p[AMR_CAN_SIZE];
    put_u32(&p[0], id);
    p[4] = dlc > 8u ? 8u : dlc;
    memcpy(&p[5], data, 8);
    return amr_encode(type, p, AMR_CAN_SIZE, out);
}

bool amr_decode_cmd(const uint8_t *pl, uint8_t plen, amr_cmd_t *c)
{
    if (plen != AMR_CMD_SIZE) { return false; }
    c->seq = get_u16(&pl[0]);
    c->vx = get_f32(&pl[2]);
    c->vy = get_f32(&pl[6]);
    c->wz = get_f32(&pl[10]);
    /* rechaza NaN/Inf: una velocidad invalida no debe llegar a los motores */
    if (!(c->vx == c->vx) || !(c->vy == c->vy) || !(c->wz == c->wz)) { return false; }
    if (c->vx > 1e3f || c->vx < -1e3f || c->vy > 1e3f || c->vy < -1e3f ||
        c->wz > 1e3f || c->wz < -1e3f) { return false; }
    return true;
}

bool amr_decode_can(const uint8_t *pl, uint8_t plen, uint32_t *id, uint8_t *dlc, uint8_t data[8])
{
    if (plen != AMR_CAN_SIZE) { return false; }
    *id = get_u32(&pl[0]);
    *dlc = pl[4] > 8u ? 8u : pl[4];
    memcpy(data, &pl[5], 8);
    return true;
}

void amr_parser_init(amr_parser_t *p) { memset(p, 0, sizeof(*p)); }

bool amr_parser_byte(amr_parser_t *p, uint8_t b, uint8_t *type,
                     const uint8_t **payload, uint8_t *plen)
{
    /* estado implicito por p->n: 0 espera AA, 1 espera 55, 2 len, luego cuerpo + CRC */
    if (p->n == 0u) {
        if (b == AMR_SYNC0) { p->buf[p->n++] = b; }
        return false;
    }
    if (p->n == 1u) {
        if (b == AMR_SYNC1) { p->buf[p->n++] = b; }
        else { p->n = (b == AMR_SYNC0) ? 1u : 0u; }
        return false;
    }
    if (p->n == 2u) {
        if (b < 1u || b > AMR_MAX_PAYLOAD + 1u) {
            p->length_errors++;
            p->n = (b == AMR_SYNC0) ? 1u : 0u;
            if (p->n) { p->buf[0] = b; }
            return false;
        }
    }
    p->buf[p->n++] = b;
    const uint16_t len = p->buf[2];
    const uint16_t total = (uint16_t)(2u + 1u + len + 2u);
    if (p->n < total) { return false; }

    p->n = 0;
    const uint16_t rx = get_u16(&p->buf[3 + len]);
    if (amr_crc16(&p->buf[2], 1u + len) != rx) {
        p->crc_errors++;
        return false;
    }
    p->frames_ok++;
    *type = p->buf[3];
    *payload = &p->buf[4];
    *plen = (uint8_t)(len - 1u);
    return true;
}
