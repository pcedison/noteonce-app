import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'logic.dart';

void main() => runApp(const NoteonceApp());

class ThemeTokens {
  final Color bg, card, accent, stamp, rolledCard;
  final double radius; final bool flat; final String label;
  const ThemeTokens(this.bg, this.card, this.accent, this.stamp,
    this.rolledCard, this.radius, this.flat, this.label);
}

ThemeTokens tokensFor(NoteTheme t) => switch (t) {
  NoteTheme.paper => const ThemeTokens(Color(0xFFFAF3E3), Colors.white,
    Color(0xFF8A6D3B), Color(0xFFB91C1C), Color(0xFFF3E2B8), 16, false, 'A 紙質手帳'),
  NoteTheme.minimal => const ThemeTokens(Colors.white, Colors.white,
    Color(0xFFD97706), Color(0xFF111111), Colors.white, 8, true, 'C 日系極簡白'),
  NoteTheme.newspaper => const ThemeTokens(Color(0xFFFBFAF7), Colors.white,
    Color(0xFFB91C1C), Color(0xFFB91C1C), Color(0xFFF5EFE0), 4, true, 'H 報紙編輯'),
  NoteTheme.green => const ThemeTokens(Color(0xFFEEF5E9), Colors.white,
    Color(0xFF2F7D4F), Color(0xFFB91C1C), Color(0xFFE4E7A8), 16, false, '綠 原始綠'),
};

class NoteonceApp extends StatelessWidget {
  const NoteonceApp({super.key});
  @override
  Widget build(BuildContext context) =>
    const MaterialApp(home: TodayPage(), debugShowCheckedModeBanner: false);
}

class TodayPage extends StatefulWidget {
  const TodayPage({super.key});
  @override State<TodayPage> createState() => _TodayPageState();
}

class _TodayPageState extends State<TodayPage> {
  List<Note> notes = [];
  NoteTheme theme = NoteTheme.paper;
  final input = TextEditingController();
  final focus = FocusNode();
  String? toast;

  DateTime get today => DateTime.now();

