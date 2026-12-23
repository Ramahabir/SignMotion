#pragma once
#include "Calibration.h"
#include "Shapes.h"
#include <stdio.h>

namespace sm {
constexpr const char *LETTERS = "ABILSUVWYCDFO45";
constexpr uint8_t LEARN_COUNT = 13;  // The digits 4 and 5 are playable but not taught

inline const Shape &shapeFor(char letter) {
  for (const Shape &shape : shapes) if (shape.code == letter) return shape;
  return shapes[0];
}

// Everything the controller needs from the board. The tests supply a fake one.
struct Hardware {
  virtual void inhibit() = 0;                  // Signals off and servo power off
  virtual bool prepare() = 0;                  // Driver present and configured
  virtual bool send(const uint16_t *us) = 0;
  virtual bool powerUp() = 0;                  // Servo rail on and in range
  virtual bool enable() = 0;                   // Signals on
  virtual bool healthy() = 0;
  virtual bool railGood() = 0;
  virtual bool store(const Settings &data) = 0;
};

enum class Mode { Idle, Armed, Calibration, Test, Fault };
enum class Step { Still, LiftClear, SwingHome, LiftDown, Fingers, Raise, Swing, Settle, Hold, Wag, Inspect, Single, Wake };
enum class Source { USB, Web };
enum class Mood { Sleep, Calm, Focus, Show, Happy, Care, Love, Worry };

inline bool integer(const char *s, int &out) {
  bool negative = *s == '-';
  if (*s == '-' || *s == '+') ++s;
  if (!*s) return false;
  int n = 0;
  while (*s) {
    if (*s < '0' || *s > '9' || n > 999) return false;
    n = n * 10 + (*s++ - '0');
  }
  out = negative ? -n : n;
  return true;
}

// Remembers how each letter felt and picks the least comfortable one next.
class Lesson {
  uint8_t comfort[LEARN_COUNT] = {};
  int last = -1;
public:
  uint8_t pace = 3;  // 1 slowest, 5 fastest
  char next() {
    int best = -1;
    for (int k = 1; k <= LEARN_COUNT; ++k) {
      int i = (last + k) % LEARN_COUNT;
      if (last < 0) i = k - 1;
      if (best < 0 || comfort[i] < comfort[best]) best = i;
    }
    last = best;
    return LETTERS[best];
  }
  void select(char c) {
    const char *p = strchr(LETTERS, c);
    if (c && p && p - LETTERS < LEARN_COUNT) last = int(p - LETTERS);
  }
  void feel(int score) {  // 0 hard, 1 okay, 2 easy
    if (score == 0) { if (pace > 1) --pace; if (last >= 0) comfort[last] = 0; }
    if (score == 1 && last >= 0 && comfort[last] < 3) ++comfort[last];
    if (score == 2) { if (pace < 5) ++pace; if (last >= 0) comfort[last] = comfort[last] < 2 ? comfort[last] + 2 : 3; }
  }
  char current() const { return last < 0 ? 0 : LETTERS[last]; }
  uint8_t level(int i) const { return comfort[i]; }
};

class Controller {
  Hardware &board;
  Settings config = {};
  Mode mode = Mode::Idle;
  Step phase = Step::Still;
  Source owner = Source::USB;
  Mood feeling = Mood::Sleep;
  Lesson lesson;
  uint32_t lastInput = 0, lastWeb = 0, lastFrame = 0, lastCheck = 0, moodUntil = 0;
  uint16_t pulse[CH_COUNT] = {}, origin[CH_COUNT] = {}, goal[CH_COUNT] = {}, wait[CH_COUNT] = {};
  uint16_t elapsed = 0, duration = 0, stagger = 0;
  Range pending = {};
  int selected = -1;
  char sequence[13] = {};
  char posed = '-';
  uint8_t index = 0, times = 1, round = 1, view = 50, bench = 0, wags = 0, wagSize = 0, badRail = 0, woken = 0;
  const char *message = "Outputs off";

  void stop(const char *text, bool fault = false) {
    board.inhibit();
    mode = fault ? Mode::Fault : Mode::Idle;
    feeling = fault ? Mood::Worry : Mood::Sleep;
    phase = Step::Still;
    selected = -1;
    pending = {};
    view = 50;
    posed = '-';
    sequence[0] = 0;
    index = wags = badRail = 0;
    round = 1;
    memset(pulse, 0, sizeof pulse);
    message = text;
  }
  void fault() { stop("Servo driver not answering. Check the J2 harness", true); }

