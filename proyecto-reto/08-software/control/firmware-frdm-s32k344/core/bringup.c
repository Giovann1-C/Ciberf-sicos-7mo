#include "bringup.h"

#include <string.h>

#include "amr_config.h"
#include "amr_hal.h"
#include "imu.h"
#include "roboclaw.h"
#include "wheels.h"

#define LINE_MAX_CHARS 80u
#define PREROLL_MS     200u        /* tiempo con motores a 0 antes del escalon (linea base) */
#define HARD_MAX_DUTY  16000       /* ni con "limit" se pasa de ~50 % */

#define JOG_TIMEOUT_MS 600u        /* "jog" se apaga solo si no se renueva (hombre muerto) */

typedef enum { M_IDLE, M_DUTY, M_ENCW, M_STEP, M_PID, M_JOG } mode_t_;

static struct {
    mode_t_  mode;
    uint8_t  fails;              /* fallos de comunicacion con el RoboClaw seguidos */
    bool     jog_duty;           /* jog en lazo abierto (duty) o con PI (rad/s) */
    float    jref[WHEEL_COUNT];
    int16_t  jduty[WHEEL_COUNT];
    uint32_t jog_last;           /* instante del ultimo "jog" recibido */
    uint8_t  wheel;
    int16_t  duty;
    float    ref;
    uint32_t t0, t_end, last_tick, last_print;
    int      duty_limit;
    char     line[LINE_MAX_CHARS + 1u];
    uint8_t  n;
    bool     cr;                 /* el ultimo terminador fue CR: se ignora el LF que le sigue */
    int32_t  ticks[WHEEL_COUNT];
    float    w[WHEEL_COUNT];
} B;

/* ---------- salida ---------- */
static void out_s(const char *s) { hal_nuc_write((const uint8_t *)s, (uint32_t)strlen(s)); }

static void out_i(int32_t v)
{
    char b[12];
    uint32_t u = v < 0 ? (uint32_t)(-(int64_t)v) : (uint32_t)v;
    uint8_t n = 0;
    do { b[n++] = (char)('0' + (u % 10u)); u /= 10u; } while (u && n < sizeof(b));
    if (v < 0) { hal_nuc_write((const uint8_t *)"-", 1); }
    while (n) { n--; hal_nuc_write((const uint8_t *)&b[n], 1); }
}

/* decimales fijos sin usar printf de float (no hace falta enlazar soporte de float en newlib) */
static void out_f(float v, uint8_t dec)
{
    uint32_t scale = 1u;
    for (uint8_t i = 0; i < dec; i++) { scale *= 10u; }
    const bool neg = v < 0.0f;
    float a = neg ? -v : v;
    if (a > 2.0e6f) { a = 2.0e6f; }
    const uint32_t q = (uint32_t)(a * (float)scale + 0.5f);
    if (neg && q != 0u) { out_s("-"); }
    out_i((int32_t)(q / scale));
    if (dec) {
        out_s(".");
        uint32_t frac = q % scale;
        uint32_t div = scale / 10u;
        while (div) { out_i((int32_t)(frac / div)); frac %= div; div /= 10u; }
    }
}

static void nl(void) { out_s("\r\n"); }

/* ---------- parseo ---------- */
static bool parse_i(const char *s, int32_t *out)
{
    bool neg = false;
    if (*s == '-') { neg = true; s++; } else if (*s == '+') { s++; }
    if (*s < '0' || *s > '9') { return false; }
    int32_t v = 0;
    while (*s >= '0' && *s <= '9') {
        v = v * 10 + (*s - '0');
        s++;
        if (v > 100000000) { return false; }
    }
    if (*s != 0) { return false; }
    *out = neg ? -v : v;
    return true;
}

static bool parse_f(const char *s, float *out)
{
    bool neg = false;
    if (*s == '-') { neg = true; s++; } else if (*s == '+') { s++; }
    if ((*s < '0' || *s > '9') && *s != '.') { return false; }
    float v = 0.0f;
    while (*s >= '0' && *s <= '9') { v = v * 10.0f + (float)(*s - '0'); s++; }
    if (*s == '.') {
        s++;
        float f = 0.1f;
        while (*s >= '0' && *s <= '9') { v += f * (float)(*s - '0'); f *= 0.1f; s++; }
    }
    if (*s != 0) { return false; }
    *out = neg ? -v : v;
    return true;
}

