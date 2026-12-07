/*
 * gripper.c - Gripper del cobot MoMa (ver gripper.h).
 *
 * Cierre: avanza en pasos de 2 us vigilando el sensor de fuerza (F = lectura - tara).
 *
 * Histeresis (dos umbrales, U arriba y U-H abajo) y confirmacion por lecturas seguidas:
 *
 *   F ^
 *     |        AGARRADO (quieto)
 *   U +---------------------------  F >= U  durante 3 lecturas -> AGARRADO (deja de cerrar)
 *     |     banda de histeresis       (no cambia nada: el ruido no lo hace "bailar")
 * U-H +---------------------------  F <  U-H durante 3 lecturas -> REAPRETANDO (cierra lento
 *     |                                hasta volver a U; maximo REAPRIETE_MAX_US mas)
 * U/3 +---------------------------  F <  U/3 durante 3 lecturas -> PIEZA_PERDIDA (se queda quieto)
 *     +---------------------------> t
 *
 * Una lectura suelta (ruido del servo) nunca cambia el estado.
 */
#include <stdio.h>
#include <string.h>

#include "gripper.h"

#include "Emios_Mcl_Ip.h"
#include "Emios_Mcl_Ip_Sa_PBcfg.h"
#include "Emios_Pwm_Ip.h"
#include "Emios_Pwm_Ip_Sa_PBcfg.h"
#include "Adc_Sar_Ip.h"
#include "Adc_Sar_Ip_PBcfg.h"

/* ===================== Hardware ===================== */
#define EMIOS_INSTANCIA     0U
#define SERVO_CANAL         1U          /* PTB13 */
#define TICKS_POR_US_X100   250U        /* eMIOS 160 MHz / 64 = 2.5 ticks/us */
#define ADC_INSTANCIA       ADCHWUNIT_0_INSTANCE
#define ADC_CANAL_FUERZA    0U          /* P0 -> PTD1 */
#define ADC_MUESTRAS        8U          /* promedio por lectura */
#define ADC_ESPERA_MAX      100000U     /* vueltas de espera por conversion */
#define ADC_MAX             4095U       /* 12 bits */

/* ===================== Servo (calibrado 2026-11-16) ===================== */
#define PULSO_MIN_US        500U        /* limite electrico del MG996R */
#define PULSO_MAX_US        2500U
#define ANGULO_MAX          180U
#define ANGULO_GRIP_MAX     81U         /* el gripper trabaja de 0 a 81 grados */
#define ABIERTO_US          556U        /* 5 grados */
#define CERRADO_US          1400U       /* 81 grados */

/* ===================== Movimiento ===================== */
#define GRIP_PERIODO_MS     8U          /* un paso (y una lectura del sensor) cada 8 ms */
#define PASO_US             10U         /* abrir y modo angulo: 1.25 us/ms */
#define PASO_CIERRE_US      2U          /* cierre lento: 844 us en ~3.4 s */
#define REAPRIETE_MAX_US    100U        /* re-apriete: maximo esto mas alla del primer contacto */
#define APRIETE_EXTRA_US    44U         /* V8: al detectar la pieza cierra esto mas (~4 grados, 11.1 us/grado; antes 22 = 2 grados) */

/* ===================== Sensor ===================== */
#define CONFIRMAR_LECTURAS  3U          /* lecturas seguidas para cambiar de estado (24 ms) */
#define HIST_DEF_DIV        4U          /* histeresis por defecto: H = U/4 */
#define PERDIDA_DIV         3U          /* F < U/3 -> pieza perdida */

typedef enum {
    G_ABIERTO = 0,
    G_ABRIENDO,
    G_CERRANDO,
    G_AGARRADO,
    G_REAPRETANDO,
    G_SIN_PIEZA,
    G_ANGULO,
    G_DETENIDO
} GripEstado;

static const char *const NOMBRE_ESTADO[] = {
    "ABIERTO", "ABRIENDO", "CERRANDO", "AGARRADO", "REAPRETANDO", "SIN_PIEZA", "ANGULO",
    "DETENIDO"
};

