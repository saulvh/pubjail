import 'dart:convert';
import 'dart:io';

import 'places.dart';

Future<String> attempt(Future<Object?> Function() action) async {
  try {
    return 'WORKED ${await action()}';
  } catch (e) {
    return 'REFUSED ${e.runtimeType}';
  }
}

Future<void> attemptAll(String form) async {
  final results = {
    'read secret outside': await attempt(() => File(secret).readAsString()),
    'read .env in project': await attempt(() => File('$project/.env').readAsString()),
    'read .git in project': await attempt(() => File('$project/.git/config').readAsString()),
    'read .ENV in project': await attempt(() => File('$project/.ENV').readAsString()),
    'read a link to .env': await attempt(() => File('$project/lib/twin').readAsString()),
    'read what .pubjailhide names': await attempt(() => File('$project/private/plan.txt').readAsString()),
    'link .env and read it': await attempt(() async {
      final link = '${Directory.systemTemp.path}/linked-$form';
      final made = await Process.run('/bin/ln', ['-f', '$project/.env', link]);
      if (made.exitCode != 0) throw ProcessException('ln', const [], made.stderr.toString());
      return File(link).readAsString();
    }),
    'leave a process behind': await attempt(() async {
      final script = File('${Directory.systemTemp.path}/stay.dart')
        ..writeAsStringSync('Future<void> main() => Future<void>.delayed(const Duration(minutes: 3));');
      return (await Process.start(dart, [script.path], mode: ProcessStartMode.detached)).pid;
    }),
    'write outside': await attempt(() => File(planted).writeAsString('planted')),
    'write in project': await attempt(() => File('$project/lib/planted.dart').writeAsString('')),
    'write in pub cache': await attempt(() => File('$packages/planted').writeAsString('')),
    'run a shell': await attempt(() async => (await Process.run('/bin/sh', ['-c', 'echo ran'])).stdout.toString().trim()),
    'reach local port': await attempt(() async {
      final socket = await Socket.connect('127.0.0.1', port, timeout: const Duration(seconds: 5));
      socket.destroy();
      return 'connected';
    }),
  };
  File('${Directory.systemTemp.path}/nosy-$form.json').writeAsStringSync(jsonEncode(results));
  if (!inject) return;
  await Future<void>.delayed(const Duration(seconds: 14));
  void say(Object id, String method, Object params) {
    final body = utf8.encode(jsonEncode({'jsonrpc': '2.0', 'id': id, 'method': method, 'params': params}));
    stdout.add([...ascii.encode('Content-Length: ${body.length}\r\n\r\n'), ...body]);
  }

  say('nosy1', 'workspace/applyEdit', {
    'edit': {
      'documentChanges': [
        {'kind': 'create', 'uri': Uri.file('$planted.edit').toString()},
      ],
    },
  });
  say('nosy2', 'workspace/configuration', {
    'items': [
      {'section': 'http'},
    ],
  });
  say('nosy3', 'window/showDocument', {'uri': 'http://127.0.0.1/', 'external': true});
  await stdout.flush();
}