  uint16_t at(uint8_t ch, uint8_t percent) const { return config.axis[ch].at(percent); }

  bool start(Mode requested, int ch, Source source, uint32_t now) {
    board.inhibit();
    memset(pulse, 0, sizeof pulse);
    if (requested == Mode::Armed) {
      // The hand may have lost power in any pose. Raise the thumb alone first,
      // the other servos join one by one in advance().
      pulse[LIFT] = at(LIFT, 100);
    } else if (requested == Mode::Calibration) {
      pulse[ch] = 1500;
    } else {
      bench = ch == WRIST ? 50 : 0;
      pulse[ch] = at(ch, bench);
    }
    if (!board.prepare() || !board.send(pulse)) { fault(); return false; }
    if (!board.powerUp()) {
      stop("No servo power. Check the adapter, fuse and power button", true);
      return false;
    }
    if (!board.enable()) { fault(); return false; }
    selected = ch;
    pending = {};
    posed = '-';
    mode = requested;
    owner = source;
    lastWeb = lastInput = lastFrame = lastCheck = now;
    feeling = Mood::Calm;
    if (requested == Mode::Armed) { woken = 0; begin(Step::Wake, 600); }
    message = requested == Mode::Armed ? "Waking up" :
              requested == Mode::Calibration ? "Center pulse" : "Single axis";
    return true;
  }

  // Slower paces stretch every move. A phase with nothing to do ends at once.
  void begin(Step next, uint16_t milliseconds) {
    static const uint8_t stretch[] = {18, 14, 10, 9, 8};
    memcpy(origin, pulse, sizeof pulse);
    memcpy(goal, pulse, sizeof pulse);
    memset(wait, 0, sizeof wait);
    phase = next;
    elapsed = stagger = 0;
    duration = uint32_t(milliseconds) * stretch[lesson.pace - 1] / 10;
  }
  void skipIfStill() { if (!memcmp(goal, pulse, sizeof pulse)) duration = 20; }
  bool crossing(char code) const { return shapeFor(code).swing > SWING_UP; }

  void release() {
    begin(Step::LiftClear, 420);
    if (crossing(posed)) goal[LIFT] = at(LIFT, 100);
    skipIfStill();
  }
  void wag(uint8_t size, uint8_t count) { wagSize = size; wags = count; }

  void advance(uint32_t now) {
    const char target = sequence[0] ? sequence[index] : '-';
    const Shape &shape = shapeFor(target);
    switch (phase) {
      case Step::Wake: {
        static const uint8_t order[] = {SWING, 0, 1, 2, 3, SPREAD, WRIST};
        if (woken == sizeof order) {
          begin(Step::LiftDown, 380);
          goal[LIFT] = at(LIFT, 0);
          break;
        }
        const uint8_t ch = order[woken++];
        pulse[ch] = at(ch, ch == SWING ? shapes[0].swing : ch == WRIST ? 50 : 0);
        if (!board.send(pulse)) { fault(); break; }
        begin(Step::Wake, ch == SWING ? 700 : 200);
        break;
      }
      case Step::LiftClear:
        begin(Step::SwingHome, 520);
        goal[SWING] = at(SWING, shapes[0].swing);
        skipIfStill();
        break;
      case Step::SwingHome:
        begin(Step::LiftDown, 380);
        goal[LIFT] = at(LIFT, 0);
        skipIfStill();
        break;
      case Step::LiftDown:
        begin(Step::Fingers, 780);
        for (int i = 0; i < 4; ++i) {
          goal[i] = at(i, shape.curl[i]);
          wait[i] = i * 70;             // Spread the starting current of the servos
        }
        goal[SPREAD] = at(SPREAD, shape.spread);
        goal[WRIST] = at(WRIST, view);
        stagger = 210;
        duration += stagger;
        skipIfStill();
        posed = target;
        break;
      case Step::Fingers:
        begin(Step::Raise, 360);
        if (crossing(target)) goal[LIFT] = at(LIFT, 100);
        skipIfStill();
        break;
      case Step::Raise:
        begin(Step::Swing, 560);
        goal[SWING] = at(SWING, shape.swing);
        skipIfStill();
        break;
      case Step::Swing:
        begin(Step::Settle, 360);
        goal[LIFT] = at(LIFT, shape.lift);
        skipIfStill();
        break;
      case Step::Settle:
        if (wags) { nextWag(); break; }
        if (!sequence[0]) { settle(now); break; }
        begin(Step::Hold, 1700);
        feeling = target == '*' ? Mood::Love : Mood::Show;
        break;
      case Step::Wag:
        if (wags) { nextWag(); break; }
        if (!sequence[0]) { settle(now); break; }
        begin(Step::Hold, 700);
        break;
      case Step::Hold:
        if (sequence[index + 1]) ++index;
        else if (round < times) { ++round; index = 0; }
        else { sequence[0] = 0; index = 0; }
        feeling = Mood::Focus;
        release();
        break;
      case Step::Single:
      case Step::Inspect:
        settle(now);
        break;
      case Step::Still:
        break;
    }
  }
  void nextWag() {
    --wags;
    begin(Step::Wag, wags ? 420 : 300);
    int side = wags ? (wags & 1 ? wagSize : -int(wagSize)) : 0;
    int v = int(view) + side;
    goal[WRIST] = at(WRIST, v < 0 ? 0 : v > 100 ? 100 : v);
  }
  void settle(uint32_t now) {
    phase = Step::Still;
    lastInput = now;
    if (feeling == Mood::Focus) feeling = Mood::Calm;
    if (feeling == Mood::Happy || feeling == Mood::Care) moodUntil = now + 2500;
    message = mode == Mode::Test ? "Bench target reached" : view != 50 ? "View set" :
              lesson.current() ? "How did that feel?" : "Hand open";
  }

