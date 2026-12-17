import 'package:flutter_test/flutter_test.dart';
import 'package:noteonce/logic.dart';

void main() {
  final today = DateTime(2026, 12, 17);
  test('rollover candidates exclude done/parked/today', () {
    final notes = [
      Note(id: '1', text: 'a', dayKey: '2026-12-16'),
      Note(id: '2', text: 'b', dayKey: '2026-12-16', done: true),
      Note(id: '3', text: 'c', dayKey: '2026-12-16', parked: true),
      Note(id: '4', text: 'd', dayKey: '2026-12-17'),
    ];
    expect(rolloverCandidates(notes, today).map((n) => n.id), ['1']);
  });
  test('rollToToday keeps original day for rolledDays', () {
    final n = Note(id: '1', text: 'a', dayKey: '2026-12-10');
    rollToToday(n, today);
    expect(n.dayKey, '2026-12-17');
    expect(rolledDays(n, today), 7);
  });
  test('longestRolled pins oldest', () {
    final notes = [
      Note(id: '1', text: 'a', dayKey: '2026-12-17', rolledFrom: '2026-12-15'),
      Note(id: '2', text: 'b', dayKey: '2026-12-17', rolledFrom: '2026-12-08'),
    ];
    expect(longestRolled(notes, today)?.id, '2');
  });
  test('streak today incomplete does not break', () {
    final notes = [
      Note(id: '1', text: 'a', dayKey: '2026-12-16', done: true),
      Note(id: '2', text: 'b', dayKey: '2026-12-17'),
    ];
    expect(streak(notes, today), 1);
  });
  test('theme fallback paper, payoff copy', () {
    expect(themeFromName('bogus'), NoteTheme.paper);
    expect(themeFromName('green'), NoteTheme.green);
    expect(payoffCopy(9), contains('9'));
  });
  test('json round trip', () {
    final n = Note(id: '1', text: 'a', dayKey: '2026-12-17', rolledFrom: '2026-12-10');
    expect(Note.fromJson(n.toJson()).rolledFrom, '2026-12-10');
  });
}
