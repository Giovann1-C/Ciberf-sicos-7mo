/* Firmware del AMR corriendo en PC (pruebas sin la FRDM).
 *   ./amr_fw_sim [--link /tmp/amr_mcu] [--bringup]
 * Sin --bringup: modo marcha (protocolo binario con la NUC).
 * Con --bringup: consola de texto (se usa con tools/console.py o con "screen /tmp/amr_mcu 115200").
 * Parametros del motor simulado: SIM_K, SIM_TAU, SIM_DEADBAND (variables de entorno). */
#define _DEFAULT_SOURCE
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "amr_app.h"
#include "amr_hal.h"
#include "bringup.h"

void hal_posix_set_link(const char *path);
void hal_posix_cleanup(void);

static volatile sig_atomic_t g_run = 1;
static void on_sig(int s) { (void)s; g_run = 0; }

int main(int argc, char **argv)
{
    int bringup = 0;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--link") && i + 1 < argc) { hal_posix_set_link(argv[++i]); }
        else if (!strcmp(argv[i], "--bringup")) { bringup = 1; }
    }
    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);
    hal_init();
    if (bringup) { bringup_init(); } else { amr_app_init(); }
    uint32_t last_rep = hal_millis();
    while (g_run) {
        const uint32_t now = hal_millis();
        if (bringup) { bringup_step(now); } else { amr_app_step(now); }
        if (!bringup && now - last_rep >= 2000u) {
            last_rep = now;
            const amr_stats_t *s = amr_app_stats();
            fprintf(stderr, "[fw-sim] tramas ok=%u crc_err=%u CMD=%u flags=0x%X  w_ref=[%.2f %.2f %.2f %.2f] "
                    "w=[%.2f %.2f %.2f %.2f] duty=[%d %d %d %d] can tx=%u rx=%u\n",
                    s->frames_ok, s->crc_errors, s->cmd_count, s->flags,
                    (double)s->w_ref[0], (double)s->w_ref[1], (double)s->w_ref[2], (double)s->w_ref[3],
                    (double)s->w_meas[0], (double)s->w_meas[1], (double)s->w_meas[2], (double)s->w_meas[3],
                    s->duty[0], s->duty[1], s->duty[2], s->duty[3], s->can_tx, s->can_rx);
        }
        usleep(500);
    }
    hal_posix_cleanup();
    return 0;
}