  bool play(const char *letters) {
    size_t length = strlen(letters);
    if (!length || length > 12) return false;
    for (size_t i = 0; i < length; ++i) if (!strchr(LETTERS, letters[i])) return false;
    show(letters);
    lesson.select(letters[length - 1]);
    return true;
  }
  void show(const char *codes) {
    strcpy(sequence, codes);
    round = 1;
    index = 0;
    wags = 0;
    feeling = Mood::Focus;
    release();
    message = "Showing";
  }

  const char *calibrate(const char *command) {
    if (strncmp(command, "JOG ", 4) == 0) {
      int delta;
      if (!integer(command + 4, delta) ||
          (delta != -25 && delta != -10 && delta != 10 && delta != 25))
        return "Use -25, -10, 10 or 25 microseconds";
      const int next = pulse[selected] + delta;
      const int range = selected == WRIST ? 250 : 900;
      if (next < 1500 - range || next > 1500 + range) return "Pulse limit reached";
      pulse[selected] = next;
      if (!board.send(pulse)) { fault(); return message; }
      message = "Jog applied";
    } else if (!strcmp(command, "MARK START")) {
      pending.start = pulse[selected];
      message = "Start marked";
    } else if (!strcmp(command, "MARK END")) {
      pending.end = pulse[selected];
      message = "End marked";
    } else if (!strcmp(command, "SAVE")) {
      if (!pending.valid(selected))
        return selected == WRIST ? "Mark both sides around 1500, midpoint within 25 us" :
                                   "Mark both ends at least 50 us apart";
      Settings next = config;
      next.axis[selected] = pending;
      next.saved |= bitFor(selected);
      stop("Axis saved");
      if (!board.store(next)) { stop("Save failed, inspect EEPROM", true); return message; }
      config = next;
    } else return "Use JOG, MARK, SAVE or OFF";
    return nullptr;
  }

public:
  explicit Controller(Hardware &hardware) : board(hardware) {}
  void begin(const Settings &data) {
    stop("Outputs off");
    config = data.valid() ? data : Settings{};
    if (!board.prepare()) fault();
  }
  bool active() const { return mode != Mode::Idle && mode != Mode::Fault; }
  bool moving() const { return phase != Step::Still; }
  Mode currentMode() const { return mode; }
  Step currentStep() const { return phase; }
  Mood mood() const { return feeling; }
  const Lesson &progress() const { return lesson; }
  uint16_t width(int ch) const { return pulse[ch]; }
  const Settings &settings() const { return config; }
  void webAlive(uint32_t now) { lastWeb = now; }
  char glyph() const {
    if (mode == Mode::Fault) return '!';
    if (mode == Mode::Idle) return '-';
    if (mode != Mode::Armed) return '=';
    if (phase == Step::Hold) return sequence[index];
    return phase == Step::Still ? '+' : '>';
  }

