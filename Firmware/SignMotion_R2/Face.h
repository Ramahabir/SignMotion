#pragma once
#include "Motion.h"

namespace sm {
// Draws a 128 x 64 face. Pure drawing code, so the tests can render it on a PC.
class Face {
public:
  uint8_t pixels[1024];
  void draw(Mood mood, uint32_t now) {
    memset(pixels, 0, sizeof pixels);
    const uint32_t cycle = now % 4200;
    int open = 15;                                     // Half height of an eye
    if (mood != Mood::Happy && mood != Mood::Love && cycle < 180)
      open = cycle < 90 ? 15 - int(cycle) / 7 : 2 + int(cycle - 90) / 7;
    const int drift = mood == Mood::Calm ? glance(now) : 0;
    const int bob = mood == Mood::Happy || mood == Mood::Love ? int((now / 180) % 2) : 0;
    for (int side = -1; side <= 1; side += 2) {
      const int cx = 64 + side * 26 + drift, cy = 27 - bob;
      switch (mood) {
        case Mood::Sleep: arc(cx, cy, 11, 5, true); break;
        case Mood::Happy: arc(cx, cy + 5, 12, 12, false); break;
        case Mood::Love: heart(cx, cy); break;
        case Mood::Focus: eye(cx, cy, 11, open * 3 / 4, 0, 2); break;
        case Mood::Show: eye(cx, cy, 11, open, 0, -5); break;
        case Mood::Care: eye(cx, cy, 10, open * 4 / 5, 0, 3); brow(cx, cy - 20, side, 4); break;
        case Mood::Worry: eye(cx, cy, 8, open * 2 / 3, 0, 0); brow(cx, cy - 18, side, 6); break;
        default: eye(cx, cy, 11, open, drift / 2, 0);
      }
    }
    const int m = 50 - bob;
    switch (mood) {
      case Mood::Sleep: line(58, 50, 70, 50); break;
      case Mood::Focus: line(57, 52, 71, 52); break;
      case Mood::Worry: arc(64, 56, 9, 5, false); break;
      case Mood::Happy: case Mood::Love: arc(64, m, 14, 9, true); break;
      default: arc(64, m, 10, 5, true);
    }
  }
  bool get(int x, int y) const { return pixels[x + (y / 8) * 128] >> (y & 7) & 1; }
private:
  static int glance(uint32_t now) {
    const uint32_t t = now % 9000;
    return t > 5200 && t < 6200 ? 6 : t > 7000 && t < 7800 ? -6 : 0;
  }
  void set(int x, int y, bool on = true) {
    if (x < 0 || y < 0 || x > 127 || y > 63) return;
    uint8_t &b = pixels[x + (y / 8) * 128];
    if (on) b |= 1 << (y & 7); else b &= ~(1 << (y & 7));
  }
  void ellipse(int cx, int cy, int rx, int ry, bool on) {
    if (rx < 1 || ry < 1) { if (on) line(cx - rx, cy, cx + rx, cy); return; }
    for (int y = -ry; y <= ry; ++y)
      for (int x = -rx; x <= rx; ++x)
        if (int32_t(x) * x * ry * ry + int32_t(y) * y * rx * rx <= int32_t(rx) * rx * ry * ry) set(cx + x, cy + y, on);
  }
  void eye(int cx, int cy, int rx, int ry, int lookX, int lookY) {
    ellipse(cx, cy, rx, ry, true);
    if (ry > 6) ellipse(cx - 3 + lookX, cy - 5 + lookY / 2, 3, 3, false);
  }
  void line(int x0, int y0, int x1, int y1) {
    const int n = x1 - x0;
    for (int i = 0; i <= n; ++i)
      for (int t = 0; t < 3; ++t) set(x0 + i, y0 + (y1 - y0) * i / (n ? n : 1) + t);
  }
  void arc(int cx, int cy, int half, int depth, bool smile) {
    for (int x = -half; x <= half; ++x) {
      const int d = depth - depth * x * x / (half * half);
      for (int t = 0; t < 3; ++t) set(cx + x, cy + (smile ? d : -d) + t);
    }
  }
  void brow(int cx, int cy, int side, int slope) {     // Raised in the middle
    for (int x = -9; x <= 9; ++x)
      for (int t = 0; t < 3; ++t) set(cx + x, cy + side * x * slope / 18 + t);
  }
  void heart(int cx, int cy) {
    ellipse(cx - 6, cy - 5, 6, 6, true);
    ellipse(cx + 6, cy - 5, 6, 6, true);
    for (int y = 0; y <= 14; ++y)
      for (int x = -(12 - y * 12 / 14); x <= 12 - y * 12 / 14; ++x) set(cx + x, cy - 3 + y);
  }
};
}  // namespace sm