/* ---------- acciones ---------- */
static void out_hex8(uint8_t v)
{
    const char *hex = "0123456789ABCDEF";
    char h[5] = { '0', 'x', hex[(v >> 4) & 15u], hex[v & 15u], 0 };
    out_s(h);
}

/* Contadores de comunicacion con cada RoboClaw desde el inicio de la prueba (o desde "diag r"). */
static void print_diag(void)
{
    static const char *const ERR[] = { "-", "timeout", "parcial", "crc", "nack" };
    out_s("DIAG reintentos que salvaron la transaccion: "); out_i((int32_t)wheels_recovered()); nl();
    for (uint8_t u = 0; u < AMR_RC_UNITS; u++) {
        if (!wheels_unit_active(u)) { continue; }
        const rc_diag_t *d = rc_diag(u);
        out_s("DIAG unidad "); out_i(u);
        out_s(" ok="); out_i((int32_t)d->ok);
        out_s(" timeout="); out_i((int32_t)d->timeout);
        out_s(" parcial="); out_i((int32_t)d->partial);
        out_s(" crc="); out_i((int32_t)d->crc);
        out_s(" nack="); out_i((int32_t)d->nack);
        if (d->last_err != RC_E_NONE) {
            out_s(" | ultimo: "); out_s(ERR[d->last_err < 5u ? d->last_err : 4u]);
            out_s(" cmd="); out_i(d->last_cmd);
            out_s(" bytes="); out_i(d->last_n);
            if (d->last_n > 0u) { out_s(" b0="); out_hex8(d->last_b0); }
        }
        nl();
    }
}

static void stop_all(const char *why)
{
    const bool was = B.mode != M_IDLE;
    B.mode = M_IDLE;
    bool ok = wheels_stop();
    if (!ok) { ok = wheels_stop(); }              /* un reintento */
    if (was) { out_s("STOP "); out_s(why); nl(); }
    if (!ok) { out_s("ERR roboclaw no confirmo el paro"); nl(); }
}

static void cmd_ver(void)
{
    static const uint8_t addr[AMR_RC_UNITS] = { AMR_RC_ADDR_0, AMR_RC_ADDR_1 };
    for (uint8_t u = 0; u < AMR_RC_UNITS; u++) {
        char v[49] = { 0 };
        const bool ok = wheels_unit_active(u) && rc_read_version(u, addr[u], v);
        out_s("RoboClaw unidad "); out_i(u); out_s(" dir 0x");
        const char *hex = "0123456789ABCDEF";
        char h[3] = { hex[(addr[u] >> 4) & 15u], hex[addr[u] & 15u], 0 };
        out_s(h); out_s(": ");
        if (!wheels_unit_active(u)) { out_s("desactivada (AMR_RC_ACTIVE_MASK)"); nl(); continue; }
        if (v[0] == 0) { out_s("SIN RESPUESTA (revisa cables TX/RX, GND, baud y direccion)"); }
        else {
            for (char *p = v; *p; p++) { if (*p == '\n' || *p == '\r') { *p = ' '; } }
            out_s(v);
            if (!ok) { out_s("  [CRC MALO]"); }
        }
        nl();
    }
}

static void cmd_bat(void)
{
    static const uint8_t addr[AMR_RC_UNITS] = { AMR_RC_ADDR_0, AMR_RC_ADDR_1 };
    for (uint8_t u = 0; u < AMR_RC_UNITS; u++) {
        uint16_t dv;
        out_s("RoboClaw unidad "); out_i(u); out_s(": ");
        if (!wheels_unit_active(u)) { out_s("desactivada"); }
        else if (rc_read_main_battery(u, addr[u], &dv)) {
            out_f((float)dv / 10.0f, 1); out_s(" V");
        } else {
            out_s("SIN RESPUESTA");
        }
        nl();
    }
}

static void print_ticks(void)
{
    for (uint8_t i = 0; i < WHEEL_COUNT; i++) { out_i(B.ticks[i]); out_s(i < WHEEL_COUNT - 1u ? " " : ""); }
}