static Gripper_SalidaFn s_salida = 0;
static GripEstado s_estado = G_DETENIDO;
static uint32_t s_posUs = ABIERTO_US;
static uint32_t s_objetivoUs = ABIERTO_US;
static uint32_t s_umbral = ADC_MAX / 2U;     /* U: agarrar */
static uint32_t s_hist = ADC_MAX / 8U;       /* H: U-H = re-apretar */
static uint16_t s_tara = 0U;
static uint16_t s_fuerza = 0U;               /* ultima lectura, ya sin tara */
static uint32_t s_contactoUs = 0U;           /* posicion del primer contacto */
static uint8_t s_cuenta = 0U;                /* lecturas seguidas cumpliendo la condicion */
static uint8_t s_alLimite = 0U;              /* ya re-apreto todo lo permitido */
static uint8_t s_avisoLlegada = 0U;
static uint8_t s_listo = 0U;
static uint32_t s_ultimoPasoMs = 0U;

/* ===================== Salida ===================== */
static void Decir(const char *texto) {
    if (s_salida != 0) s_salida(texto);
}

/* ===================== Servo ===================== */
static uint32_t LimitarUs(uint32_t us) {
    if (us < PULSO_MIN_US) return PULSO_MIN_US;
    if (us > PULSO_MAX_US) return PULSO_MAX_US;
    return us;
}

static uint32_t AnguloAUs(uint32_t ang) {
    if (ang > ANGULO_MAX) ang = ANGULO_MAX;
    return PULSO_MIN_US + ang * (PULSO_MAX_US - PULSO_MIN_US) / ANGULO_MAX;
}

static uint32_t UsAAngulo(uint32_t us) {
    us = LimitarUs(us);
    return ((us - PULSO_MIN_US) * ANGULO_MAX + (PULSO_MAX_US - PULSO_MIN_US) / 2U)
           / (PULSO_MAX_US - PULSO_MIN_US);
}

static void ServoPonerUs(uint32_t us) {
    uint32_t ticks = LimitarUs(us) * TICKS_POR_US_X100 / 100U;
    (void)Emios_Pwm_Ip_SetDutyCycle(EMIOS_INSTANCIA, SERVO_CANAL, (uint16_t)ticks);
}

/* Avanza 'paso' us hacia 'objetivo'. Devuelve 1 si ya llego. */
static uint8_t ServoPasoHacia(uint32_t objetivo, uint32_t paso) {
    if (s_posUs < objetivo) {
        s_posUs = (objetivo - s_posUs > paso) ? s_posUs + paso : objetivo;
        ServoPonerUs(s_posUs);
    } else if (s_posUs > objetivo) {
        s_posUs = (s_posUs - objetivo > paso) ? s_posUs - paso : objetivo;
        ServoPonerUs(s_posUs);
    }
    return (s_posUs == objetivo) ? 1U : 0U;
}

/* ===================== Sensor de fuerza ===================== */
/* Promedio de ADC_MUESTRAS conversiones. Devuelve 0 si el ADC no termino. */
static uint8_t FuerzaLeerCruda(uint16_t *crudo) {
    uint32_t suma = 0U;
    uint32_t espera;
    uint8_t i;

    for (i = 0U; i < ADC_MUESTRAS; i++) {
        Adc_Sar_Ip_StartConversion(ADC_INSTANCIA, ADC_SAR_IP_CONV_CHAIN_NORMAL);
        espera = 0U;
        while ((Adc_Sar_Ip_GetStatusFlags(ADC_INSTANCIA) &
                ADC_SAR_IP_NOTIF_FLAG_NORMAL_ENDCHAIN) == 0U) {
            if (++espera >= ADC_ESPERA_MAX) return 0U;
        }
        Adc_Sar_Ip_ClearStatusFlags(ADC_INSTANCIA, ADC_SAR_IP_NOTIF_FLAG_NORMAL_ENDCHAIN);
        suma += Adc_Sar_Ip_GetConvData(ADC_INSTANCIA, ADC_CANAL_FUERZA);
    }
    *crudo = (uint16_t)(suma / ADC_MUESTRAS);
    return 1U;
}

static uint16_t SinTara(uint16_t crudo) {
    return (crudo > s_tara) ? (uint16_t)(crudo - s_tara) : 0U;
}

/* Umbral bajo de la histeresis (re-apretar). */
static uint32_t UmbralBajo(void) {
    return (s_hist < s_umbral) ? s_umbral - s_hist : 0U;
}

/* Umbral por defecto: mitad del rango sobre la tara; histeresis U/4. */
static void UmbralMitad(void) {
    s_umbral = (s_tara < ADC_MAX) ? (ADC_MAX - (uint32_t)s_tara) / 2U : 1U;
    if (s_umbral == 0U) s_umbral = 1U;
    s_hist = s_umbral / HIST_DEF_DIV;
}

