/*
 * eth_m03_raw.c — M03 con la API raw de lwIP.
 *
 * Sockets (PDF) vs raw (aquí):
 *   socket/bind/listen  ->  tcp_new / tcp_bind / tcp_listen
 *   accept() bloqueante ->  callback tcp_accept()
 *   recv()  bloqueante  ->  callback tcp_recv() con un pbuf
 *   send()              ->  tcp_write() + tcp_output()
 *   sendto() UDP        ->  udp_sendto() con un pbuf
 * Sin RTOS no se puede bloquear: el stack llama a estas funciones cuando
 * llega algo, desde ethernetif_gmac_poll() en el lazo principal.
 */
#include "eth_m03_raw.h"
#include "eth_lab_config.h"
#include "lwip/tcp.h"
#include "lwip/udp.h"
#include "lwip/ip_addr.h"
#include <stdio.h>
#include <string.h>

#define LAB_IP4_SET(addr, ...)  IP4_ADDR(addr, __VA_ARGS__)

static uint32_t s_clients, s_bytes;
static struct udp_pcb *s_udp;

/* ------------------------------ TCP echo ------------------------------ */

static void echo_close(struct tcp_pcb *pcb)
{
    tcp_arg(pcb, NULL);
    tcp_recv(pcb, NULL);
    tcp_err(pcb, NULL);
    if (tcp_close(pcb) != ERR_OK) {
        tcp_abort(pcb);
    }
}

static err_t echo_recv(void *arg, struct tcp_pcb *pcb, struct pbuf *p, err_t err)
{
    (void)arg;
    if (p == NULL) {                 /* el cliente cerró (FIN) */
        echo_close(pcb);
        return ERR_OK;
    }
    if (err != ERR_OK) {
        pbuf_free(p);
        return err;
    }
    /* Si no cabe en el buffer de envío, se rechaza: lwIP vuelve a entregar
     * este mismo pbuf más tarde (control de flujo sin perder datos). */
    if (tcp_sndbuf(pcb) < p->tot_len) {
        return ERR_MEM;
    }
    for (struct pbuf *q = p; q != NULL; q = q->next) {
        if (tcp_write(pcb, q->payload, q->len, TCP_WRITE_FLAG_COPY) != ERR_OK) {
            break;
        }
    }
    (void)tcp_output(pcb);
    tcp_recved(pcb, p->tot_len);     /* abre la ventana de recepción */
    s_bytes += p->tot_len;
    pbuf_free(p);
    return ERR_OK;
}

static void echo_err(void *arg, err_t err)
{
    (void)arg;
    (void)err;                       /* el pcb ya fue liberado por lwIP */
}

static err_t echo_accept(void *arg, struct tcp_pcb *newpcb, err_t err)
{
    (void)arg;
    if ((err != ERR_OK) || (newpcb == NULL)) {
        return ERR_VAL;
    }
    s_clients++;
    tcp_recv(newpcb, echo_recv);
    tcp_err(newpcb, echo_err);
    return ERR_OK;
}

err_t M03_TcpEchoStart(uint16_t port)
{
    struct tcp_pcb *pcb = tcp_new_ip_type(IPADDR_TYPE_V4);
    struct tcp_pcb *lpcb;
    err_t e;

    if (pcb == NULL) {
        return ERR_MEM;
    }
    e = tcp_bind(pcb, IP_ANY_TYPE, port);
    if (e != ERR_OK) {
        tcp_abort(pcb);
        return e;
    }
    lpcb = tcp_listen(pcb);          /* libera pcb y devuelve uno "listen" */
    if (lpcb == NULL) {
        return ERR_MEM;
    }
    tcp_accept(lpcb, echo_accept);
    return ERR_OK;
}

/* ---------------------------- UDP telemetría ---------------------------- */

err_t M03_UdpTelemetrySend(uint32_t seq, int32_t temp_c10)
{
    ip_addr_t dst;
    struct pbuf *p;
    char msg[64];
    int n;
    err_t e;

    if (s_udp == NULL) {
        s_udp = udp_new_ip_type(IPADDR_TYPE_V4);
        if (s_udp == NULL) {
            return ERR_MEM;
        }
    }
    /* Mismo formato que el PDF, con número de secuencia para ver pérdidas.
     * Temperatura en décimas (entero): newlib-nano no imprime %f. */
    n = snprintf(msg, sizeof(msg), "S32K344,seq=%lu,temperature=%ld.%ld",
                 (unsigned long)seq, (long)(temp_c10 / 10),
                 (long)((temp_c10 < 0 ? -temp_c10 : temp_c10) % 10));
    if ((n <= 0) || (n >= (int)sizeof(msg))) {
        return ERR_VAL;
    }
    p = pbuf_alloc(PBUF_TRANSPORT, (u16_t)n, PBUF_RAM);
    if (p == NULL) {
        return ERR_MEM;
    }
    memcpy(p->payload, msg, (size_t)n);
    LAB_IP4_SET(ip_2_ip4(&dst), LAB_PC_IP);
    IP_SET_TYPE_VAL(dst, IPADDR_TYPE_V4);
    e = udp_sendto(s_udp, p, &dst, LAB_UDP_TELEM_PORT);
    pbuf_free(p);
    return e;
}

uint32_t M03_TcpClientsServed(void) { return s_clients; }
uint32_t M03_TcpBytesEchoed(void)   { return s_bytes; }