/* Diagnostico del UART de una unidad: con un puente TX->RX (RoboClaw desconectado) cada byte debe regresar. */
static void cmd_loop(uint8_t u)
{
    static const uint8_t pat[8] = { 0x55u, 0xAAu, 0x00u, 0xFFu, 0x80u, 0x81u, 0x0Fu, 0xF0u };
    uint32_t ok = 0, none = 0;
    for (uint32_t i = 0; i < sizeof(pat); i++) {
        uint8_t r = 0;
        hal_rc_send(u, &pat[i], 1u);
        if (hal_rc_recv(u, &r, 5u) != 1u) { none++; }
        else if (r == pat[i]) { ok++; }
    }
    out_s("loop unidad "); out_i(u); out_s(": "); out_i((int32_t)ok); out_s("/8 correctos, ");
    out_i((int32_t)none); out_s(" sin eco");
    out_s(ok == 8u ? "  -> el UART y los pines de la FRDM funcionan" :
          none == 8u ? "  -> no regresa nada: puente mal puesto, pin equivocado o UART sin salida" :
                       "  -> regresan bytes distintos: ruido, baud o algo mas conectado a la linea");
    nl();
}

/* Busca RoboClaw en 0x80..0x87 por el UART de cada unidad (pide la bateria, comando 24). */
static void cmd_scan(void)
{
    for (uint8_t u = 0; u < AMR_RC_UNITS; u++) {
        out_s("UART de la unidad "); out_i(u); out_s(":");
        bool any = false;
        for (uint8_t a = 0x80u; a <= 0x87u; a++) {
            uint16_t dv;
            if (rc_read_main_battery(u, a, &dv)) {
                const char *hex = "0123456789ABCDEF";
                char h[3] = { hex[(a >> 4) & 15u], hex[a & 15u], 0 };
                out_s(" 0x"); out_s(h); out_s("("); out_f((float)dv / 10.0f, 1); out_s(" V)");
                any = true;
            }
        }
        if (!any) { out_s(" nada"); }
        nl();
    }
}

static void cmd_enc(void)
{
    const bool ok = wheels_read_ticks(B.ticks);
    out_s("ticks FL FR RL RR: "); print_ticks();
    if (!ok) { out_s("   (algun RoboClaw no contesto)"); }
    nl();
}

static void begin_timed(mode_t_ m, uint8_t wheel, uint32_t ms, uint32_t now)
{
    B.mode = m;
    B.fails = 0;
    rc_diag_reset();
    wheels_recovered_reset();
    B.wheel = wheel;
    B.t0 = now;
    B.t_end = now + ms;
    B.last_tick = now;
    B.last_print = now;
    wheels_speed_reset();
    for (uint8_t i = 0; i < WHEEL_COUNT; i++) { wheels_pi_reset(i); }
    (void)wheels_read_ticks(B.ticks);
    int32_t t[WHEEL_COUNT];
    memcpy(t, B.ticks, sizeof(t));
    wheels_speed_update(t, 0.0f, B.w);
}

static void cmd_map(void)
{
    out_s("rueda: signo_motor signo_encoder\r\n");
    static const char *names[WHEEL_COUNT] = { "FL", "FR", "RL", "RR" };
    for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
        int8_t sm = 0, se = 0;
        wheels_get_signs(i, &sm, &se);
        out_i(i); out_s(" ("); out_s(names[i]); out_s("): "); out_i(sm); out_s(" "); out_i(se);
        if (!wheels_wheel_active(i)) { out_s("   (sin RoboClaw activo)"); }
        nl();
    }
    out_s("limite duty: "); out_i(B.duty_limit); out_s("   ticks/vuelta: "); out_f(AMR_TICKS_PER_REV, 0); nl();
}

static void cmd_gains(int argc, char **argv)
{
    wheel_gains_t g = wheels_get_gains();
    if (argc == 5) {
        float k[4];
        for (int i = 0; i < 4; i++) {
            if (!parse_f(argv[1 + i], &k[i])) { out_s("ERR numero invalido"); nl(); return; }
        }
        g.kp = k[0]; g.ki = k[1]; g.kff = k[2]; g.deadband = k[3];
        wheels_set_gains(g);
    } else if (argc != 1) {
        out_s("uso: gains [kp ki kff db]"); nl(); return;
    }
    out_s("kp="); out_f(g.kp, 2); out_s(" ki="); out_f(g.ki, 2);
    out_s(" kff="); out_f(g.kff, 2); out_s(" db="); out_f(g.deadband, 1); nl();
}

