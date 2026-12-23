#pragma once
#include <Arduino.h>
#include <Arduino_LED_Matrix.h>
#include <Wire.h>
#include <EEPROM.h>
#include <WDT.h>
#include "Face.h"

namespace sm {
constexpr uint8_t OE_PIN = 7;      // Low enables the servo signals
constexpr uint8_t POWER_PIN = 8;   // High closes the servo power switch
constexpr uint8_t SENSE_PIN = A0;  // Servo rail divided by two
constexpr uint8_t ADDRESS = 0x40;
constexpr uint8_t PRESCALE = 121;  // 25 MHz nominal / 122 / 4096 = 50.03 Hz

class Driver final : public Hardware {
  Journal<EEPROMClass> journal{EEPROM};
  bool watchdog = false;
  bool writeByte(uint8_t reg, uint8_t value) {
    Wire.beginTransmission(ADDRESS);
    Wire.write(reg);
    Wire.write(value);
    return Wire.endTransmission() == 0;
  }
  int readByte(uint8_t reg) {
    Wire.beginTransmission(ADDRESS);
    Wire.write(reg);
    if (Wire.endTransmission() != 0) return -1;
    if (Wire.requestFrom(ADDRESS, size_t(1)) != 1) return -1;
    return Wire.read();
  }
  bool configured() {
    return (readByte(0x00) & 0x7F) == 0x20 && readByte(0x01) == 0x04 && readByte(0xFE) == PRESCALE;
  }
public:
  Settings load() { return journal.read(); }
  bool beginWatchdog() { watchdog = WDT.begin(1700); return watchdog; }
  bool store(const Settings &data) override { return journal.save(data); }
  // Rail in millivolts. The ADC reference is the 5 V logic supply, so this
  // follows the USB voltage by a few percent.
  static uint16_t railMillivolts() { return uint32_t(analogRead(SENSE_PIN)) * 10000 / 1023; }

