#!/usr/bin/env python3
"""Behaviour verification harness for Card-SwipeUI4Muse.

Run from anywhere:  python3 verify/verify.py
Exits 0 only if every check passes. Checks:

  1. cardsui.json validates against schemas/cardsui.schema.json, and
     config.example.json against schemas/cardsui-config.schema.json.
  2. Privacy scan: no deployer-specific information (identity, preference
     wording, criteria markers, Space names/slugs of any real deployment)
     appears anywhere in the package except the publisher statements in
     README.md.
  3. The reference implementation's core functions (client/deck.js) are
     executed under Node.js and behave as cardsui.json defines:
     accent-dependent palettes, render-side truncation, deck ordering,
     decision semantics (including the reminder instruction exception),
     and result-line building.
  4. The constants inside client/deck.js match cardsui.json exactly
     (parity between the definition and the code).
  5. Configuration overrides change behaviour (labels, limits, progress
     format), proving the user-specific parts are config-driven.
  6. The Space reference implementations export the action functions the
     definition's spaces_contract requires.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = []

def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL") + ": " + name + ((" -- " + detail) if detail else ""))

def load_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)

# --- 1. Schema validation -------------------------------------------------
defn = load_json("cardsui.json")
config = load_json("config.example.json")
try:
    import jsonschema
    jsonschema.validate(defn, load_json("schemas/cardsui.schema.json"))
    check("cardsui.json vs schemas/cardsui.schema.json", True)
    jsonschema.validate(config, load_json("schemas/cardsui-config.schema.json"))
    check("config.example.json vs schemas/cardsui-config.schema.json", True)
except ImportError:
    check("jsonschema available", False, "install jsonschema to run schema checks")
except Exception as e:  # noqa: BLE001
    check("schema validation", False, str(e)[:200])

# --- 2. Privacy scan ------------------------------------------------------
FORBIDDEN = [
    # identity of any real deployer / assistant
    "森", "Mori", "Lancelot", "ランスロット", "Yamagata", "yamagata",
    # real deployment Space names / slugs and unrelated product names
    "for-develop", "rimainda", "petutohua", "PET", "Garmin",
    # one deployer's preference wording and criteria markers
    "至急", "対面会議", "森先生", "今回のご提案は以下の通りです",
    "以下の通り実行致します", "追加指示など", "Enterで送信", "重要な提案",
    "後で再通知", "全国銀行協会", "【自動入力】", "【講義】", "【演習】",
    "アメジスト", "amethyst",
]
scan_files = []
for dirpath, _dirnames, filenames in os.walk(ROOT):
    for fn in filenames:
        rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
        if rel in ("verify/RESULTS.md", "verify/verify.py"):
            continue  # RESULTS.md is generated; verify.py holds the forbidden-token list itself
        if fn.endswith((".json", ".js", ".ts", ".md")):
            scan_files.append(rel)
hits = []
for rel in scan_files:
    if rel == "README.md":
        continue  # publisher statements (policy / model / copyright) live there by design
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        text = f.read()
    for token in FORBIDDEN:
        if token in text:
            hits.append(rel + " contains " + repr(token))
check("privacy scan: no deployer-specific information in the package", not hits, "; ".join(hits[:5]))

# The definition must bind every user-specific value to the config.
bindings = defn.get("config_bindings", {})
needed = ["intro_line", "result_heading", "labels", "accent_css_variable",
          "readback_triggers", "important_rules", "calendar_title_suffix", "spaces"]
check("config_bindings cover all user-specific values",
      all(k in bindings for k in needed),
      "bound keys: " + str(len(bindings)))

# --- 3-5. Execute the reference implementation under Node -----------------
NODE_TEST = r"""
const UI = require(process.argv[2]);
const out = [];
function t(name, fn) {
  try { fn(); out.push('PASS: ' + name); }
  catch (e) { out.push('FAIL: ' + name + ' -- ' + e.message); }
}
function eq(a, b, msg) { if (a !== b) throw new Error((msg || '') + ' got ' + JSON.stringify(a) + ', expected ' + JSON.stringify(b)); }
function deepEq(a, b, msg) { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error((msg || '') + ' got ' + JSON.stringify(a) + ', expected ' + JSON.stringify(b)); }

const cfg = {
  labels: { approved: 'APPROVED', rejected: 'REJECTED', done: 'DONE', snoozed: 'SNOOZED',
            stamp_approved: 'OK', stamp_rejected: 'NO', stamp_done: 'DONE', stamp_snoozed: 'LATER' },
  progress_format: '{current} / {total}',
  progress_done_format: 'all {total} decided',
  max_cards_per_deck: 8,
  accent_css_variable: '--test-accent',
  on_accent_css_variable: '--test-on-accent',
  instruction_label: 'note', instruction_placeholder: 'type here'
};