/* imu: estado y ultima lectura (repite el comando para ver como cambia; la IMU se lee a 50 Hz en reposo). */
static void cmd_imu(void)
{
#if AMR_IMU_ENABLED
    const amr_imu_t *m = imu_get();
    static const char *const ST[3] = { "SIN RESPUESTA (cables SDA/SCL, VCC, GND, direccion 0x68/0x69)", "iniciando (no muevas el robot: mide el sesgo del giro)", "ok" };
    out_s("IMU "); out_s(ST[m->state < 3u ? m->state : 0u]);
    out_s(" lecturas="); out_i((int32_t)m->ok_count); out_s(" errores="); out_i((int32_t)m->err_count); nl();
    if (m->state != AMR_IMU_ST_OK) { return; }
    out_s("yaw[deg]="); out_f(imu_yaw_rad() * 57.29578f, 1);
    out_s("  wz[rad/s]="); out_f(imu_gyro_z_rads(), 3);
    out_s("  acc[m/s2]="); out_f((float)m->acc[0] / 100.0f, 2); out_s(","); out_f((float)m->acc[1] / 100.0f, 2);
    out_s(","); out_f((float)m->acc[2] / 100.0f, 2); nl();
    out_s("sesgo del giro: "); out_s(m->calib == 0xFFu ? "medido" : "pendiente");
    out_s("  temp[C]="); out_i(m->temp_c); out_s(m->valid ? "" : "  (dato viejo)"); nl();
#else
    out_s("IMU desactivada (AMR_IMU_ENABLED = 0)"); nl();
#endif
}

static void help(void)
{
    out_s("comandos: help ver bat enc encw S | duty W D [MS] | stop | step W D MS | pid W REF MS\r\n");
    out_s("          gains [kp ki kff db] | sign W SM SE | limit D | map | scan | loop U | diag [r]\r\n");
    out_s("          jog p r0 r1 r2 r3 (rad/s, PI) | jog d d0 d1 d2 d3 (duty): renovar a ~10 Hz, se apaga a los 600 ms\r\n");
    out_s("          imu: estado y ultima lectura de la IMU MPU-6050 (yaw, giro z, acel)\r\n");
    out_s("W = rueda 0..3 (FL FR RL RR). Cualquier tecla detiene una prueba.\r\n");
}