/* Cuenta lecturas seguidas que cumplen 'condicion'. Devuelve 1 al llegar a CONFIRMAR_LECTURAS. */
static uint8_t Confirmar(uint8_t condicion) {
    if (!condicion) {
        s_cuenta = 0U;
        return 0U;
    }
    if (s_cuenta < CONFIRMAR_LECTURAS) s_cuenta++;
    return (s_cuenta >= CONFIRMAR_LECTURAS) ? 1U : 0U;
}

static void CambiarEstado(GripEstado nuevo) {
    s_estado = nuevo;
    s_cuenta = 0U;
}

/* ===================== Estado ===================== */
static void Detener(const char *motivo) {
    char txt[80];
    uint8_t enMovimiento = (s_estado == G_ABRIENDO || s_estado == G_CERRANDO ||
                            s_estado == G_REAPRETANDO || s_estado == G_ANGULO) ? 1U : 0U;

    s_objetivoUs = s_posUs;            /* el PWM se queda donde esta */
    if (!enMovimiento) return;
    CambiarEstado(G_DETENIDO);
    (void)snprintf(txt, sizeof(txt), "GRIP DETENIDO (%s) POS_US=%lu\n",
                   motivo, (unsigned long)s_posUs);
    Decir(txt);
}

static void AvisarAgarrado(void) {
    char txt[80];
    (void)snprintf(txt, sizeof(txt), "GRIP AGARRADO F=%u POS_US=%lu\n",
                   (unsigned)s_fuerza, (unsigned long)s_posUs);
    Decir(txt);
}

static void AvisarPerdida(const char *detalle) {
    char txt[80];
    (void)snprintf(txt, sizeof(txt), "GRIP PIEZA_PERDIDA F=%u%s\n", (unsigned)s_fuerza, detalle);
    Decir(txt);
}

static void Paso(void) {
    char txt[80];
    uint16_t crudo;

    if (!FuerzaLeerCruda(&crudo)) {
        Detener("SENSOR SIN RESPUESTA");
        Decir("GRIP_ERR SENSOR: EL ADC NO CONTESTA\n");
        return;
    }
    s_fuerza = SinTara(crudo);

    switch (s_estado) {
    case G_ABRIENDO:
        if (ServoPasoHacia(ABIERTO_US, PASO_US)) {
            CambiarEstado(G_ABIERTO);
            Decir("GRIP ABIERTO\n");
        }
        break;

    case G_CERRANDO:
        /* Mientras F >= U se queda quieto contando; si era ruido, sigue cerrando. */
        if (s_fuerza >= s_umbral) {
            if (Confirmar(1U)) {
                s_contactoUs = s_posUs;
                CambiarEstado(G_AGARRADO);
                AvisarAgarrado();
            }
        } else {
            (void)Confirmar(0U);
            if (ServoPasoHacia(CERRADO_US, PASO_CIERRE_US)) {
                CambiarEstado(G_SIN_PIEZA);
                Decir("GRIP SIN_PIEZA (LLEGO AL TOPE)\n");
            }
        }
        break;

    case G_AGARRADO:
        /* V8: apriete extra despues del contacto (lento, PASO_CIERRE_US cada 8 ms). */
        if (!s_alLimite) {
            uint32_t extra = s_contactoUs + APRIETE_EXTRA_US;
            if (extra > CERRADO_US) extra = CERRADO_US;
            if (s_posUs < extra) (void)ServoPasoHacia(extra, PASO_CIERRE_US);
        }
        /* Dentro de la banda U-H .. U no hace nada. */
        if (s_fuerza < s_umbral / PERDIDA_DIV) {
            if (Confirmar(1U)) {
                CambiarEstado(G_SIN_PIEZA);
                AvisarPerdida("");
            }
        } else if (!s_alLimite && Confirmar(s_fuerza < UmbralBajo())) {
            CambiarEstado(G_REAPRETANDO);
            (void)snprintf(txt, sizeof(txt), "GRIP REAPRETANDO F=%u (BAJO DE %lu)\n",
                           (unsigned)s_fuerza, (unsigned long)UmbralBajo());
            Decir(txt);
        }
        break;

    case G_REAPRETANDO:
        if (s_fuerza < s_umbral / PERDIDA_DIV) {
            if (Confirmar(1U)) {
                CambiarEstado(G_SIN_PIEZA);
                AvisarPerdida("");
            }
        } else if (s_fuerza >= s_umbral) {
            if (Confirmar(1U)) {
                CambiarEstado(G_AGARRADO);
                AvisarAgarrado();
            }
        } else {
            uint32_t limite = s_contactoUs + REAPRIETE_MAX_US;
            (void)Confirmar(0U);
            if (limite > CERRADO_US) limite = CERRADO_US;
            if (ServoPasoHacia(limite, PASO_CIERRE_US)) {
                /* No recupero la fuerza sin pasar del limite: se queda ahi y avisa. */
                CambiarEstado(G_AGARRADO);
                (void)snprintf(txt, sizeof(txt),
                               "GRIP REAPRIETE_AL_LIMITE F=%u POS_US=%lu\n",
                               (unsigned)s_fuerza, (unsigned long)s_posUs);
                Decir(txt);
                s_alLimite = 1U;       /* no vuelve a apretar mas hasta otro GRIP_CERRAR */
            }
        }
        break;

    case G_ANGULO:
        if (ServoPasoHacia(s_objetivoUs, PASO_US) && !s_avisoLlegada) {
            s_avisoLlegada = 1U;
            (void)snprintf(txt, sizeof(txt), "GRIP EN_POSICION ANG=%lu POS_US=%lu\n",
                           (unsigned long)UsAAngulo(s_posUs), (unsigned long)s_posUs);
            Decir(txt);
        }
        break;

    default:                           /* ABIERTO, SIN_PIEZA, DETENIDO: quieto */
        break;
    }
}

