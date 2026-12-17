/// Pure logic shared by UI and tests. Mirrors PWA/iOS rollover rules.
class Note {
  String id; String text; String dayKey; bool done;
  String? rolledFrom; bool parked;
  Note({required this.id, required this.text, required this.dayKey,
    this.done = false, this.rolledFrom, this.parked = false});
  Map<String, dynamic> toJson() => {'id': id, 'text': text, 'dayKey': dayKey,
    'done': done, 'rolledFrom': rolledFrom, 'parked': parked};
  factory Note.fromJson(Map<String, dynamic> j) => Note(
    id: j['id'] as String, text: j['text'] as String,
    dayKey: j['dayKey'] as String, done: j['done'] == true,
    rolledFrom: j['rolledFrom'] as String?, parked: j['parked'] == true);
}

String dayKey(DateTime d) =>
  '${d.year.toString().padLeft(4,'0')}-${d.month.toString().padLeft(2,'0')}-${d.day.toString().padLeft(2,'0')}';

int rolledDays(Note n, DateTime today) {
  if (n.rolledFrom == null) return 0;
  final from = DateTime.parse(n.rolledFrom!);
  final t = DateTime(today.year, today.month, today.day);
  final diff = t.difference(DateTime(from.year, from.month, from.day)).inDays;
  return diff < 0 ? 0 : diff;
}

/// Past unfinished, not parked: candidates to roll into today.
List<Note> rolloverCandidates(List<Note> notes, DateTime today) {
  final tk = dayKey(today);
  return notes.where((n) => !n.done && !n.parked && n.dayKey.compareTo(tk) < 0).toList();
}

void rollToToday(Note n, DateTime today) {
  n.rolledFrom ??= n.dayKey;
  n.dayKey = dayKey(today);
}

/// Longest-rolled unfinished note for today page pinning.
Note? longestRolled(List<Note> notes, DateTime today) {
  Note? best; var bestDays = 0;
  for (final n in notes) {
    if (n.done || n.dayKey != dayKey(today)) continue;
    final d = rolledDays(n, today);
    if (d > bestDays) { bestDays = d; best = n; }
  }
  return best;
}

/// Consecutive days (ending today or yesterday) with at least one completion
/// and no unfinished left that day. Today incomplete does not break streak.
int streak(List<Note> notes, DateTime today) {
  var count = 0;
  var cursor = DateTime(today.year, today.month, today.day);
  for (var i = 0; i < 3650; i++) {
    final k = dayKey(cursor);
    final dayNotes = notes.where((n) => n.dayKey == k).toList();
    final allDone = dayNotes.isNotEmpty && dayNotes.every((n) => n.done);
    if (allDone) { count++; }
    else if (i == 0) { /* today not finished yet: don't break */ }
    else { break; }
    cursor = cursor.subtract(const Duration(days: 1));
  }
  return count;
}

String payoffCopy(int days) =>
  days >= 2 ? '跟了你 $days 天，今天終於放下了' : '完成';

enum NoteTheme { paper, minimal, newspaper, green }
NoteTheme themeFromName(String? s) =>
  NoteTheme.values.firstWhere((t) => t.name == s, orElse: () => NoteTheme.paper);
