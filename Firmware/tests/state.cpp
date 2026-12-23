// Host tests for the real firmware logic. Build: zig c++ -std=c++17 state.cpp
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "../SignMotion_R2/Face.h"
#include "../SignMotion_R2/Http.h"
#include <assert.h>
#include <stdlib.h>
using namespace sm;

struct FakeBoard : Hardware {
  bool enabled = false, powered = false, present = true, writable = true, supply = true;
  Settings saved = {};
  void inhibit() override { enabled = powered = false; }
  bool prepare() override { return present; }
  bool send(const uint16_t *us) override {
    for (int i = 0; i < CH_COUNT; ++i) if (us[i]) assert(us[i] >= 600 && us[i] <= 2400);
    return present;
  }
  bool powerUp() override { powered = supply; return powered; }
  bool enable() override { assert(powered); enabled = present; return enabled; }
  bool healthy() override { return present; }
  bool railGood() override { return supply; }
  bool store(const Settings &next) override { if (writable) saved = next; return writable; }
};
struct Storage {
  Record slots[2] = {};
  bool damage = false;
  void get(int addr, Record &r) { r = slots[addr / 1024]; }
  void put(int addr, const Record &r) { slots[addr / 1024] = r; if (damage) ++slots[addr / 1024].checksum; }
};
static Settings example() {
  Settings c = {};
  for (int i = 0; i < CH_COUNT; ++i) c.axis[i] = {850, 2150};
  c.axis[2] = {2150, 850};  // Inverted ring servo
  c.axis[WRIST] = {1280, 1720};
  c.saved = USED;
  assert(c.valid());
  return c;
}

void testJournal() {
  Storage memory;
  Journal<Storage> journal(memory);
  assert(!journal.read().complete());
  Settings known = example();
  assert(journal.save(known) && journal.read().complete());
  memory.damage = true;
  known.axis[0].start = 800;
  assert(!journal.save(known) && journal.read().axis[0].start == 850);
  memory.damage = false;
  assert(journal.save(known) && journal.read().axis[0].start == 800);
}
void testRequest() {
  Request good;
  const char *req = "POST /command HTTP/1.1\r\nHost: unit\r\nx-signmotion: PLAY WOW\r\n\r\n";
  for (size_t i = 0; i < strlen(req); ++i) assert(good.feed(req[i]) == (req[i + 1] == 0));
  assert(!good.malformed && good.route == Route::Command && !strcmp(good.command, "PLAY WOW"));
  Request bad;
  for (req = "POST /command HTTP/1.1\r\nX-SignMotion: OFF\r\nX-SignMotion: ARM\r\n\r\n"; *req; ++req) bad.feed(*req);
  assert(bad.malformed);
}

struct Rig {
  FakeBoard board;
  Controller hand{board};
  Settings set = example();
  uint32_t now = 0xFFFFFF00u;  // Crosses the millis() wrap during the first motion
  const char *run(const char *cmd) { return hand.execute(cmd, Source::USB, now); }
  int pct(int ch) const {
    const Range &a = set.axis[ch];
    return (200 * (int(hand.width(ch)) - a.start) / (int(a.end) - a.start) + 1) / 2;
  }
  // One frame plus the rules that the CAD collision check relies on
  void tick() {
    uint16_t before[CH_COUNT];
    for (int i = 0; i < CH_COUNT; ++i) before[i] = hand.width(i);
    const bool waking = hand.currentStep() == Step::Wake;
    now += 20;
    hand.tick(now);
    if (!hand.active() || hand.currentMode() != Mode::Armed || waking) return;
    bool fingers = before[SPREAD] != hand.width(SPREAD), swung = before[SWING] != hand.width(SWING);
    for (int i = 0; i < 4; ++i) fingers |= before[i] != hand.width(i);
    if (fingers) assert(!swung && pct(SWING) == shapes[0].swing && pct(LIFT) == 0);
    if (swung && pct(SWING) > SWING_UP + 1) assert(pct(LIFT) == 100);
  }
  bool arm() { if (run("ARM")) return false; finish(); return true; }
  int finish() { int n = 0; while (hand.moving()) { tick(); assert(++n < 6000); } return n * 20; }
};