/* ===================== API ===================== */
uint8_t Gripper_Init(Gripper_SalidaFn salida) {
    char txt[80];
    uint16_t crudo = 0U;

    s_salida = salida;
    s_listo = 0U;

    if (Emios_Mcl_Ip_Init(EMIOS_INSTANCIA, &Emios_Mcl_Ip_Sa_0_Config) !=
        EMIOS_IP_COMMON_STATUS_SUCCESS) {
        Decir("GRIP_ERR INICIO: PWM (eMIOS0) NO ARRANCO; GRIPPER DESHABILITADO\n");
        return 0U;
    }
    Emios_Mcl_Ip_ConfigureGlobalTimebase(EMIOS_INSTANCIA, TRUE);
    Emios_Pwm_Ip_InitChannel(EMIOS_INSTANCIA, &Emios_Pwm_Ip_Sa_I0_Ch1);

    s_posUs = ABIERTO_US;              /* arranca ABIERTO */
    s_objetivoUs = ABIERTO_US;
    ServoPonerUs(s_posUs);

    if (Adc_Sar_Ip_Init(ADC_INSTANCIA, &AdcHwUnit_0) != ADC_SAR_IP_STATUS_SUCCESS ||
        Adc_Sar_Ip_DoCalibration(ADC_INSTANCIA) != ADC_SAR_IP_STATUS_SUCCESS ||
        !FuerzaLeerCruda(&crudo)) {
        s_estado = G_DETENIDO;
        Decir("GRIP_ERR INICIO: SENSOR (ADC0) NO ARRANCO; GRIPPER DESHABILITADO\n");
        return 0U;
    }
    s_tara = crudo;                    /* tara con los dedos abiertos */
    UmbralMitad();
    CambiarEstado(G_ABIERTO);
    s_listo = 1U;

    (void)snprintf(txt, sizeof(txt), "GRIP LISTO TARA=%u U=%lu H=%lu\n",
                   (unsigned)s_tara, (unsigned long)s_umbral, (unsigned long)s_hist);
    Decir(txt);
    return 1U;
}

void Gripper_Servicio(uint32_t ahoraMs) {
    if (!s_listo || ahoraMs - s_ultimoPasoMs < GRIP_PERIODO_MS) return;
    s_ultimoPasoMs = ahoraMs;
    Paso();
}

void Gripper_Paro(void) {
    if (s_listo) Detener("PARO DE EMERGENCIA");
}

/* "123" -> 123. Solo digitos, maximo 5. */
static uint8_t LeerNumero(const char *p, uint32_t *valor) {
    uint32_t v = 0U;
    uint8_t n = 0U;

    while (*p >= '0' && *p <= '9' && n < 5U) {
        v = v * 10U + (uint32_t)(*p - '0');
        p++;
        n++;
    }
    if (n == 0U || *p != '\0') return 0U;
    *valor = v;
    return 1U;
}