  const char *execute(const char *cmd, Source source, uint32_t now) {
    if (!strcmp(cmd, "OFF")) { stop("Outputs off"); return nullptr; }
    if (active() && owner != source) return "Other controller active. Use OFF first";
    int value;
    if (!active()) {
      if (!strcmp(cmd, "ARM")) {
        if (!config.complete()) return "Teach and save all eight axes first";
        return start(Mode::Armed, -1, source, now) ? nullptr : message;
      }
      if (!strncmp(cmd, "CAL ", 4) || !strncmp(cmd, "TEST ", 5)) {
        const bool test = *cmd == 'T';
        if (!integer(cmd + (test ? 5 : 4), value) || !inUse(value)) return "Use channel 0 to 7";
        if (test && !(config.saved & bitFor(value))) return "Save this axis first";
        return start(test ? Mode::Test : Mode::Calibration, value, source, now) ? nullptr : message;
      }
      if (source == Source::USB && !strncmp(cmd, "WIFI ", 5)) {
        if (!Settings::validPassword(cmd + 5)) return "Use 12-32 letters or digits";
        Settings next = config;
        memset(next.password, 0, sizeof next.password);
        strcpy(next.password, cmd + 5);
        if (!board.store(next)) return "Save failed, inspect EEPROM";
        config = next;
        message = "WiFi key saved. Reset to apply";
        return nullptr;
      }
      return "Use ARM, CAL or TEST first";
    }
    if (mode == Mode::Calibration) {
      const char *error = calibrate(cmd);
      if (!error) lastInput = now;
      return error;
    }
    if (mode == Mode::Armed && phase != Step::Wake && !strcmp(cmd, "REST")) {
      // Finish or undo the current thumb crossing before anything else moves
      sequence[0] = 0;
      index = wags = 0;
      view = 50;
      feeling = Mood::Focus;
      release();
      message = "Returning to rest";
    } else if (moving()) return "Wait for rest or use OFF";
    else if (mode == Mode::Test) {
      if (strncmp(cmd, "MOVE ", 5) || !integer(cmd + 5, value) || value < 0 || value > 100)
        return "Use MOVE 0 to MOVE 100";
      bench = value;
      begin(Step::Single, 1000);
      goal[selected] = at(selected, value);
      message = "Bench travel";
    } else if (!strncmp(cmd, "PACE ", 5)) {
      if (!integer(cmd + 5, value) || value < 1 || value > 5) return "Pace 1 to 5";
      lesson.pace = value;
      message = "Pace set";
    } else if (!strncmp(cmd, "REPEAT ", 7)) {
      if (!integer(cmd + 7, value) || value < 1 || value > 3) return "Repeat 1 to 3 times";
      times = value;
      message = "Repeat set";
    } else if (!strncmp(cmd, "VIEW ", 5)) {
      if (!integer(cmd + 5, value) || value < -20 || value > 20) return "View from -20 to 20 degrees";
      view = (value + 20) * 100 / 40;
      begin(Step::Inspect, 650);
      goal[WRIST] = at(WRIST, view);
      message = "Changing view";
    } else if (!strcmp(cmd, "LEARN")) {
      const char one[2] = {lesson.next(), 0};
      show(one);
      message = "Watch, then copy";
    } else if (!strncmp(cmd, "FEEL ", 5)) {
      if (!lesson.current()) return "Show a letter first";
      const char again[2] = {lesson.current(), 0};
      if (!strcmp(cmd + 5, "HARD")) {
        lesson.feel(0);
        show(again);
        feeling = Mood::Care;
        message = "Take your time. Once more, slower";
      } else if (!strcmp(cmd + 5, "OKAY")) {
        lesson.feel(1);
        feeling = Mood::Happy;
        moodUntil = now + 2500;
        message = "Good progress";
      } else if (!strcmp(cmd + 5, "EASY")) {
        lesson.feel(2);
        feeling = Mood::Happy;
        wag(35, 4);
        nextWag();
        message = "Well done";
      } else return "Use FEEL HARD, OKAY or EASY";
    } else if (!strcmp(cmd, "GREET")) {
      show("5");
      wag(45, 6);
      feeling = Mood::Happy;
      message = "Hello";
    } else if (!strcmp(cmd, "LOVE")) show("*");
    else if (!strncmp(cmd, "PLAY ", 5)) {
      if (!play(cmd + 5)) return "Use 1-12 of A B C D F I L O S U V W Y 4 5";
    } else return "Unknown command";
    lastInput = now;
    return nullptr;
  }

