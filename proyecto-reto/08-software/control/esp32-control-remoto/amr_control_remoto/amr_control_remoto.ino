/*
 * amr_control_remoto.ino  -  Mando Xbox -> ESP32 -> (USB) -> NUC -> /cmd_vel
 *
 * NO toca la NXP, ni el cable NXP-NUC, ni amr_bridge, ni los yaml. El ESP32 solo le da a la NUC
 * lo mismo que daria un teleop de ROS. La NUC sigue siendo la unica que habla con la NXP, asi que
 * odometria, LiDAR, SLAM y Nav2 funcionan igual (para mapear).
 *
 * Linea por USB (115200, ASCII, 50 Hz):   J,<seq>,<armado 0|1>,<vx>,<vy>,<wz>\n      [m/s, m/s, rad/s]
 * Lineas que empiezan con '#' son mensajes de diagnostico; el nodo de la NUC las ignora.
 *
 * Placa: ESP32 "clasico" (DevKit V1). Core: esp32_bluepad32 (ver LEEME.md).
 *
 * Mando Xbox (One S / Series con firmware reciente, o One/360 clasicos):
 *   Stick izq. arriba/abajo -> vx      Stick izq. izq./der. -> vy (lateral, mecanum)
 *   Stick der. izq./der.    -> wz (giro)
 *   LB mantenido            -> HOMBRE MUERTO: sin LB todo es cero
 *   RB mantenido            -> turbo x1.6
 *   B                       -> paro inmediato
 *   Vibra al conectar y al armar.
 */
#include <Bluepad32.h>

#define PIN_LED         2        // LED de la DevKit: encendido = mando conectado
#define TX_PERIOD_MS    20       // 50 Hz
#define DATA_TIMEOUT_MS 300      // sin datos del mando -> ceros

// Limites MENORES que los del puente (0.5 / 0.5 / 1.0): mapear se hace lento.
#define VX_MAX      0.25f        // m/s
#define VY_MAX      0.25f        // m/s
#define WZ_MAX      0.60f        // rad/s
#define TURBO_MULT  1.6f         // con RB: 0.40 m/s y 0.96 rad/s, todavia bajo el tope del puente
#define ACC_LIN     0.8f         // m/s^2
#define ACC_ANG     2.5f         // rad/s^2
#define DEADZONE    0.12f

// Si un eje sale invertido en el robot, cambia SOLO el signo aqui.
#define SIGN_VX (+1.0f)
#define SIGN_VY (+1.0f)
#define SIGN_WZ (+1.0f)

static ControllerPtr gCtl = nullptr;

static void onConnected(ControllerPtr ctl) {
  if (gCtl == nullptr) {
    gCtl = ctl;
    Serial.printf("# mando conectado: %s\n", ctl->getModelName().c_str());
    ctl->playDualRumble(0, 250, 0x80, 0x40);
  } else {
    Serial.println("# ya hay un mando; se ignora el segundo");
  }
}
static void onDisconnected(ControllerPtr ctl) {
  if (gCtl == ctl) { gCtl = nullptr; Serial.println("# mando desconectado"); }
}

static float stick(int raw) {            // -511..512 -> -1..1, zona muerta y curva suave
  float x = constrain(raw / 512.0f, -1.0f, 1.0f);
  float a = fabsf(x);
  if (a < DEADZONE) return 0.0f;
  a = (a - DEADZONE) / (1.0f - DEADZONE);
  a = 0.5f * a + 0.5f * a * a * a;
  return x < 0 ? -a : a;
}

static float slew(float cur, float target, float maxStep) {
  float d = target - cur;
  if (d >  maxStep) d =  maxStep;
  if (d < -maxStep) d = -maxStep;
  return cur + d;
}

void setup() {
  Serial.begin(115200);                  // USB hacia la NUC
  pinMode(PIN_LED, OUTPUT);
  BP32.setup(&onConnected, &onDisconnected);
  // BP32.forgetBluetoothKeys();         // descomenta UNA vez si el mando no empareja; luego vuelve a comentar
  Serial.println("# AMR control remoto listo. Empareja el mando Xbox.");
}

void loop() {
  static uint32_t tNext = 0, tData = 0;
  static uint32_t seq = 0;
  static float vx = 0, vy = 0, wz = 0;
  static bool wasArmed = false;

  BP32.update();

  uint32_t now = millis();
  if ((int32_t)(now - tNext) < 0) { delay(1); return; }
  tNext = now + TX_PERIOD_MS;

  float tvx = 0, tvy = 0, twz = 0;
  bool armed = false, estop = false;

  if (gCtl && gCtl->isConnected()) {
    if (gCtl->hasData()) tData = now;
    bool fresh = (now - tData) < DATA_TIMEOUT_MS;
    armed = fresh && gCtl->l1();         // LB = hombre muerto
    estop = gCtl->b();
    if (armed && !estop) {
      float k = gCtl->r1() ? TURBO_MULT : 1.0f;
      tvx = SIGN_VX * -stick(gCtl->axisY())  * VX_MAX * k;   // arriba = negativo
      tvy = SIGN_VY * -stick(gCtl->axisX())  * VY_MAX * k;   // derecha -> -vy (ROS +y = izquierda)
      twz = SIGN_WZ * -stick(gCtl->axisRX()) * WZ_MAX * k;   // derecha -> giro horario = -wz
    }
    if (armed && !wasArmed) gCtl->playDualRumble(0, 120, 0x40, 0x00);
  }
  wasArmed = armed;
  digitalWrite(PIN_LED, (gCtl && gCtl->isConnected()) ? HIGH : LOW);

  if (estop || !armed) {
    vx = vy = wz = 0;
  } else {
    float dt = TX_PERIOD_MS / 1000.0f;
    vx = slew(vx, tvx, ACC_LIN * dt);
    vy = slew(vy, tvy, ACC_LIN * dt);
    wz = slew(wz, twz, ACC_ANG * dt);
  }

  Serial.printf("J,%lu,%d,%.3f,%.3f,%.3f\n", (unsigned long)seq++, (armed && !estop) ? 1 : 0, vx, vy, wz);
}