void testCalibration() {
  Rig r;
  r.hand.begin(Settings{});
  assert(r.run("ARM") && r.run("TEST 0") && r.run("CAL 8") && r.run("WIFI tooShort") && !r.run("WIFI LocalTestOnly123"));
  assert(!r.run("CAL 6") && r.hand.width(6) == 1500 && r.hand.width(0) == 0 && r.board.powered);
  assert(r.run("SAVE") && r.run("JOG 100") && r.run("JOG 10x"));
  for (int i = 0; i < 10; ++i) assert(!r.run("JOG 25"));
  assert(r.run("JOG 10") && !r.run("MARK START"));
  for (int i = 0; i < 20; ++i) assert(!r.run("JOG -25"));
  assert(!r.run("MARK END") && !r.run("SAVE") && !r.board.enabled && !r.board.powered);
  assert(!r.run("TEST 6") && r.run("MOVE 101") && !r.run("MOVE 25"));
  r.finish();
  assert(r.hand.width(6) == 1625);
  assert(!r.run("OFF") && !r.run("CAL 7") && !r.run("MARK START"));
  for (int i = 0; i < 36; ++i) assert(!r.run("JOG 25"));
  assert(r.hand.width(7) == 2400 && r.run("JOG 10"));
  r.board.writable = false;
  assert(!r.run("MARK END") && r.run("SAVE") && !r.board.enabled && !(r.hand.settings().saved & bitFor(7)));
}

void testEveryPair() {  // Each letter into each other letter, both thumb rules on
  Rig r;
  r.hand.begin(example());
  assert(r.arm() && !r.run("PACE 5"));
  for (const char *a = LETTERS; *a; ++a) for (const char *b = LETTERS; *b; ++b) {
    char cmd[] = "PLAY AA";
    cmd[5] = *a; cmd[6] = *b;
    assert(!r.run(cmd));
    int holds = 0;
    Step previous = Step::Still;
    for (int n = 0; r.hand.moving(); ++n) {
      assert(n < 3000);
      r.tick();
      if (r.hand.currentStep() == Step::Hold && previous != Step::Hold) {
        const Shape &s = shapeFor(r.hand.glyph());
        assert(r.hand.glyph() == cmd[5 + holds++]);
        for (int i = 0; i < 4; ++i) assert(r.pct(i) == s.curl[i]);
        assert(r.pct(SPREAD) == s.spread && r.pct(SWING) == s.swing && r.pct(LIFT) == s.lift);
      }
      previous = r.hand.currentStep();
    }
    assert(holds == 2 && r.pct(0) == 0 && r.pct(SWING) == shapes[0].swing);
  }
}

void testRestAnywhere() {  // REST at any instant still obeys the thumb rules
  for (int cut = 0; cut < 420; cut += 7) {
    Rig r;
    r.hand.begin(example());
    assert(r.arm() && !r.run("PLAY SB"));
    for (int i = 0; i < cut && r.hand.moving(); ++i) r.tick();
    assert(!r.run("REST"));
    r.finish();
    assert(r.pct(0) == 0 && r.pct(LIFT) == 0 && r.hand.width(WRIST) == 1500);
  }
}

void testSafety() {
  Rig r;
  r.hand.begin(example());
  r.board.supply = false;                               // Power button open
  assert(r.run("ARM") && r.hand.currentMode() == Mode::Fault && !r.board.enabled);
  r.board.supply = true;
  assert(r.arm() && r.run("PLAY HELLO") && r.run("PLAY B*") && r.run("PLAY ") && r.run("PLAY AAAAAAAAAAAAA"));
  assert(!r.run("PLAY S"));
  for (int i = 0; i < 40; ++i) r.tick();
  r.board.supply = false;
  r.tick(); r.tick();
  assert(r.board.enabled);                              // A short dip is tolerated
  r.tick();
  assert(!r.board.enabled && !r.board.powered && r.hand.mood() == Mood::Worry);
  r.board.supply = true;
  for (int i = 0; i < 100; ++i) r.tick();
  assert(!r.board.enabled);                             // Never restarts by itself
  assert(r.arm());
  r.now += 60001; r.tick();
  assert(!r.board.enabled);
  assert(!r.hand.execute("ARM", Source::Web, r.now) && r.run("PLAY A"));
  r.now += 5010; r.tick();
  assert(!r.board.enabled);
  assert(r.arm() && !r.run("PLAY WOW"));
  r.board.present = false; r.now += 300; r.tick();
  assert(r.hand.currentMode() == Mode::Fault && r.run("ARM"));
}

