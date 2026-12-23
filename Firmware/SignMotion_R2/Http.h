#pragma once
#include <stdint.h>
#include <string.h>

namespace sm {
enum class Route { Unknown, Page, Status, Command };

// Requests carry commands in one custom header so a simple cross-origin HTML
// form cannot move the device. No CORS, cookies, body parsing, or dynamic strings.
struct Request {
  Route route = Route::Unknown;
  char command[48] = {};
  char line[160] = {};
  uint16_t total = 0, used = 0;
  bool first = true, overflow = false, malformed = false;

  bool feed(char c) {
    if (++total > 3072) { malformed = true; return true; }
    if (c == '\r') return false;
    if (c != '\n') {
      if (c == 0) malformed = true;
      if (used < sizeof(line) - 1) line[used++] = c;
      else overflow = true;
      return false;
    }
    line[used] = 0;
    if (!used) return true;
    if (first) {
      first = false;
      if (!strcmp(line, "GET / HTTP/1.1")) route = Route::Page;
      if (!strcmp(line, "GET /status HTTP/1.1")) route = Route::Status;
      if (!strcmp(line, "POST /command HTTP/1.1")) route = Route::Command;
      if (overflow) malformed = true;
    } else if (!strncasecmp(line, "X-SignMotion:", 13)) {
      const char *value = line + 13;
      while (*value == ' ') ++value;
      if (*command || !*value || overflow || strlen(value) >= sizeof command) malformed = true;
      else strcpy(command, value);
    }
    used = 0;
    overflow = false;
    return false;
  }
};
}  // namespace sm
