/*
 * eth_m05.h — M05: tabla CAM didáctica (aprendizaje MAC de un switch)
 *
 * Simulación en software: el S32K344 NO es un switch. Sirve para entender
 * qué hace un switch físico con cada trama que entra.
 */
#ifndef ETH_M05_H
#define ETH_M05_H

#include <stdbool.h>
#include <stdint.h>

#define CAM_SIZE       8U     /* entradas de la tabla */
#define CAM_NUM_PORTS  4U     /* puertos del switch simulado (máx. 8) */
#define CAM_AGE_S      300U   /* aging típico de un switch: 300 s */
#define PORT_NONE      0xFFU

typedef struct {
    uint8_t  mac[6];
    uint8_t  port;
    bool     valid;
    uint32_t last_seen_s;
} CamEntry;

/* Decisión de reenvío. egress_mask: bit i = enviar por el puerto i. */
typedef enum {
    CAM_FILTER = 0,   /* destino en el mismo puerto de entrada: se descarta */
    CAM_UNICAST,      /* destino conocido: un solo puerto */
    CAM_FLOOD         /* destino desconocido o broadcast/multicast */
} CamAction;

typedef struct {
    CamAction action;
    uint8_t   egress_mask;
} CamDecision;

void        M05_Reset(void);
CamDecision M05_LearnAndForward(uint8_t ingress, const uint8_t src[6],
                                const uint8_t dst[6], uint32_t now_s);
void        M05_Age(uint32_t now_s);
uint8_t     M05_Lookup(const uint8_t mac[6]);   /* puerto o PORT_NONE */
uint8_t     M05_Count(void);
const CamEntry *M05_Table(void);

#endif /* ETH_M05_H */