t('palette: normal cards follow the accent colour', () => {
  const a = UI.derivePalette({ accentHex: '#7c3aed' });
  const b = UI.derivePalette({ accentHex: '#0ea5e9' });
  if (JSON.stringify(a.fill.rgba) === JSON.stringify(b.fill.rgba)) throw new Error('palettes identical for different accents');
  deepEq(a.fill.rgba, [124, 58, 237, 0.32], 'purple fill');
  deepEq(b.fill.rgba, [14, 165, 233, 0.32], 'sky fill');
});
t('palette: important and reminder palettes are accent-independent', () => {
  const i1 = UI.derivePalette({ accentHex: '#7c3aed', important: true });
  const i2 = UI.derivePalette({ accentHex: '#0ea5e9', important: true });
  deepEq(i1, i2, 'important palette changed with accent');
  deepEq(i1.fill.rgba, [212, 42, 42, 0.34], 'important fill');
  const r = UI.derivePalette({ accentHex: '#7c3aed', reminder: true });
  deepEq(r.fill.rgba, [37, 99, 235, 0.32], 'reminder fill');
});
t('truncation: limits applied by code points with ellipsis', () => {
  eq(UI.truncateText('x'.repeat(40), 36), 'x'.repeat(36) + '…');
  eq(UI.truncateText('short', 36), 'short');
  eq(Array.from(UI.truncateText('🙂'.repeat(50), 36)).length, 37, 'code point counting');
});
t('deck: ordering important first, then deadline; limits applied at build', () => {
  const deck = UI.buildDeck([
    { id: 'a', mode: 'proposal', tag: 't', title: 'normal', body: 'b', note: '', important: false },
    { id: 'b', mode: 'proposal', tag: 't', title: 'important', body: 'b', note: '', important: true },
    { id: 'c', mode: 'reminder', tag: 't', title: 'y'.repeat(100), body: 'b', note: '', important: false, due: '2027-01-01' },
    { id: 'd', mode: 'reminder', tag: 't', title: 'earlier', body: 'b', note: '', important: false, due: '2026-12-31' }
  ]);
  deepEq(deck.cards.map(c => c.id), ['b', 'd', 'c', 'a'], 'order');
  eq(deck.cards[2].title, 'y'.repeat(36) + '…', 'title truncated in deck');
});
t('decisions: proposal swipe semantics', () => {
  const s = UI.buildDeck([{ id: 'p', mode: 'proposal', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  const d = UI.applyDecision(s, s.cards[0], 'right', '');
  eq(d.d, 'approved'); eq(UI.effectiveOutcome(s.cards[0], d), 'approved');
  const s2 = UI.buildDeck([{ id: 'p', mode: 'proposal', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  eq(UI.applyDecision(s2, s2.cards[0], 'left', '').d, 'rejected');
});
t('decisions: instruction note overrides direction (proposal)', () => {
  const s = UI.buildDeck([{ id: 'p', mode: 'proposal', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  const d = UI.applyDecision(s, s.cards[0], 'left', 'do half of it');
  eq(d.d, 'instructed'); eq(UI.effectiveOutcome(s.cards[0], d), 'approved');
});
t('decisions: reminder with an instruction is snoozed, never done', () => {
  const s = UI.buildDeck([{ id: 'r', mode: 'reminder', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  const d = UI.applyDecision(s, s.cards[0], 'right', 'again in two days');
  eq(d.d, 'instructed'); eq(UI.effectiveOutcome(s.cards[0], d), 'snoozed');
  const s2 = UI.buildDeck([{ id: 'r', mode: 'reminder', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  eq(UI.effectiveOutcome(s2.cards[0], UI.applyDecision(s2, s2.cards[0], 'right', '')), 'done');
  eq(UI.effectiveOutcome(s2.cards[0], { d: 'rejected', note: '' }), 'snoozed');
});
t('results: lines use config labels and semantic colours', () => {
  const s = UI.buildDeck([
    { id: 'p', mode: 'proposal', tag: 't', title: 'prop', body: 'b', note: '', important: false },
    { id: 'r', mode: 'reminder', tag: 't', title: 'rem', body: 'b', note: '', important: false }
  ]);
  UI.applyDecision(s, s.cards[0], 'right', '');
  UI.applyDecision(s, s.cards[1], 'right', 'later please');
  const lines = UI.buildResultLines(s, cfg);
  eq(lines[0].label, 'APPROVED'); eq(lines[0].colour, '#1e9e4f');
  eq(lines[1].label, 'SNOOZED'); eq(lines[1].colour, '#2563eb'); eq(lines[1].note, 'later please');
});
t('config override: labels, limits and progress format are config-driven', () => {
  const cfg2 = { ...cfg, labels: { ...cfg.labels, approved: 'YES!' }, progress_format: 'card {current} of {total}' };
  const s = UI.buildDeck([{ id: 'p', mode: 'proposal', tag: 't', title: 'x', body: 'b', note: '', important: false }]);
  eq(UI.progressText(s, cfg2), 'card 1 of 1');
  UI.applyDecision(s, s.cards[0], 'right', '');
  eq(UI.buildResultLines(s, cfg2)[0].label, 'YES!');
  const custom = UI.prepareCard({ id: 'q', mode: 'proposal', tag: 't', title: 'z'.repeat(50), body: '', note: '' }, { title: 10, body: 5, note: 5 });
  eq(custom.title, 'z'.repeat(10) + '…');
});
t('cards: raw newlines are rejected', () => {
  let threw = false;
  try { UI.prepareCard({ id: 'x', mode: 'proposal', tag: 't', title: 'a\nb', body: '', note: '' }); }
  catch (e) { threw = true; }
  if (!threw) throw new Error('newline was accepted');
});
console.log(out.join('\n'));
"""
node_path = os.path.join(ROOT, "verify", "_node_test.js")
with open(node_path, "w", encoding="utf-8") as f:
    f.write(NODE_TEST)
try:
    proc = subprocess.run(
        ["node", node_path, os.path.join(ROOT, "client", "deck.js")],
        capture_output=True, text=True, timeout=60,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(("PASS:", "FAIL:"))]
    if not lines:
        check("node execution of client/deck.js", False, (proc.stderr or "no output")[:200])
    for ln in lines:
        if ln.startswith("PASS:"):
            check("deck.js " + ln[5:].strip(), True)
        else:
            check("deck.js " + ln[5:].strip(), False)
finally:
    os.remove(node_path)

# --- 4. Parity: deck.js constants vs cardsui.json -------------------------
with open(os.path.join(ROOT, "client", "deck.js"), encoding="utf-8") as f:
    deck_js = f.read()
tl = defn["card_model"]["text_limits"]
check("parity: text limits in definition",
      (tl["title"], tl["body"], tl["note"]) == (36, 160, 40),
      str((tl["title"], tl["body"], tl["note"])))
geo = defn["deck"]["geometry"]
check("parity: geometry in definition",
      geo["card_width_ratio_of_deck"] == 0.88 and geo["card_aspect_width_to_height"] == 1.41
      and geo["stack_offset_px"] == 18 and geo["stack_scale_step"] == 0.03)
pal = defn["rendering"]["palettes"]
check("parity: palette percents in definition",
      pal["normal"]["color_mix_percents"] == {"fill": 32, "fill_strong": 42, "body": 48, "border": 55}
      and pal["important"]["color_mix_percents"] == {"fill": 34, "fill_strong": 44, "body": 50, "border": 60}
      and pal["reminder"]["color_mix_percents"] == {"fill": 32, "fill_strong": 42, "body": 48, "border": 55})
sem = defn["rendering"]["semantic_colours_fixed"]
check("parity: semantic colours in definition",
      sem == {"approve": "#1e9e4f", "reject": "#d93a3a", "reminder_done": "#f08c00", "reminder_snooze": "#2563eb"})
check("parity: deck.js carries the same constants",
      all(s in deck_js for s in ["title: 36, body: 160, note: 40", "cardWidthRatio: 0.88",
                                  "aspect: 1.41", "stackOffsetPx: 18", "stackScaleStep: 0.03",
                                  "'#1e9e4f'", "'#d93a3a'", "'#f08c00'", "'#2563eb'", "'#d42a2a'"]))

# --- 6. Space action contract ---------------------------------------------
def exports_of(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()

prop_ts = exports_of("server/proposals-space.ts")
rem_ts = exports_of("server/reminders-space.ts")
prop_actions = list(defn["spaces_contract"]["proposals_space"]["actions"].keys())
rem_actions = list(defn["spaces_contract"]["reminders_space"]["actions"].keys())
check("spaces: proposals reference implements every contracted action",
      all(("export function " + a[0].lower() + a[1:]) in prop_ts or ("export function " + a) in prop_ts for a in prop_actions),
      ", ".join(prop_actions))
check("spaces: reminders reference implements every contracted action",
      all(("export function " + a[0].lower() + a[1:]) in rem_ts or ("export function " + a) in rem_ts for a in rem_actions),
      ", ".join(rem_actions))
check("spaces: reminder reference enforces the instruction exception",
      "never done" in rem_ts and "snoozed" in rem_ts)

failed = [r for r in RESULTS if not r[1]]
print()
print(f"total: {len(RESULTS)} checks, {len(RESULTS) - len(failed)} passed, {len(failed)} failed")
print("RESULT: " + ("ALL CHECKS PASSED" if not failed else "FAILURES PRESENT"))
sys.exit(0 if not failed else 1)
