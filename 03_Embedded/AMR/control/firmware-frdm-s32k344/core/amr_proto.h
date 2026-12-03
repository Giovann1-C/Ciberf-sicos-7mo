/* Protocolo serie NUC <-> FRDM (igual a amr_bridge/protocol.py de la NUC).
 *
 * Trama:  0xAA 0x55 | len u8 | tipo u8 | payload | CRC16 (little-endian)
 *   len = 1 + bytes de payload; CRC-16/CCITT-FALSE (poli 0x1021, inicio 0xFFFF)
 *   sobre [len, tipo, payload...]. Todo little-endian.
 *
 *   0x01 CMD     NUC->MCU  seq u16, vx f32, vy f32, wz f32                     14 B
 *   0x02 STATE   MCU->NUC  t_ms u32, w[4] f32, ticks[4] i32, flags u16, vbat u16 40 B
 *   0x10 CAN_TX  NUC->MCU  id u32 (bit 31 = extendido), dlc u8, data[8]       13 B
 *   0x11 CAN_RX  MCU->NUC  id u32 (bit 31 = extendido), dlc u8, data[8]       13 B
 *   0x12 IMU     MCU->NUC  t_ms u32, quat i16[4] (w,x,y,z; 1/16384), gyro i16[3] (1/16 dps),
 *                          acc i16[3] (1/100 m/s^2, con gravedad), lia i16[3] (sin gravedad),
 *                          calib u8 (sys<<6|gyr<<4|acc<<2|mag), estado u8 (0 ausente,1 inicia,2 ok)  32 B
 *                Es una trama NUEVA: STATE no cambia, y un puente que no la conozca la ignora.
 */
#ifndef AMR_PROTO_H
#define AMR_PROTO_H

#include <stdbool.h>
#include <stdint.h>

#include "imu.h"

#define AMR_SYNC0          0xAAu
#define AMR_SYNC1          0x55u
#define AMR_T_CMD          0x01u
#define AMR_T_STATE        0x02u
#define AMR_T_CAN_TX       0x10u
#define AMR_T_CAN_RX       0x11u
#define AMR_T_IMU          0x12u
#define AMR_IMU_SIZE       32u
#define AMR_MAX_PAYLOAD    64u
#define AMR_CMD_SIZE       14u
#define AMR_STATE_SIZE     40u
#define AMR_CAN_SIZE       13u
#define AMR_CAN_EXT_BIT    0x80000000u

#define AMR_FLAG_WATCHDOG  (1u << 0)
#define AMR_FLAG_ESTOP     (1u << 1)
#define AMR_FLAG_FAULT     (1u << 2)
#define AMR_FLAG_CAN_ERR   (1u << 3)

typedef struct { uint16_t seq; float vx, vy, wz; } amr_cmd_t;
typedef struct {
    uint32_t t_ms; float w[4]; int32_t ticks[4]; uint16_t flags; uint16_t vbat_mv;
} amr_state_t;

typedef struct {
    uint8_t  buf[3 + AMR_MAX_PAYLOAD + 1 + 2];
    uint16_t n;
    uint32_t crc_errors, length_errors, frames_ok;
} amr_parser_t;

uint16_t amr_crc16(const uint8_t *d, uint32_t n);

/* Arman una trama completa en out (tamano >= 6 + payload). Devuelven su longitud. */
uint32_t amr_encode(uint8_t type, const uint8_t *payload, uint8_t plen, uint8_t *out);
uint32_t amr_encode_state(const amr_state_t *s, uint8_t *out);
uint32_t amr_encode_imu(const amr_imu_t *m, uint8_t *out);
uint32_t amr_encode_can(uint8_t type, uint32_t id_with_ext_bit, uint8_t dlc,
                        const uint8_t data[8], uint8_t *out);

bool amr_decode_cmd(const uint8_t *payload, uint8_t plen, amr_cmd_t *c);
bool amr_decode_can(const uint8_t *payload, uint8_t plen, uint32_t *id, uint8_t *dlc, uint8_t data[8]);

/* Parser por bytes: devuelve true cuando hay una trama valida; tipo y payload por puntero
 * (el payload apunta dentro del buffer del parser, valido hasta el siguiente byte). */
void amr_parser_init(amr_parser_t *p);
bool amr_parser_byte(amr_parser_t *p, uint8_t b, uint8_t *type,
                     const uint8_t **payload, uint8_t *plen);

#endif