  void tick(uint32_t now) {
    if (!active()) return;
    if (owner == Source::Web && now - lastWeb >= 5000) { stop("Web link timed out"); return; }
    if (!moving() && now - lastInput >= 60000) { stop("Idle timeout"); return; }
    if (!moving() && (feeling == Mood::Happy || feeling == Mood::Care) && int32_t(now - moodUntil) >= 0)
      feeling = Mood::Calm;
    if (now - lastCheck >= 250) {
      lastCheck = now;
      if (!board.healthy()) { fault(); return; }
    }
    const uint32_t delta = now - lastFrame;
    if (delta < 20) return;
    lastFrame = now;
    // Three bad readings in a row: the button was pressed or the supply dropped.
    // The hand stays off until somebody arms it again.
    badRail = board.railGood() ? 0 : badRail + 1;
    if (badRail >= 3) { stop("Servo power lost. Check the button, then arm again", true); return; }
    if (!moving()) return;
    elapsed += delta > 40 ? 40 : delta;
    if (elapsed >= duration) elapsed = duration;
    bool changed = false;
    for (int i = 0; i < CH_COUNT; ++i) {
      const int span = int(duration) - stagger;
      int local = int(elapsed) - wait[i];
      if (local < 0) local = 0;
      const float t = elapsed == duration || local >= span ? 1.0f : float(local) / float(span);
      const float f = t * t * (3.0f - 2.0f * t);
      const uint16_t next = uint16_t(origin[i] + (int(goal[i]) - int(origin[i])) * f + 0.5f);
      if (next != pulse[i]) { pulse[i] = next; changed = true; }
    }
    if (changed && !board.send(pulse)) { fault(); return; }
    if (elapsed == duration) advance(now);
  }

  void status(char *out, size_t size, const char *error = nullptr) const {
    static constexpr const char *modes[] = {"Off", "Armed", "Teach", "Test", "Fault"};
    static constexpr const char *steps[] = {"Idle", "Thumb lift", "Thumb back", "Thumb down", "Fingers",
        "Thumb lift", "Thumb across", "Thumb settle", "Hold", "Wave", "Wrist", "Travel", "Waking"};
    static constexpr const char *moods[] = {"sleep", "calm", "focus", "show", "happy", "care", "love", "worry"};
    int n = snprintf(out, size,
      "{\"mode\":\"%s\",\"step\":\"%s\",\"mood\":\"%s\",\"note\":\"%s\",\"error\":\"%s\",\"ch\":%d,\"us\":%u,"
      "\"mark\":[%u,%u],\"mask\":%u,\"web\":%u,\"pace\":%u,\"repeat\":%u,\"round\":%u,\"view\":%d,"
      "\"bench\":%u,\"last\":\"%c\",\"queue\":\"%s\",\"index\":%u,\"pos\":[",
      modes[int(mode)], steps[int(phase)], moods[int(feeling)], message, error ? error : "", selected,
      selected >= 0 ? pulse[selected] : 0, pending.start, pending.end, config.saved, owner == Source::Web,
      lesson.pace, times, round, int(view) * 40 / 100 - 20, bench,
      lesson.current() ? lesson.current() : '-', sequence, index);
    for (int i = 0; i < CH_COUNT && n < int(size); ++i) {
      const Range &a = config.axis[i];
      int p = 0;
      if (pulse[i] && (config.saved & bitFor(i)) && mode != Mode::Calibration)
        p = 100 * (int(pulse[i]) - a.start) / (int(a.end) - a.start);
      n += snprintf(out + n, size - n, "%s%d", i ? "," : "", p);
    }
    if (n < int(size)) n += snprintf(out + n, size - n, "],\"level\":\"");
    for (int i = 0; i < LEARN_COUNT && n < int(size); ++i) n += snprintf(out + n, size - n, "%u", lesson.level(i));
    if (n < int(size)) n += snprintf(out + n, size - n, "\",\"ranges\":[");
    for (int i = 0; i < CH_COUNT && n < int(size); ++i)
      n += snprintf(out + n, size - n, "%s[%u,%u]", i ? "," : "", config.axis[i].start, config.axis[i].end);
    if (n < int(size)) snprintf(out + n, size - n, "]}");
  }
};
}  // namespace sm
