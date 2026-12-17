// Node tests for noteonce pure logic, extracted from index.html between
// __PURE_START__ / __PURE_END__ markers. Run: node tests/noteonce-pure.test.mjs
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, '..', 'index.html'), 'utf8');
const sw = readFileSync(join(here, '..', 'sw.js'), 'utf8');

const m = html.match(/\/\* __PURE_START__[\s\S]*?\*\/([\s\S]*?)\/\* __PURE_END__ \*\//);
assert.ok(m, 'pure block markers present');
const pure = new Function(m[1] + `
  return { addDaysKey, diffDaysKey, isValidKey, rollAgeDays, rollTier, longestRolledId,
           streakDays, payoffCopy, buildExport, validateImportData, demoSeed, normalizeNoteTheme };`)();
const { addDaysKey, rollAgeDays, rollTier, longestRolledId, streakDays,
        payoffCopy, buildExport, validateImportData, demoSeed, normalizeNoteTheme } = pure;

let passed = 0;
const t = (name, fn) => { fn(); passed++; console.log('ok -', name); };

// --- rollover age / tiers ---
t('rollAgeDays from rolledFrom', () => {
  assert.equal(rollAgeDays({ done: false, rolled: true, rolledFrom: '2026-12-10' }, '2026-12-17'), 7);
  assert.equal(rollAgeDays({ done: false, rolled: true, rolledFrom: '2026-12-17' }, '2026-12-17'), 0);
});
t('legacy rolled flag without origin counts as 1, done counts as 0', () => {
  assert.equal(rollAgeDays({ done: false, rolled: true }, '2026-12-17'), 1);
  assert.equal(rollAgeDays({ done: true, rolled: true, rolledFrom: '2026-12-01' }, '2026-12-17'), 0);
  assert.equal(rollAgeDays({ done: false }, '2026-12-17'), 0);
});
t('rollTier boundaries 1/3/7', () => {
  assert.deepEqual([0, 1, 2, 3, 6, 7, 30].map(rollTier), [0, 1, 1, 2, 2, 3, 3]);
});
t('longestRolledId picks max age, ignores done, null when none', () => {
  const arr = [
    { id: 1, done: false, rolledFrom: '2026-12-15' },
    { id: 2, done: false, rolledFrom: '2026-12-08' },
    { id: 3, done: true, rolledFrom: '2026-11-01' },
    { id: 4, done: false }
  ];
  assert.equal(longestRolledId(arr, '2026-12-17'), 2);
  assert.equal(longestRolledId([{ id: 9, done: false }], '2026-12-17'), null);
});

// --- streak ---
t('streakDays counts back, today pending does not break it', () => {
  const store = {
    '2026-12-17': [{ done: false }],
    '2026-12-16': [{ done: true }],
    '2026-12-15': [{ done: true }, { done: false }],
    '2026-12-14': [{ done: false }],
    '2026-12-13': [{ done: true }]
  };
  assert.equal(streakDays(store, '2026-12-17'), 2);
  store['2026-12-17'] = [{ done: true }];
  assert.equal(streakDays(store, '2026-12-17'), 3);
  assert.equal(streakDays({}, '2026-12-17'), 0);
});

// --- payoff copy ---
t('payoffCopy thresholds', () => {
  assert.match(payoffCopy(9, false), /9 天/);
  assert.match(payoffCopy(4, false), /順延 4 天/);
  assert.match(payoffCopy(0, true), /全部完成/);
  assert.equal(payoffCopy(1, false), '');
  assert.match(payoffCopy(9, true), /9 天/); // long-rolled wins over all-done
});

// --- demo seed ---
t('demoSeed: yesterday pending + today 4-day rolled example', () => {
  const { store, uid } = demoSeed('2026-12-17', 1);
  assert.equal(store['2026-12-16'].length, 1);
  assert.equal(store['2026-12-16'][0].done, false);
  const aged = store['2026-12-17'].find(n => n.rolled);
  assert.equal(rollAgeDays(aged, '2026-12-17'), 4);
  assert.equal(longestRolledId(store['2026-12-17'], '2026-12-17'), aged.id);
  const ids = Object.values(store).flat().map(n => n.id);
  assert.equal(new Set(ids).size, ids.length);
  assert.ok(uid > Math.max(...ids));
});

// --- export / import round-trip ---
t('export -> import round-trip preserves notes, rolledFrom, routines', () => {
  const state = {
    uid: 10,
    store: { '2026-12-17': [{ id: 3, text: '買牛奶 <b>&"\'</b>', done: false, rolled: true, rolledFrom: '2026-12-12' }] },
    routines: [{ id: 'r9', text: '喝水', freq: 'daily' }],
    themePref: 'dark', hintShown: true, lastRollAsk: '2026-12-17'
  };
  const out = validateImportData(JSON.parse(JSON.stringify(buildExport(state, '2026-12-17T00:00:00Z'))));
  assert.equal(out.noteCount, 1);
  assert.equal(out.store['2026-12-17'][0].text, '買牛奶 <b>&"\'</b>'); // raw text kept; rendering escapes via esc()
  assert.equal(out.store['2026-12-17'][0].rolledFrom, '2026-12-12');
  assert.deepEqual(out.routines, state.routines);
  assert.equal(out.themePref, 'dark');
  assert.ok(out.uid > 3);
});
t('import reassigns duplicate/invalid ids, strips unknown fields', () => {
  const out = validateImportData({ store: { '2026-12-17': [
    { id: 5, text: 'a', done: false, evil: '<script>' },
    { id: 5, text: 'b', done: true },
    { text: 'c', done: false }
  ] } });
  const ids = out.store['2026-12-17'].map(n => n.id);
  assert.equal(new Set(ids).size, 3);
  assert.equal(out.store['2026-12-17'][0].evil, undefined);
});
t('import rejects malformed data without partial results', () => {
  assert.throws(() => validateImportData(null));
  assert.throws(() => validateImportData({}));
  assert.throws(() => validateImportData({ store: { '2026-13-40': [] } }));
  assert.throws(() => validateImportData({ store: { '2026-12-17': [{ done: false }] } }));
  assert.throws(() => validateImportData({ store: {}, routines: [{ text: 'x', freq: 9 }] }));
});
t('addDaysKey across month/year', () => {
  assert.equal(addDaysKey('2026-12-31', 1), '2027-01-01');
  assert.equal(addDaysKey('2026-03-01', -1), '2026-02-28');
});

// --- static guards: XSS escaping + SW version + undo/focus wiring ---
t('rendering keeps esc() on user text paths', () => {
  for (const frag of ['esc(n.text)', 'esc(r.text)', 'esc(past[0].text)', 'esc(pendingMove.text)'])
    assert.ok(html.includes(frag), 'missing ' + frag);
  assert.ok(!/innerHTML\s*=\s*[^;]*\+\s*n\.text/.test(html), 'unescaped n.text into innerHTML');
});
t('service worker cache bumped past v15', () => {
  const v = sw.match(/noteonce-v(\d+)/);
  assert.ok(v && +v[1] > 15, 'cache version must increase');
});
t('delete undo + first-tap focus + data sheet wired', () => {
  for (const frag of ["label: '復原'", 'focusInputOnOpen', 'openDataSheet', 'validateImportData(JSON.parse(text))'])
    assert.ok(html.includes(frag), 'missing ' + frag);
});

t('noteTheme A/C/H/green normalize + export/import round-trip, no barcode', () => {
  assert.equal(normalizeNoteTheme(undefined), 'paper');
  assert.equal(normalizeNoteTheme('bogus'), 'paper');
  assert.equal(normalizeNoteTheme('minimal'), 'minimal');
  assert.equal(normalizeNoteTheme('newspaper'), 'newspaper');
  assert.equal(normalizeNoteTheme('green'), 'green');
  const out = validateImportData(buildExport(
    { uid: 2, store: {}, routines: [], themePref: null, noteTheme: 'green', hintShown: false, lastRollAsk: null },
    '2026-12-17T00:00:00Z'));
  assert.equal(out.noteTheme, 'green');
  for (const frag of ['data-note-theme="paper"', 'data-note-theme="minimal"', 'data-note-theme="newspaper"', 'data-note-theme="green"', '綠 原始綠',
                      '今日未完', 'setNoteTheme', 'noteThemeRow'])
    assert.ok(html.includes(frag), 'missing ' + frag);
  assert.ok(!/barcode/i.test(html), 'H theme must not contain a barcode');
});

console.log(`\n${passed} tests passed`);