static void process_line(char *line, uint32_t now)
{
    char *argv[6];
    int argc = 0;
    for (char *p = line; *p && argc < 6;) {
        while (*p == ' ' || *p == '\t') { *p++ = 0; }
        if (*p) { argv[argc++] = p; while (*p && *p != ' ' && *p != '\t') { p++; } }
    }
    if (argc == 0) { return; }
    const char *c = argv[0];
    int32_t a, b, d;
    float f;

    if (!strcmp(c, "help") || !strcmp(c, "?")) { help(); }
    else if (!strcmp(c, "ver")) { cmd_ver(); }
    else if (!strcmp(c, "bat")) { cmd_bat(); }
    else if (!strcmp(c, "enc")) { cmd_enc(); }
    else if (!strcmp(c, "scan")) { cmd_scan(); }
    else if (!strcmp(c, "loop") && argc == 2 && parse_i(argv[1], &a) && a >= 0 && a < (int32_t)AMR_RC_UNITS) {
        cmd_loop((uint8_t)a);
    }
    else if (!strcmp(c, "imu")) { cmd_imu(); }
    else if (!strcmp(c, "map")) { cmd_map(); }
    else if (!strcmp(c, "gains")) { cmd_gains(argc, argv); }
    else if (!strcmp(c, "diag")) {
        print_diag();
        if (argc >= 2 && argv[1][0] == 'r') { rc_diag_reset(); wheels_recovered_reset(); out_s("diag en cero"); nl(); }
    }
    else if (!strcmp(c, "stop")) { stop_all("(comando)"); out_s("OK"); nl(); }
    else if (!strcmp(c, "limit") && argc == 2 && parse_i(argv[1], &a)) {
        B.duty_limit = a < 0 ? 0 : (a > HARD_MAX_DUTY ? HARD_MAX_DUTY : a);
        out_s("OK limite="); out_i(B.duty_limit); nl();
    }
    else if (!strcmp(c, "sign") && argc == 4 && parse_i(argv[1], &a) && parse_i(argv[2], &b) &&
             parse_i(argv[3], &d) && a >= 0 && a < WHEEL_COUNT) {
        wheels_set_signs((uint8_t)a, (int8_t)b, (int8_t)d);
        cmd_map();
    }
    else if (!strcmp(c, "encw") && argc == 2 && parse_i(argv[1], &a) && a > 0) {
        begin_timed(M_ENCW, 0, (uint32_t)(a > 30 ? 30 : a) * 1000u, now);
        out_s("# gira cada rueda a mano; cualquier tecla termina"); nl();
    }
    else if (!strcmp(c, "duty") && (argc == 3 || argc == 4) && parse_i(argv[1], &a) && parse_i(argv[2], &b) &&
             a >= 0 && a < WHEEL_COUNT) {
        int32_t ms = (int32_t)AMR_BRINGUP_TIMEOUT_MS;
        if (argc == 4 && (!parse_i(argv[3], &ms) || ms <= 0)) { out_s("ERR ms invalido"); nl(); return; }
        if ((uint32_t)ms > AMR_BRINGUP_MAX_RUN_MS) { ms = (int32_t)AMR_BRINGUP_MAX_RUN_MS; }
        if (!wheels_wheel_active((uint8_t)a)) { out_s("ERR esa rueda no tiene RoboClaw activo (map)"); nl(); return; }
        if (hal_estop_active()) { out_s("ERR paro activo"); nl(); return; }
        if (b > B.duty_limit || b < -B.duty_limit) { out_s("ERR |duty| > limite ("); out_i(B.duty_limit); out_s(")"); nl(); return; }
        begin_timed(M_DUTY, (uint8_t)a, (uint32_t)ms, now);
        B.duty = (int16_t)b;
        out_s("OK duty rueda "); out_i(a); out_s(" = "); out_i(b); out_s(" durante "); out_i(ms);
        out_s(" ms (cualquier tecla detiene)"); nl();
    }
    else if (!strcmp(c, "step") && argc == 4 && parse_i(argv[1], &a) && parse_i(argv[2], &b) &&
             parse_i(argv[3], &d) && a >= 0 && a < WHEEL_COUNT && d > 0) {
        if (!wheels_wheel_active((uint8_t)a)) { out_s("ERR esa rueda no tiene RoboClaw activo (map)"); nl(); return; }
        if (hal_estop_active()) { out_s("ERR paro activo"); nl(); return; }
        if (b > B.duty_limit || b < -B.duty_limit) { out_s("ERR |duty| > limite ("); out_i(B.duty_limit); out_s(")"); nl(); return; }
        if ((uint32_t)d > AMR_BRINGUP_MAX_RUN_MS) { d = (int32_t)AMR_BRINGUP_MAX_RUN_MS; }
        begin_timed(M_STEP, (uint8_t)a, PREROLL_MS + (uint32_t)d, now);
        B.duty = (int16_t)b;
        out_s("# step rueda="); out_i(a); out_s(" duty="); out_i(b); out_s(" ms="); out_i(d);
        out_s(" preroll_ms="); out_i((int32_t)PREROLL_MS); nl();
        out_s("t_ms,ticks,w_rad_s,duty"); nl();
    }
    else if (!strcmp(c, "pid") && argc == 4 && parse_i(argv[1], &a) && parse_f(argv[2], &f) &&
             parse_i(argv[3], &d) && a >= 0 && a < WHEEL_COUNT && d > 0) {
        if (!wheels_wheel_active((uint8_t)a)) { out_s("ERR esa rueda no tiene RoboClaw activo (map)"); nl(); return; }
        if (hal_estop_active()) { out_s("ERR paro activo"); nl(); return; }
        if (f > AMR_MAX_WHEEL_RADS / 2.0f || f < -AMR_MAX_WHEEL_RADS / 2.0f) { out_s("ERR |ref| demasiado grande"); nl(); return; }
        if ((uint32_t)d > AMR_BRINGUP_MAX_RUN_MS) { d = (int32_t)AMR_BRINGUP_MAX_RUN_MS; }
        begin_timed(M_PID, (uint8_t)a, PREROLL_MS + (uint32_t)d, now);
        B.ref = f;
        out_s("# pid rueda="); out_i(a); out_s(" ref="); out_f(f, 2); out_s(" ms="); out_i(d);
        out_s(" limite="); out_i(B.duty_limit); nl();
        out_s("t_ms,ref,w_rad_s,duty,ticks"); nl();
    }
    else if (!strcmp(c, "jog") && argc == 6 && (argv[1][0] == 'p' || argv[1][0] == 'd') && argv[1][1] == 0) {
        /* jog p r0 r1 r2 r3  (rad/s con PI)   |   jog d d0 d1 d2 d3  (duty). Se renueva a ~10 Hz. */
        const bool dm = argv[1][0] == 'd';
        float r[WHEEL_COUNT];
        int16_t du[WHEEL_COUNT];
        for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
            r[i] = 0.0f; du[i] = 0;
            if (dm) {
                if (!parse_i(argv[2u + i], &a)) { out_s("ERR numero invalido"); nl(); return; }
                if (a > B.duty_limit || a < -B.duty_limit) { out_s("ERR |duty| > limite"); nl(); return; }
                du[i] = (int16_t)a;
            } else {
                if (!parse_f(argv[2u + i], &r[i])) { out_s("ERR numero invalido"); nl(); return; }
                if (r[i] > AMR_MAX_WHEEL_RADS / 2.0f || r[i] < -AMR_MAX_WHEEL_RADS / 2.0f) { out_s("ERR |ref| demasiado grande"); nl(); return; }
            }
            if (!wheels_wheel_active(i)) { r[i] = 0.0f; du[i] = 0; }
        }
        if (hal_estop_active()) { out_s("ERR paro activo"); nl(); return; }
        if (B.mode != M_JOG || B.jog_duty != dm) {
            if (B.mode != M_IDLE && B.mode != M_JOG) { return; }
            begin_timed(M_JOG, 0, 0u, now);
            B.jog_duty = dm;
            out_s("OK jog "); out_s(dm ? "duty" : "PI"); out_s(" (se apaga si no lo renuevas en 600 ms)"); nl();
        }
        for (uint8_t i = 0; i < WHEEL_COUNT; i++) { B.jref[i] = r[i]; B.jduty[i] = du[i]; }
        B.jog_last = now;
    }
    else {
        out_s("ERR comando no valido (escribe help)"); nl();
    }
}

