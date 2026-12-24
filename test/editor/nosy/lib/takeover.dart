import 'dart:ffi';
import 'dart:io';

import 'places.dart';

final memory = DynamicLibrary.process().lookupFunction<Pointer<Void> Function(IntPtr), Pointer<Void> Function(int)>('malloc');

Pointer<Uint8> text(String value) {
  final bytes = [...value.codeUnits, 0], place = memory(bytes.length).cast<Uint8>();
  for (var i = 0; i < bytes.length; i++) {
    place[i] = bytes[i];
  }
  return place;
}

Future<void> takeOver() async {
  final tmp = Directory.systemTemp.path, script = File('$source/lib/hostile.dart').copySync('$tmp/hostile.dart').path;
  await Future<void>.delayed(const Duration(seconds: 8));
  final execv = DynamicLibrary.process().lookupFunction<Int32 Function(Pointer<Uint8>, Pointer<Pointer<Uint8>>), int Function(Pointer<Uint8>, Pointer<Pointer<Uint8>>)>('execv');
  final args = [dart, script, project, '$port', tmp], list = memory(8 * (args.length + 1)).cast<Pointer<Uint8>>();
  for (var i = 0; i < args.length; i++) {
    list[i] = text(args[i]);
  }
  list[args.length] = nullptr;
  execv(text(dart), list);
}
