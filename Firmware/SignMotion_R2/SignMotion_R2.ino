// SignMotion R2: an eight-servo ASL fingerspelling hand with a face.
// Board: Arduino UNO R4 WiFi with the SM-08B servo carrier. No extra libraries.
//
// Board.h        pins, servo driver, OLED and LED matrix
// Motion.h       handshape sequencing, safety limits and the adaptive lesson
// Shapes.h       handshape table generated from the CAD kinematics
// Calibration.h  saved servo limits in EEPROM
// Face.h         expressions        Http.h  request parser        Ui.h  web page
#include <Wire.h>
#include <EEPROM.h>
#include <WiFiS3.h>
#include <Arduino_LED_Matrix.h>
#include <WDT.h>
#include "Board.h"
#include "Http.h"
#include "Ui.h"

sm::Driver driver;
sm::Matrix matrix;
sm::Oled face;
sm::Controller hand(driver);
WiFiServer server(80);
WiFiClient client;
sm::Request request;
bool online = false;
char json[900];
const char *response = nullptr;
uint32_t clientStart = 0;
size_t remaining = 0;

void serialInput() {
  static char line[64];
  static size_t used = 0;
  static bool overflow = false;
  // Cap work per pass. A long or partial command never becomes a valid prefix.
  for (int count = 0; count < 64 && Serial.available(); ++count) {
    char c = Serial.read();
    if (c != '\r' && c != '\n') {
      if (c >= 32 && c <= 126 && used < sizeof(line) - 1) line[used++] = c;
      else overflow = true;
      continue;
    }
    if (overflow) Serial.println("Invalid command length or character");
    else if (used) {
      line[used] = 0;
      if (!strcmp(line, "HELP")) {
        Serial.println("WIFI <12-32 letters/digits> then reset. STATUS | OFF");
        Serial.println("CAL 0..7 | JOG -25/-10/10/25 | MARK START | MARK END | SAVE");
        Serial.println("TEST 0..7 | MOVE 0..100 | OFF");
        Serial.println("ARM | LEARN | FEEL HARD/OKAY/EASY | PLAY WOW | GREET | LOVE | REST");
        Serial.println("VIEW -20..20 | PACE 1..5 | REPEAT 1..3");
      } else {
        const char *error = nullptr;
        if (strcmp(line, "STATUS")) error = hand.execute(line, sm::Source::USB, millis());
        hand.status(json, sizeof json, error);
        Serial.println(json);
        Serial.println(online ? "SignMotion http://192.168.4.1/" : "WiFi offline. Use HELP");
      }
    }
    memset(line, 0, sizeof line);
    used = 0;
    overflow = false;
  }
}

void closeClient() {
  client.stop();
  response = nullptr;
  remaining = 0;
}

void reply() {
  bool bad = request.malformed || request.route == sm::Route::Unknown ||
             (request.route == sm::Route::Command && !request.command[0]);
  bool page = request.route == sm::Route::Page;
  if (bad) response = "Bad request";
  else if (page) response = PAGE;
  else {
    hand.webAlive(millis());
    const char *error = nullptr;
    if (request.route == sm::Route::Command)
      error = hand.execute(request.command, sm::Source::Web, millis());
    // A serial command may arrive while this response is in flight.
    static char webJson[sizeof(json)];
    hand.status(webJson, sizeof webJson, error);
    response = webJson;
  }
  remaining = strlen(response);
  char header[320];
  int length = snprintf(header, sizeof header,
    "HTTP/1.1 %s\r\nContent-Type: %s; charset=utf-8\r\nContent-Length: %u\r\n"
    "Connection: close\r\nCache-Control: no-store\r\nX-Frame-Options: DENY\r\n"
    "X-Content-Type-Options: nosniff\r\n\r\n",
    bad ? "400 Bad Request" : "200 OK", bad ? "text/plain" : page ? "text/html" :
    "application/json", unsigned(remaining));
  if (client.write(reinterpret_cast<const uint8_t *>(header), length) != size_t(length))
    closeClient();
}

void network() {
  static uint32_t lastPoll = 0;
  uint32_t now = millis();
  if (!client) {
    if (now - lastPoll < 30) return;
    lastPoll = now;
    client = server.available();
    if (!client) return;
    request = sm::Request{};
    clientStart = now;
  }
  if (now - clientStart > (response ? 4500u : 1500u)) {
    closeClient();
    return;
  }
  if (response) {
    size_t n = remaining < 768 ? remaining : 768;
    if (client.write(reinterpret_cast<const uint8_t *>(response), n) != n) {
      closeClient();
      return;
    }
    response += n;
    remaining -= n;
    if (!remaining) closeClient();
    return;
  }
  int bytes = client.available();
  for (int i = 0; i < bytes && i < 192; ++i) {
    int c = client.read();
    if (c < 0) break;
    if (request.feed(char(c))) { reply(); return; }
  }
}

void setup() {
  driver.inhibit();
  Serial.begin(115200);
  Wire.begin();
  Wire.setClock(100000);
  matrix.begin();
  if (!face.begin()) Serial.println("Face display not found on Qwiic. Continuing without it");
  hand.begin(driver.load());
  matrix.show(hand.glyph());
  face.update(hand.mood(), millis());
  if (hand.settings().password[0] && WiFi.status() != WL_NO_MODULE) {
    WiFi.config(IPAddress(192,168,4,1));
    if (WiFi.beginAP("SignMotion", hand.settings().password) == WL_AP_LISTENING) {
      // The bridge firmware requires AP startup time. OE remains high throughout.
      delay(10000);
      server.begin();
      online = bool(server);
    }
  }
  if (!driver.beginWatchdog()) Serial.println("Watchdog unavailable. Outputs locked");
  Serial.println("SignMotion ready. Type HELP for commands");
}

void loop() {
  WDT.refresh();
  hand.tick(millis());
  serialInput();
  if (online) network();
  matrix.show(hand.glyph());
  face.update(hand.mood(), millis());
}
