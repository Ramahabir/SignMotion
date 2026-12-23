#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace sm {
constexpr uint8_t CH_COUNT = 8;
// 0-3 index, middle, ring, pinky. 4 thumb swing. 5 thumb lift. 6 wrist. 7 spread.
constexpr uint8_t SWING = 4, LIFT = 5, WRIST = 6, SPREAD = 7;
constexpr uint8_t USED = 0xFF;
constexpr uint8_t bitFor(uint8_t ch) { return uint8_t(1u << ch); }
inline bool inUse(int ch) { return ch >= 0 && ch < CH_COUNT && (USED & bitFor(ch)); }

struct Range {
  uint16_t start, end;  // Open and closed, or left and right on CH6.
  uint16_t at(uint8_t percent) const {
    return (uint32_t(start) * (100 - percent) + uint32_t(end) * percent + 50) / 100;
  }
  bool valid(uint8_t ch) const {
    const int span = int(end) - int(start);
    if (span > -50 && span < 50) return false;
    if (ch == WRIST) {
      // Limit yaw around the horn installation datum. Either polarity is valid.
      return start >= 1250 && start <= 1750 && end >= 1250 && end <= 1750
          && ((start < 1500 && end > 1500) || (end < 1500 && start > 1500))
          && at(50) >= 1475 && at(50) <= 1525;
    }
    return inUse(ch) && start >= 600 && start <= 2400 && end >= 600 && end <= 2400;
  }
};

struct Settings {
  Range axis[CH_COUNT];
  char password[33];
  uint8_t saved;
  bool complete() const { return saved == USED; }
  bool valid() const {
    if (saved & ~USED) return false;
    for (uint8_t i = 0; i < CH_COUNT; ++i) {
      if ((saved & bitFor(i)) && !axis[i].valid(i)) return false;
    }
    return password[32] == 0 && (password[0] == 0 || validPassword(password));
  }
  static bool validPassword(const char *s) {
    size_t len = strlen(s);
    if (len < 12 || len > 32) return false;
    for (size_t i = 0; i < len; ++i) {
      char c = s[i];
      if (!(c >= 'a' && c <= 'z') && !(c >= 'A' && c <= 'Z') &&
          !(c >= '0' && c <= '9')) return false;
    }
    return true;
  }
};

// Independent 1 KiB data-flash erase blocks on RA4M1. Preserve the last valid
// record if power fails during an edit. The checksum detects accidental damage.
struct Record {
  uint32_t version;
  uint32_t generation;
  Settings settings;
  uint16_t checksum;
  uint16_t calculate() const {
    uint16_t value = 0xFFFF;
    const uint8_t *bytes = reinterpret_cast<const uint8_t *>(this);
    for (size_t i = 0; i < offsetof(Record, checksum); ++i) {
      value ^= uint16_t(bytes[i]) << 8;
      for (uint8_t bitIndex = 0; bitIndex < 8; ++bitIndex)
        value = (value & 0x8000) ? (value << 1) ^ 0x1021 : value << 1;
    }
    return value;
  }
  bool valid() const {
    return version == 0x534D0201u && checksum == calculate() && settings.valid();
  }
};
static_assert(sizeof(Record) <= 1024, "EEPROM slot too small");

template<class Storage>
class Journal {
  Storage &storage;
  uint32_t generation = 0;
  int active = -1;
public:
  explicit Journal(Storage &device) : storage(device) {}
  Settings read() {
    Settings result = {};
    active = -1;
    for (int slot = 0; slot < 2; ++slot) {
      Record copy;
      storage.get(slot * 1024, copy);
      if (copy.valid() && (active < 0 || int32_t(copy.generation - generation) > 0)) {
        active = slot;
        generation = copy.generation;
        result = copy.settings;
      }
    }
    return result;
  }
  bool save(const Settings &data) {
    if (!data.valid()) return false;
    int slot = active == 0 ? 1 : 0;
    Record next = {};
    next.version = 0x534D0201u;
    next.generation = generation + 1;
    next.settings = data;
    next.checksum = next.calculate();
    storage.put(slot * 1024, next);
    Record check;
    storage.get(slot * 1024, check);
    if (!check.valid() || memcmp(&check, &next, offsetof(Record, checksum)) != 0) return false;
    active = slot;
    generation = next.generation;
    return true;
  }
};
}  // namespace sm
