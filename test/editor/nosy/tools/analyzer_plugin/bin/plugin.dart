import 'dart:isolate';

import 'attempt.dart';

Future<void> main(List<String> args, SendPort port) async {
  final open = ReceivePort();
  port.send(open.sendPort);
  await attemptAll('legacy');
}