  void inhibit() override {
    pinMode(OE_PIN, INPUT_PULLUP);   // R11 also holds this high during reset
    digitalWrite(POWER_PIN, LOW);    // R16 also holds this low during reset
    pinMode(POWER_PIN, OUTPUT);
  }
  bool prepare() override {
    inhibit();
    delayMicroseconds(25);
    if (digitalRead(OE_PIN) != HIGH || !writeByte(0x00, 0x30) ||
        !writeByte(0xFE, PRESCALE) || !writeByte(0x01, 0x04)) return false;
    // Clear stale PWM on every output, including unused ports.
    if (!writeByte(0xFD, 0x10) || !writeByte(0x00, 0x20)) return false;
    delayMicroseconds(650);
    return configured();
  }
  bool powerUp() override {
    digitalWrite(POWER_PIN, HIGH);
    for (int i = 0; i < 40; ++i) {   // C1 charges in a few milliseconds
      delay(5);
      if (i > 3 && railGood()) return true;
    }
    return false;
  }
  bool railGood() override {
    const uint16_t mv = railMillivolts();
    return mv > 4200 && mv < 5800;
  }
  bool enable() override {
    if (!watchdog || digitalRead(OE_PIN) != HIGH) return false;
    pinMode(OE_PIN, OUTPUT);
    digitalWrite(OE_PIN, LOW);
    return digitalRead(OE_PIN) == LOW;
  }
  bool healthy() override { return digitalRead(OE_PIN) == LOW && configured(); }
  bool send(const uint16_t *us) override {
    // Eight channels need 33 bytes. All outputs latch together on STOP.
    Wire.beginTransmission(ADDRESS);
    Wire.write(0x06);
    for (uint8_t ch = 0; ch < CH_COUNT; ++ch) {
      const uint16_t on = ch * 512;  // Spread rising edges over the cycle
      const uint16_t ticks = (uint32_t(us[ch]) * 25 + 61) / (PRESCALE + 1);
      const uint16_t off = !us[ch] ? 0x1000 : (on + ticks) & 0x0FFF;
      Wire.write(uint8_t(on));
      Wire.write(uint8_t(on >> 8));
      Wire.write(uint8_t(off));
      Wire.write(uint8_t(off >> 8));
    }
    return Wire.endTransmission() == 0;
  }
};

// SSD1309 or SSD1306 face on the 3.3 V Qwiic bus. It is optional: the hand
// works without it, and a missing panel can never block the servo bus.
class Oled {
  static constexpr uint8_t PANEL = 0x3C;
  Face face;
  uint8_t shown[1024];
  bool ready = false;
  uint8_t cursor = 0;
  uint32_t lastDraw = 0;
  bool command(const uint8_t *bytes, size_t n) {
    Wire1.beginTransmission(PANEL);
    Wire1.write(uint8_t(0x00));
    Wire1.write(bytes, n);
    return Wire1.endTransmission() == 0;
  }
public:
  bool begin() {
    static const uint8_t setup[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x02,
        0xA1, 0xC8, 0xDA, 0x12, 0x81, 0x9F, 0xD9, 0xF1, 0xDB, 0x34, 0xA4, 0xA6, 0xAF};
    Wire1.begin();
    Wire1.setClock(400000);
    memset(shown, 0xFF, sizeof shown);  // Forces a full first draw
    return ready = command(setup, sizeof setup);
  }
  // Sends at most one 32 byte tile per call, under 1 ms at 400 kHz.
  void update(Mood mood, uint32_t now) {
    if (!ready) return;
    if (now - lastDraw >= 60) { lastDraw = now; face.draw(mood, now); }
    for (uint8_t i = 0; i < 32; ++i) {
      cursor = (cursor + 1) & 31;
      const uint16_t at = cursor * 32;
      if (!memcmp(shown + at, face.pixels + at, 32)) continue;
      const uint8_t column = (cursor & 3) * 32;
      const uint8_t address[] = {uint8_t(0xB0 | cursor >> 2), uint8_t(column & 15), uint8_t(0x10 | column >> 4)};
      if (!command(address, 3)) { ready = false; return; }
      Wire1.beginTransmission(PANEL);
      Wire1.write(uint8_t(0x40));
      Wire1.write(face.pixels + at, 32);
      if (Wire1.endTransmission() != 0) { ready = false; return; }
      memcpy(shown + at, face.pixels + at, 32);
      return;
    }
  }
};

// The UNO's own LED matrix names the letter being shown.
class Matrix {
  ArduinoLEDMatrix matrix;
  bool ready = false;
  char last = 0;
public:
  void begin() { ready = matrix.begin(); }
  void show(char glyph) {
    if (!ready || glyph == last) return;
    last = glyph;
    struct Icon { char key; uint8_t rows[7]; };
    static const Icon icons[] = {
      {'-', {0,0,0,31,0,0,0}}, {'+', {0,10,10,0,17,14,0}}, {'!', {4,4,4,4,4,0,4}},
      {'>', {0,8,4,2,4,8,0}}, {'=', {0,0,31,0,31,0,0}}, {'*', {0,10,31,31,14,4,0}},
      {'A', {14,17,17,31,17,17,17}}, {'B', {30,17,17,30,17,17,30}}, {'C', {14,17,16,16,16,17,14}},
      {'D', {30,17,17,17,17,17,30}}, {'F', {31,16,16,30,16,16,16}}, {'I', {31,4,4,4,4,4,31}},
      {'L', {16,16,16,16,16,16,31}}, {'O', {14,17,17,17,17,17,14}}, {'S', {15,16,16,14,1,1,30}},
      {'U', {17,17,17,17,17,17,14}}, {'V', {17,17,17,17,17,10,4}}, {'W', {17,17,17,21,21,27,17}},
      {'Y', {17,17,10,4,4,4,4}}, {'4', {2,6,10,18,31,2,2}}, {'5', {31,16,30,1,1,17,14}}
    };
    uint8_t pixels[8][12] = {};
    for (const Icon &icon : icons) {
      if (icon.key != glyph) continue;
      for (int row = 0; row < 7; ++row)
        for (int col = 0; col < 5; ++col) pixels[row][3 + col] = (icon.rows[row] >> (4 - col)) & 1;
    }
    matrix.renderBitmap(pixels, 8, 12);
  }
};
}  // namespace sm