/* ---------- ciclo ---------- */
void bringup_init(void)
{
    memset(&B, 0, sizeof(B));
    B.duty_limit = AMR_BRINGUP_MAX_DUTY;
    wheels_init();
#if AMR_IMU_ENABLED
    imu_init(hal_millis());
#endif
    out_s("\r\n== AMR bring-up (FRDM-A-S32K344) ==\r\n");
    out_s("Motores detenidos. Escribe help.\r\n> ");
}

/* Un fallo aislado de comunicacion (CRC, byte perdido) no apaga la prueba: solo AMR_RC_MAX_FAILS seguidos. */
static bool comm_ok(bool ok)
{
    if (ok) { B.fails = 0; return true; }
    if (B.fails < 255u) { B.fails++; }
    if (B.fails >= AMR_RC_MAX_FAILS) { stop_all("(RoboClaw no contesta)"); print_diag(); return false; }
    return true;                                   /* se tolera este ciclo */
}

static void tick(uint32_t now)
{
    const uint32_t elapsed = now - B.t0;
    const uint32_t prev_tick = B.last_tick;
    const float dt = (float)(now - B.last_tick) * 0.001f;
    B.last_tick = now;

    if (B.mode == M_DUTY) {
        int16_t d[WHEEL_COUNT] = { 0, 0, 0, 0 };
        d[B.wheel] = B.duty;
        if (!comm_ok(wheels_write_duty(d))) { return; }
        if ((int32_t)(now - B.t_end) >= 0) { stop_all("(tiempo)"); }
        return;
    }

    const bool ok = wheels_read_ticks(B.ticks);
    if (!ok) {
        B.last_tick = prev_tick;                   /* ciclo perdido: el siguiente mide sobre el dt completo */
        (void)comm_ok(false);
        return;
    }
    B.fails = 0;
    wheels_speed_update(B.ticks, dt, B.w);

    if (B.mode == M_JOG) {
        if ((uint32_t)(now - B.jog_last) > JOG_TIMEOUT_MS) { stop_all("(jog sin renovar)"); return; }
        int16_t d[WHEEL_COUNT] = { 0, 0, 0, 0 };
        for (uint8_t i = 0; i < WHEEL_COUNT; i++) {
            if (B.jog_duty) { d[i] = B.jduty[i]; continue; }
            if (B.jref[i] > -0.01f && B.jref[i] < 0.01f) { wheels_pi_reset(i); continue; }
            int32_t u = wheels_pi(i, B.jref[i], B.w[i], dt);
            if (u > B.duty_limit) { u = B.duty_limit; }
            if (u < -B.duty_limit) { u = -B.duty_limit; }
            d[i] = (int16_t)u;
        }
        if (!comm_ok(wheels_write_duty(d))) { return; }
        if (now - B.last_print >= 100u) {
            B.last_print = now;
            out_s("J");
            for (uint8_t i = 0; i < WHEEL_COUNT; i++) { out_s(","); out_f(B.w[i], 3); }
            for (uint8_t i = 0; i < WHEEL_COUNT; i++) { out_s(","); out_i(d[i]); }
            for (uint8_t i = 0; i < WHEEL_COUNT; i++) { out_s(","); out_i(B.ticks[i]); }
            nl();
        }
        return;
    }

    if (B.mode == M_ENCW) {
        if (now - B.last_print >= 100u) {
            B.last_print = now;
            out_i((int32_t)elapsed); out_s(" "); print_ticks(); nl();
        }
        if ((int32_t)(now - B.t_end) >= 0) { stop_all("(fin)"); out_s("END"); nl(); }
        return;
    }

    int16_t d[WHEEL_COUNT] = { 0, 0, 0, 0 };
    const bool active = elapsed >= PREROLL_MS;
    if (B.mode == M_STEP) {
        if (active) { d[B.wheel] = B.duty; }
    } else {                                        /* M_PID */
        const float ref = active ? B.ref : 0.0f;
        int32_t u = wheels_pi(B.wheel, ref, B.w[B.wheel], dt);
        if (u > B.duty_limit) { u = B.duty_limit; }
        if (u < -B.duty_limit) { u = -B.duty_limit; }
        d[B.wheel] = (int16_t)(active ? u : 0);
    }
    if (!comm_ok(wheels_write_duty(d))) { return; }

    out_i((int32_t)elapsed); out_s(",");
    if (B.mode == M_PID) { out_f(active ? B.ref : 0.0f, 3); out_s(","); out_f(B.w[B.wheel], 3); out_s(","); out_i(d[B.wheel]); out_s(","); out_i(B.ticks[B.wheel]); }
    else { out_i(B.ticks[B.wheel]); out_s(","); out_f(B.w[B.wheel], 3); out_s(","); out_i(d[B.wheel]); }
    nl();

    if (elapsed >= B.t_end - B.t0 || (int32_t)(now - B.t_end) >= 0) { stop_all("(fin)"); out_s("END"); nl(); }
}

