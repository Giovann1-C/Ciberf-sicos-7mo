/* Consola de bring-up: comandos de texto por el mismo puerto que luego usa la NUC.
 * Sirve para ir de lo basico (el RoboClaw contesta) al PI de cada rueda, con seguridad.
 *
 *   help                 lista de comandos
 *   ver | bat            version y bateria de los RoboClaw (prueba el cableado y el baud)
 *   enc | encw S         ticks de las 4 ruedas, una vez o durante S segundos (gira a mano)
 *   duty W D             rueda W (0..3) con duty D; se apaga en 1.5 s si no lo renuevas
 *   stop                 todos los motores a 0 (cualquier tecla tambien)
 *   step W D MS          escalon de duty, registra CSV: sirve para identificar el motor
 *   pid W REF MS         lazo PI a REF rad/s, registra CSV
 *   gains [kp ki kff db] ver o cambiar ganancias del PI (en RAM)
 *   sign W SM SE         signo del motor y del encoder de la rueda W (+1 / -1)
 *   limit D              tope de |duty| de esta consola
 *   map                  signos actuales y limites
 */
#ifndef BRINGUP_H
#define BRINGUP_H

#include <stdint.h>

void bringup_init(void);
void bringup_step(uint32_t now_ms);

#endif