void testWake() {  // Power may return with the thumb still across a closed fist
  Rig r;
  r.hand.begin(example());
  assert(!r.run("ARM"));
  for (int i = 0; i < CH_COUNT; ++i) assert(i == LIFT ? r.pct(i) == 100 : r.hand.width(i) == 0);
  assert(r.run("REST") && r.run("PLAY A"));
  uint32_t last = r.now;
  int powered = 1;
  while (r.hand.currentStep() == Step::Wake) {
    r.tick();
    int n = 0;
    for (int i = 0; i < CH_COUNT; ++i) n += r.hand.width(i) != 0;
    assert(n <= powered + 1);                           // One servo joins at a time
    if (n > powered) { assert(r.now - last >= 180); last = r.now; powered = n; assert(r.pct(LIFT) == 100 && r.pct(SWING) == shapes[0].swing); }
  }
  r.finish();
  assert(powered == CH_COUNT && r.pct(LIFT) == 0 && r.pct(0) == 0 && !r.run("PLAY A"));
}

void testLesson() {
  Rig r;
  r.hand.begin(example());
  assert(r.arm() && r.run("FEEL EASY") && !r.run("LEARN"));
  int normal = r.finish();
  assert(r.hand.progress().current() == 'A');
  assert(!r.run("FEEL HARD") && r.hand.mood() == Mood::Care && r.hand.progress().pace == 2);
  int slower = r.finish();
  assert(slower > normal * 5 / 4 && r.hand.progress().current() == 'A');
  assert(!r.run("FEEL EASY") && r.hand.mood() == Mood::Happy);
  r.finish();
  assert(r.hand.width(WRIST) == 1500 && r.hand.progress().level(0) == 2);
  assert(!r.run("LEARN") && r.hand.progress().current() == 'B');
  r.finish();
  assert(!r.run("FEEL OKAY") && r.hand.progress().level(1) == 1);
  char seen[LEARN_COUNT + 1] = {};
  for (int i = 0; i < LEARN_COUNT - 2; ++i) { assert(!r.run("LEARN")); r.finish(); seen[i] = r.hand.progress().current(); assert(!r.run("FEEL EASY")); r.finish(); }
  assert(!strcmp(seen, "ILSUVWYCDFO") && r.hand.progress().pace == 5);
  assert(!r.run("LEARN") && r.hand.progress().current() == 'B');  // Least comfortable comes back first
  r.finish();
  assert(!r.run("GREET"));
  int waves = 0; bool side = false;
  while (r.hand.moving()) { r.tick(); bool now = r.hand.width(WRIST) > 1550; if (now && !side) ++waves; side = now; }
  assert(waves == 3 && r.hand.width(WRIST) == 1500);
}

void testStatus() {
  Rig r;
  r.hand.begin(example());
  assert(r.arm() && !r.run("PLAY AAAAAAAAAAAA"));
  char json[900];
  r.hand.status(json, sizeof json, "No servo power. Check the adapter, fuse and power button");
  assert(strlen(json) < 860 && json[strlen(json) - 1] == '}');
  char tiny[64];
  r.hand.status(tiny, sizeof tiny);
  assert(strlen(tiny) < sizeof tiny);
}

void faces() {  // P1 bitmaps for a visual check
  Face f;
  for (int m = 0; m < 8; ++m) {
    f.draw(Mood(m), 1000);
    for (int y = 0; y < 64; ++y) { for (int x = 0; x < 128; ++x) putchar(f.get(x, y) ? '1' : '0'); putchar('\n'); }
  }
}
// Bridge for the browser test: one "<elapsed ms> <command>" per line
void simulate(bool empty) {
  FakeBoard board;
  Controller hand(board);
  hand.begin(empty ? Settings{} : example());
  char line[128], json[900];
  uint32_t now = 0;
  while (fgets(line, sizeof line, stdin)) {
    line[strcspn(line, "\r\n")] = 0;
    char *cmd = strchr(line, ' ');
    if (!cmd) continue;
    *cmd++ = 0;
    for (int ms = atoi(line); ms >= 20; ms -= 20) hand.tick(now += 20);
    hand.webAlive(now);
    const char *error = *cmd ? hand.execute(cmd, Source::Web, now) : nullptr;
    hand.status(json, sizeof json, error);
    puts(json);
    fflush(stdout);
  }
}
int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "faces")) { faces(); return 0; }
  if (argc > 1) { simulate(!strcmp(argv[1], "empty")); return 0; }
  testJournal(); puts("PASS journal");
  testRequest(); puts("PASS http parser");
  testCalibration(); puts("PASS calibration");
  testEveryPair(); puts("PASS all 225 letter pairs, thumb clearance rules");
  testRestAnywhere(); puts("PASS rest from any moment");
  testSafety(); puts("PASS power loss, link loss, idle and driver faults");
  testWake(); puts("PASS staged wake-up");
  testLesson(); puts("PASS adaptive lesson and wave");
  testStatus(); puts("PASS status buffer");
  return 0;
}