void Gripper_Orden(const char *linea, uint8_t moverPermitido) {
    char txt[112];
    uint32_t valor;
    uint16_t crudo;
    uint8_t mueve = (strcmp(linea, "GRIP_ABRIR") == 0 ||
                     strcmp(linea, "GRIP_CERRAR") == 0 ||
                     strncmp(linea, "GRIP_ANG=", 9U) == 0) ? 1U : 0U;

    if (!s_listo) {
        Decir("GRIP_ERR NO INICIO (REVISAR SERVO/SENSOR Y REINICIAR LA NXP)\n");
        return;
    }
    if (mueve && !moverPermitido) {
        Decir("GRIP_ERR PARO DE EMERGENCIA: SOLTAR EL BOTON Y RECOVER\n");
        return;
    }

    if (strcmp(linea, "GRIP_ESTADO") == 0) {
        (void)snprintf(txt, sizeof(txt),
                       "GRIP_ESTADO EST=%s POS_US=%lu ANG=%lu F=%u U=%lu H=%lu TARA=%u\n",
                       NOMBRE_ESTADO[s_estado], (unsigned long)s_posUs,
                       (unsigned long)UsAAngulo(s_posUs), (unsigned)s_fuerza,
                       (unsigned long)s_umbral, (unsigned long)s_hist, (unsigned)s_tara);
        Decir(txt);
    } else if (strcmp(linea, "GRIP_CERRAR") == 0) {
        s_alLimite = 0U;
        CambiarEstado(G_CERRANDO);
        Decir("GRIP_OK CERRANDO\n");
    } else if (strcmp(linea, "GRIP_ABRIR") == 0) {
        CambiarEstado(G_ABRIENDO);
        Decir("GRIP_OK ABRIENDO\n");
    } else if (strncmp(linea, "GRIP_ANG=", 9U) == 0 && LeerNumero(linea + 9, &valor) &&
               valor <= ANGULO_GRIP_MAX) {
        s_objetivoUs = AnguloAUs(valor);
        s_avisoLlegada = 0U;
        CambiarEstado(G_ANGULO);
        (void)snprintf(txt, sizeof(txt), "GRIP_OK ANG=%lu (%lu us)\n",
                       (unsigned long)valor, (unsigned long)s_objetivoUs);
        Decir(txt);
    } else if (strcmp(linea, "GRIP_FUERZA") == 0) {
        if (!FuerzaLeerCruda(&crudo)) {
            Decir("GRIP_ERR SENSOR: EL ADC NO CONTESTA\n");
            return;
        }
        (void)snprintf(txt, sizeof(txt), "GRIP_FUERZA RAW=%u F=%u U=%lu H=%lu\n",
                       (unsigned)crudo, (unsigned)SinTara(crudo), (unsigned long)s_umbral,
                       (unsigned long)s_hist);
        Decir(txt);
    } else if (strcmp(linea, "GRIP_TARA") == 0) {
        if (!FuerzaLeerCruda(&crudo)) {
            Decir("GRIP_ERR SENSOR: EL ADC NO CONTESTA\n");
            return;
        }
        s_tara = crudo;
        UmbralMitad();
        (void)snprintf(txt, sizeof(txt), "GRIP_TARA TARA=%u U=%lu H=%lu\n",
                       (unsigned)s_tara, (unsigned long)s_umbral, (unsigned long)s_hist);
        Decir(txt);
    } else if (strncmp(linea, "GRIP_UMBRAL=", 12U) == 0 && LeerNumero(linea + 12, &valor)) {
        s_umbral = (valor == 0U) ? 1U : valor;
        s_hist = s_umbral / HIST_DEF_DIV;          /* H vuelve a U/4; cambiar despues con HIST */
        (void)snprintf(txt, sizeof(txt), "GRIP_OK U=%lu H=%lu\n",
                       (unsigned long)s_umbral, (unsigned long)s_hist);
        Decir(txt);
    } else if (strncmp(linea, "GRIP_HIST=", 10U) == 0 && LeerNumero(linea + 10, &valor) &&
               valor < s_umbral) {
        s_hist = valor;
        (void)snprintf(txt, sizeof(txt), "GRIP_OK H=%lu (REAPRIETA BAJO %lu)\n",
                       (unsigned long)s_hist, (unsigned long)UmbralBajo());
        Decir(txt);
    } else {
        Decir("GRIP_ERR ORDEN (GRIP_ABRIR, GRIP_CERRAR, GRIP_ANG=0..81, GRIP_FUERZA, "
              "GRIP_TARA, GRIP_UMBRAL=n, GRIP_HIST=n<U, GRIP_ESTADO)\n");
    }
}