void bringup_step(uint32_t now)
{
    uint8_t buf[32];
    uint32_t got;
    hal_led(0, ((now / 500u) & 1u) != 0u);           /* latido: LED verde parpadea si el lazo corre */
#if AMR_IMU_ENABLED
    if (B.mode == M_IDLE) { (void)imu_step(now); }   /* solo en reposo: no estorba a las pruebas de ruedas */
#endif
    while ((got = hal_nuc_read(buf, sizeof(buf))) > 0u) {
        for (uint32_t i = 0; i < got; i++) {
            const char ch = (char)buf[i];
            if (ch == 10 && B.cr) { B.cr = false; continue; }      /* LF de un CRLF: se ignora */
            B.cr = false;
            if (B.mode != M_IDLE && B.mode != M_JOG) {   /* cualquier tecla detiene (menos en jog: ahi manda el hombre muerto) */
                stop_all("(tecla)");
                B.n = 0;
                out_s("> ");
                continue;
            }
            if (ch == '\r' || ch == '\n') {
                B.cr = (ch == '\r');
                B.line[B.n] = 0;
                if (B.n) {
                    process_line(B.line, now);
                }
                B.n = 0;
                if (B.mode == M_IDLE) { out_s("> "); }
            } else if (ch >= 32 && ch < 127 && B.n < LINE_MAX_CHARS) {
                B.line[B.n++] = ch;
            }
        }
    }

    if (B.mode != M_IDLE && hal_estop_active()) { stop_all("(paro de emergencia)"); out_s("> "); return; }
    if (B.mode != M_IDLE && B.mode != M_DUTY && B.mode != M_ENCW && B.mode != M_JOG && (uint32_t)(now - B.t0) > AMR_BRINGUP_MAX_RUN_MS + PREROLL_MS + 1000u) {
        stop_all("(tiempo maximo)");
    }
    if (B.mode != M_IDLE && (uint32_t)(now - B.last_tick) >= AMR_CTRL_PERIOD_MS) {
        tick(now);
        if (B.mode == M_IDLE) { out_s("> "); }
    }
}
