/* main.c del proyecto S32 Design Studio para la FRDM-A-S32K344.
 * Orden de arranque que ya funciono en tus proyectos: reloj -> pines -> perifericos.
 *
 * Modo (amr_config.h, AMR_FIRMWARE_MODE):
 *   AMR_MODE_BRINGUP (por defecto): consola de texto por el USB de la placa. Motores detenidos.
 *   AMR_MODE_RUN: protocolo binario con la NUC, watchdog y control de las 4 ruedas. */
#include "Clock_Ip.h"
#include "Siul2_Port_Ip.h"

#include "amr_app.h"
#include "amr_board.h"
#include "amr_config.h"
#include "amr_hal.h"
#include "bringup.h"

int main(void)
{
    (void)Clock_Ip_Init(&Clock_Ip_aClockConfig[0]);
    (void)Siul2_Port_Ip_Init(AMR_PINS_COUNT, AMR_PINS_CFG);
    hal_init();
#if AMR_FIRMWARE_MODE == AMR_MODE_BRINGUP
    bringup_init();
    for (;;) {
        bringup_step(hal_millis());
    }
#else
    amr_app_init();
    for (;;) {
        amr_app_step(hal_millis());
    }
#endif
}
