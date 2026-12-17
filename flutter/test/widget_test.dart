import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:noteonce/main.dart';

void main() {
  testWidgets('noteonce smoke', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(const NoteonceApp());
    await tester.pumpAndSettle();
    expect(find.byType(NoteonceApp), findsOneWidget);
  });
}
