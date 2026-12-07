/*
 * eth_m05.c — M05: tabla CAM didáctica
 *
 * Basado en el ejemplo M05 del PDF. Lo que el PDF deja como comentario o
 * no cubre, aquí se implementa:
 *   1. Flooding real: devuelve la máscara de puertos (todos menos ingress).
 *   2. Broadcast/multicast (bit I/G = 1 en el primer octeto) siempre se
 *      inundan y NUNCA se aprenden como origen.
 *   3. Filtrado: si el destino está en el mismo puerto de entrada, la trama
 *      se descarta (en el PDF se reenviaría de vuelta por donde llegó).
 *   4. Tabla llena: se reemplaza la entrada más vieja (en el PDF la MAC
 *      nueva simplemente no se aprende y se inunda para siempre).
 *   5. Aging: entradas sin tráfico por CAM_AGE_S segundos se borran.
 */
#include "eth_m05.h"
#include <string.h>

static CamEntry cam[CAM_SIZE];

static bool mac_is_group(const uint8_t mac[6])
{
    return (mac[0] & 0x01U) != 0U;   /* incluye FF:FF:FF:FF:FF:FF */
}

static uint8_t all_ports_except(uint8_t ingress)
{
    uint8_t all = (uint8_t)((1U << CAM_NUM_PORTS) - 1U);
    return (uint8_t)(all & (uint8_t)~(1U << ingress));
}

static int cam_find(const uint8_t mac[6])
{
    for (uint8_t i = 0U; i < CAM_SIZE; i++) {
        if (cam[i].valid && (memcmp(cam[i].mac, mac, 6U) == 0)) {
            return (int)i;
        }
    }
    return -1;
}

static int cam_slot_for_new(void)
{
    int oldest = 0;
    for (uint8_t i = 0U; i < CAM_SIZE; i++) {
        if (!cam[i].valid) {
            return (int)i;
        }
        if (cam[i].last_seen_s < cam[oldest].last_seen_s) {
            oldest = (int)i;
        }
    }
    return oldest;   /* tabla llena: se recicla la más antigua */
}

void M05_Reset(void)
{
    memset(cam, 0, sizeof(cam));
}

void M05_Age(uint32_t now_s)
{
    for (uint8_t i = 0U; i < CAM_SIZE; i++) {
        if (cam[i].valid && ((now_s - cam[i].last_seen_s) > CAM_AGE_S)) {
            cam[i].valid = false;
        }
    }
}

CamDecision M05_LearnAndForward(uint8_t ingress, const uint8_t src[6],
                                const uint8_t dst[6], uint32_t now_s)
{
    CamDecision d;
    int dst_i;

    M05_Age(now_s);

    /* 1) Aprendizaje: solo MAC unicast como origen. */
    if (!mac_is_group(src)) {
        int src_i = cam_find(src);
        if (src_i < 0) {
            src_i = cam_slot_for_new();
            memcpy(cam[src_i].mac, src, 6U);
            cam[src_i].valid = true;
        }
        cam[src_i].port = ingress;          /* también cubre "host se movió" */
        cam[src_i].last_seen_s = now_s;
    }

    /* 2) Reenvío. */
    dst_i = mac_is_group(dst) ? -1 : cam_find(dst);
    if (dst_i < 0) {
        d.action = CAM_FLOOD;
        d.egress_mask = all_ports_except(ingress);
    } else if (cam[dst_i].port == ingress) {
        d.action = CAM_FILTER;
        d.egress_mask = 0U;
    } else {
        d.action = CAM_UNICAST;
        d.egress_mask = (uint8_t)(1U << cam[dst_i].port);
    }
    return d;
}

uint8_t M05_Lookup(const uint8_t mac[6])
{
    int i = cam_find(mac);
    return (i < 0) ? PORT_NONE : cam[i].port;
}

uint8_t M05_Count(void)
{
    uint8_t n = 0U;
    for (uint8_t i = 0U; i < CAM_SIZE; i++) {
        if (cam[i].valid) {
            n++;
        }
    }
    return n;
}

const CamEntry *M05_Table(void)
{
    return cam;
}