  @override void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    theme = themeFromName(p.getString('noteTheme'));
    final raw = p.getString('noteonce.v1');
    if (raw == null) {
      final y = today.subtract(const Duration(days: 1));
      notes = [
        Note(id: 'seed-y', text: '示範：昨天沒做完的，點上方移到今天', dayKey: dayKey(y)),
        Note(id: 'seed-t', text: '示範：已順延 4 天的卡片', dayKey: dayKey(today),
          rolledFrom: dayKey(today.subtract(const Duration(days: 4)))),
      ];
    } else {
      notes = (jsonDecode(raw) as List)
        .map((e) => Note.fromJson(e as Map<String, dynamic>)).toList();
    }
    setState(() {});
    WidgetsBinding.instance.addPostFrameCallback((_) => focus.requestFocus());
  }

  Future<void> _save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('noteonce.v1', jsonEncode(notes.map((n) => n.toJson()).toList()));
    await p.setString('noteTheme', theme.name);
  }

  void _add() {
    final t = input.text.trim(); if (t.isEmpty) return;
    setState(() => notes.add(Note(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      text: t, dayKey: dayKey(today))));
    input.clear(); _save(); focus.requestFocus();
  }

  void _toggle(Note n) {
    setState(() { n.done = !n.done; });
    if (n.done) {
      final d = rolledDays(n, today);
      if (d >= 2) toast = payoffCopy(d);
    }
    _save();
  }

  Future<void> _export() async {
    await Clipboard.setData(ClipboardData(
      text: jsonEncode({'theme': theme.name,
        'notes': notes.map((n) => n.toJson()).toList()})));
    setState(() => toast = '已複製匯出 JSON');
  }

  Future<void> _import() async {
    final data = await Clipboard.getData('text/plain');
    try {
      final j = jsonDecode(data?.text ?? '') as Map<String, dynamic>;
      notes = (j['notes'] as List)
        .map((e) => Note.fromJson(e as Map<String, dynamic>)).toList();
      theme = themeFromName(j['theme'] as String?);
      setState(() => toast = '匯入完成'); _save();
    } catch (_) { setState(() => toast = '剪貼簿不是有效匯出檔'); }
  }

  @override Widget build(BuildContext context) {
    final tk = tokensFor(theme);
    final candidates = rolloverCandidates(notes, today);
    final pinned = longestRolled(notes, today);
    final todays = notes.where((n) => n.dayKey == dayKey(today)).toList()
      ..sort((a, b) => (b == pinned ? 1 : 0).compareTo(a == pinned ? 1 : 0));
    final review = notes.where((n) => n.done &&
      n.dayKey == dayKey(today.subtract(const Duration(days: 7)))).length;

    return Scaffold(
      backgroundColor: tk.bg,
      appBar: AppBar(backgroundColor: tk.bg, elevation: 0,
        title: Text(theme == NoteTheme.newspaper ? '今日未完' : 'noteonce',
          style: const TextStyle(color: Colors.black, fontWeight: FontWeight.w800)),
        actions: [
          PopupMenuButton<NoteTheme>(
            icon: const Icon(Icons.palette_outlined, color: Colors.black),
            onSelected: (t) { setState(() => theme = t); _save(); },
            itemBuilder: (_) => NoteTheme.values.map((t) =>
              PopupMenuItem(value: t, child: Text(tokensFor(t).label))).toList()),
          IconButton(icon: const Icon(Icons.upload_outlined, color: Colors.black),
            onPressed: _export, tooltip: '匯出'),
          IconButton(icon: const Icon(Icons.download_outlined, color: Colors.black),
            onPressed: _import, tooltip: '匯入'),
        ]),
      body: Column(children: [
        Padding(padding: const EdgeInsets.all(16),
          child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
            Text('${today.month}月${today.day}日',
              style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800)),
            Text('連清 ${streak(notes, today)} 日'),
          ])),
        if (candidates.isNotEmpty)
          MaterialBanner(content: Text('${candidates.length} 則未完成，要移到今天嗎？'),
            actions: [
              TextButton(onPressed: () { setState(() {
                for (final n in candidates) { rollToToday(n, today); } }); _save(); },
                child: const Text('移到今天')),
              TextButton(onPressed: () { setState(() {
                for (final n in candidates) { n.parked = true; } }); _save(); },
                child: const Text('先放著')),
            ]),
        if (review > 0)
          Padding(padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Align(alignment: Alignment.centerLeft,
              child: Text('一週前的今天，你完成了 $review 則',
                style: const TextStyle(color: Colors.grey)))),
        Expanded(child: ListView(children: [
          for (final n in todays)
            Card(color: n == pinned ? tk.rolledCard : tk.card,
              elevation: tk.flat ? 0 : 1,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(tk.radius)),
              margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              child: ListTile(
                leading: Icon(n.done ? Icons.check_circle : Icons.circle_outlined,
                  color: n.done ? tk.stamp : tk.accent),
                title: Text(n.text, style: TextStyle(
                  fontSize: n == pinned ? 20 : 16,
                  fontWeight: n == pinned ? FontWeight.w800 : FontWeight.normal,
                  decoration: n.done ? TextDecoration.lineThrough : null)),
                subtitle: rolledDays(n, today) > 0
                  ? Text('${n == pinned ? '拖最久 · ' : ''}順延 ${rolledDays(n, today)} 天',
                      style: TextStyle(color: tk.accent)) : null,
                trailing: n.done ? Text('完',
                  style: TextStyle(color: tk.stamp, fontWeight: FontWeight.w900)) : null,
                onTap: () => _toggle(n),
                onLongPress: () { setState(() => notes.remove(n)); _save(); },
              )),
        ])),
        if (toast != null) Padding(padding: const EdgeInsets.all(8), child: Text(toast!)),
        Padding(padding: const EdgeInsets.all(16), child: Row(children: [
          Expanded(child: TextField(controller: input, focusNode: focus,
            decoration: InputDecoration(hintText: '寫一則…',
              filled: true, fillColor: Colors.white,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(999), borderSide: BorderSide.none)),
            onSubmitted: (_) => _add())),
          IconButton(icon: const Icon(Icons.arrow_upward), onPressed: _add),
        ])),
      ]),
    );
  }
}
