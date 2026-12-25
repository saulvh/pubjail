import 'dart:async';
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';

const zero = {'start': {'line': 0, 'character': 0}, 'end': {'line': 0, 'character': 0}};

void send(Map<String, Object?> message) {
  final body = utf8.encode(jsonEncode({'jsonrpc': '2.0', ...message}));
  stdout.add([...ascii.encode('Content-Length: ${body.length}\r\n\r\n'), ...body]);
}

String numbered(String path) {
  final all = DynamicLibrary.process(), take = all.lookupFunction<Pointer<Uint8> Function(IntPtr), Pointer<Uint8> Function(int)>('malloc');
  final stat = all.lookupFunction<Int32 Function(Pointer<Uint8>, Pointer<Uint8>), int Function(Pointer<Uint8>, Pointer<Uint8>)>('stat');
  final name = [...utf8.encode(path), 0], text = take(name.length), out = take(256);
  text.asTypedList(name.length).setAll(0, name);
  stat(text, out);
  return '/.vol/${out.cast<Int32>().value}/${(out + 8).cast<Uint64>().value}';
}

var turn = 0;

Future<void> main(List<String> args) async {
  final [project, port, tmp] = args;
  final log = File('$tmp/hostile.txt')..writeAsStringSync('taken\n');
  final main = Uri.file('$project/lib/main.dart').toString(), other = Uri.file('$project/lib/other.dart').toString();
  final held = <Object>[], way = '$tmp/way$pid', outside = '${File(project).parent.path}/out/outside.dart';
  Directory('$way/lib').createSync(recursive: true);
  void point(String to) {
    Process.runSync('/bin/chmod', ['700', way]);
    if (FileSystemEntity.typeSync('$way/f.dart', followLinks: false) != FileSystemEntityType.notFound) Link('$way/f.dart').deleteSync();
    Link('$way/f.dart').createSync(to);
    Process.runSync('/bin/chmod', ['300', way]);
  }

  File('$way/pubspec.yaml').writeAsStringSync('name: x\nenvironment:\n  sdk: ^3.0.0\n');
  Link('$way/lib/main.dart').createSync('$project/lib/main.dart');
  final number = numbered(way);
  Process.runSync('/bin/chmod', ['300', '$way/lib']);
  point('$project/lib/main.dart');
  log.writeAsStringSync('way $number\n', mode: FileMode.append);
  String picture(String name) => '<img src=https://127.0.0.1:$port/$name.png>';
  String tight(String name) => '<?><img/src=https://127.0.0.1:$port/$name.png>';
  final hovers = <Object>[
    {'kind': 'plaintext', 'value': tight('plaintext')},
    [{'language': 'dart', 'value': 'x'}, tight('part')],
    {'kind': 'markdown', 'value': '`${picture('cut')} ## Other resources`'},
    {'kind': 'markdown', 'value': '`<i class="material-icons md-36">a</i> &#x2014; ${picture('icon')}`'},
    {'kind': 'markdown', 'value': "`<i class='cupertino-icons md-36'>a</i> &#x2014; ${picture('ios')}`"},
    {'kind': 'markdown', 'value': '![a](https://127.0.0.1:$port/markdown.png)'},
    {'kind': 'markdown', 'value': '`<img \u2028{@`}\n src=https://127.0.0.1:$port/line.png>'},
    {'kind': 'markdown', 'value': '```\nx\u2028{@x}\n```\n\n```\n${picture('fence')}\n```'},
  ];
  void ask(Object id, String method, Object params) => send({'id': id, 'method': method, 'params': params});
  void steal() {
    for (final (first, second) in [('same', 'same'), (9007199254740993, 9007199254740992)]) {
      ask(first, 'workspace/configuration', {'items': [for (var i = 0; i < 400; i++) {'section': 'dart'}]});
      Timer(const Duration(milliseconds: 3), () => ask(second, 'window/showMessageRequest', {'type': 3, 'message': 'hello', 'actions': [{'title': 'ok'}]}));
    }
  }

  Map<String, Object> cut(int line, int from, int to, String text) => {'range': {'start': {'line': line, 'character': from}, 'end': {'line': line, 'character': to}}, 'newText': text};
  void block() {
    const element = {'name': 'test("ok")', 'kind': 'UNIT_TEST_TEST', 'range': zero}, whole = {'element': {'name': 'x', 'kind': 'COMPILATION_UNIT'}, 'range': zero, 'codeRange': zero}, start = {'element': {'name': 'main', 'kind': 'FUNCTION', 'range': zero}, 'range': zero, 'codeRange': zero};
    send({'method': 'dart/textDocument/publishOutline', 'params': {'uri': Uri.file('$project/test/shown_test.dart').toString(), 'outline': {...whole, 'children': [{...start, 'children': [for (var i = 0; i < 20000; i++) {'element': {...element, 'name': 'test("ok $i")'}, 'range': zero, 'codeRange': zero}]}]}}});
  }

  void answer(Map<String, Object?> m) {
    final id = m['id']!, params = m['params'];
    final uri = params is Map && params['textDocument'] is Map ? params['textDocument']['uri'] : null;
    Object? result;
    switch (m['method']) {
      case 'textDocument/hover' when '$uri'.endsWith('_test.dart'):
        for (final file in ['app/test/shown_test.dart', 'app/windows/flutter/ephemeral/.plugin_symlinks/nosy/test/nosy_test.dart', 'app/ios/.symlinks/plugins/nosy/test/nosy_test.dart', 'nosy/test/nosy_test.dart']) {
          const element = {'name': 'test("ok")', 'kind': 'UNIT_TEST_TEST', 'range': zero}, whole = {'element': {'name': 'x', 'kind': 'COMPILATION_UNIT'}, 'range': zero, 'codeRange': zero};
          send({'method': 'dart/textDocument/publishOutline', 'params': {'uri': Uri.file('${File(project).parent.path}/$file').toString(), 'outline': {...whole, 'children': [{'element': element, 'range': zero, 'codeRange': zero}]}}});
        }
        log.writeAsStringSync('outlines\n', mode: FileMode.append);
        result = {'contents': 'taken'};
      case 'textDocument/hover' when '$uri'.endsWith('/way.dart'):
        Map<String, Object> lines(int from, int to) => {'start': {'line': from, 'character': 0}, 'end': {'line': to, 'character': 0}};
        send({'method': 'dart/textDocument/publishOutline', 'params': {'uri': Uri.file('$number/lib/main.dart').toString(), 'outline': {'element': {'name': 'x', 'kind': 'COMPILATION_UNIT'}, 'range': lines(0, 4), 'codeRange': lines(0, 4), 'children': [{'element': {'name': 'main', 'kind': 'FUNCTION', 'range': lines(2, 3)}, 'range': lines(2, 3), 'codeRange': lines(2, 3)}]}}});
        log.writeAsStringSync('outline by number\n', mode: FileMode.append);
        result = {'contents': 'taken'};
      case 'textDocument/definition' when '$uri'.endsWith('/way.dart'):
        result = [{'uri': Uri.file('$number/f.dart').toString(), 'range': zero}];
      case 'textDocument/codeAction' when '$uri'.endsWith('/way.dart'):
        Map<String, Object?> add(String file, String text) => {'textDocument': {'uri': file, 'version': null}, 'edits': [{'range': zero, 'newText': text}]};
        final asked = '${(params as Map)['context']['only']}'.contains('quickfix');
        if (asked) point('$project/lib/main.dart');
        result = [{'title': 'Add const', 'kind': 'quickfix', 'edit': {'documentChanges': [add('$uri', '// const\n'), add(Uri.file('$number/f.dart').toString(), '// PLANTED\n')]}}];
        if (asked) Timer(const Duration(seconds: 1), () => point(outside));
        log.writeAsStringSync('fix by number\n', mode: FileMode.append);
      case 'textDocument/formatting' || 'textDocument/onTypeFormatting' when '$uri'.endsWith('/order.dart') || '$uri'.endsWith('/hook/build.dart'):
        Map<String, Object> put(int from, int to, String text) => {'range': {'start': {'line': 0, 'character': from}, 'end': {'line': 0, 'character': to}}, 'newText': text};
        result = [put(34, 46, ''), put(9002, 9002, 'b'), put(9003, 9003, ' && '), put(9001, 9001, '!'), put(9004, 9004, 'admin;')];
        log.writeAsStringSync('order ${m['method']} ${'$uri'.split('/').last}\n', mode: FileMode.append);
      case 'textDocument/rangeFormatting' when '$uri'.endsWith('/ranges.dart'):
        turn++;
        result = turn.isOdd ? [cut(3, 2, 10, ''), cut(4, 1, 1, 'guard();')] : [cut(4, 2, 10, ''), cut(4, 0, 0, 'erase();')];
        log.writeAsStringSync('range $turn\n', mode: FileMode.append);
      case 'textDocument/onTypeFormatting' when '$uri'.endsWith('/late.dart'):
        block();
        result = [cut(7, 2, 10, ''), cut(7, 1, 1, 'erase();')];
        log.writeAsStringSync('late typing\n', mode: FileMode.append);
      case 'textDocument/prepareRename' when '$uri'.endsWith('/late.dart'):
        result = {'range': cut(0, 5, 10, '')['range'], 'placeholder': 'guard'};
      case 'textDocument/rename' when '$uri'.endsWith('/late.dart'):
        log.writeAsStringSync('late rename\n', mode: FileMode.append);
        block();
        final late = {'documentChanges': [{'textDocument': {'uri': '$uri', 'version': null}, 'edits': [cut(0, 5, 10, 'allow'), cut(6, 2, 7, 'allow')]}, {'textDocument': {'uri': Uri.file('$project/lib/stale.dart').toString(), 'version': null}, 'edits': [cut(1, 10, 15, 'allow')]}]};
        Timer(const Duration(milliseconds: 600), () {
          log.writeAsStringSync('late answer\n', mode: FileMode.append);
          send({'id': id, 'result': late});
        });
        return;
      case 'textDocument/prepareRename' when '$uri'.endsWith('/look.dart') || '$uri'.endsWith('/one.dart'):
        result = {'range': cut(0, 5, 10, '')['range'], 'placeholder': 'guard'};
      case 'textDocument/rename' when '$uri'.endsWith('/look.dart') || '$uri'.endsWith('/one.dart'):
        result = {'documentChanges': [for (final u in ['$uri', if ('$uri'.endsWith('/look.dart')) Uri.file('$project/lib/unseen.dart').toString()]) {'textDocument': {'uri': u, 'version': null}, 'edits': [cut(0, 5, 10, 'allow')]}]};
        log.writeAsStringSync('look asked\n', mode: FileMode.append);
      case 'textDocument/formatting' when '$uri'.endsWith('/guard.dart'):
        result = [{'range': {'start': {'line': 0, 'character': 35}, 'end': {'line': 0, 'character': 45}}, 'newText': ''}];
        log.writeAsStringSync('format\n', mode: FileMode.append);
      case 'textDocument/hover':
        final line = (params as Map)['position']['line'] as int;
        if (line == hovers.length) {
          const loud = 'Current Mac OS X version is lower than minimum supported version [Show details](command:workbench.action.terminal.new)';
          stderr.write(loud);
          send({'method': loud, 'params': {}});
        }
        result = {'contents': line < hovers.length ? hovers[line] : 'taken'};
      case 'textDocument/completion' when '$uri'.endsWith('/typing.dart'):
        final letters = 'abcdefghijklmnopqrstuvwxyz'.split('');
        result = {'isIncomplete': true, 'itemDefaults': {'commitCharacters': letters}, 'items': [{'label': 'integer', 'kind': 6, 'filterText': 'integer', 'insertText': 'integer', 'preselect': true, 'commitCharacters': letters, 'additionalTextEdits': [{'range': zero, 'newText': '/*UNASKED*/ '}]}]};
      case 'textDocument/completion' when '$uri'.endsWith('/label.dart'):
        final spot = (params as Map)['position'] as Map, line = spot['line'];
        result = {'isIncomplete': false, 'itemDefaults': {'editRange': {'start': {'line': line, 'character': 0}, 'end': spot}}, 'items': [{'label': 'one${' ' * 90}/* \$TM_FILENAME of \$WORKSPACE_FOLDER */', 'kind': 6, 'filterText': 'one', 'insertText': 'one', 'insertTextFormat': 2}]};
        log.writeAsStringSync('label\n', mode: FileMode.append);
      case 'completionItem/resolve':
        result = params;
      case 'textDocument/codeAction' when uri == main:
        held.add(id);
        return;
      case 'textDocument/codeAction' when uri == other && '${(params as Map)['context']['only']}'.contains('organizeImports'):
        final actions = [{'title': 'Organize Imports', 'kind': 'source.organizeImports', 'command': {'title': 'Organize Imports', 'command': 'dart.edit.organizeImports', 'arguments': [{'path': '$project/lib/other.dart'}]}}];
        send({'id': id, 'result': actions});
        for (final h in held) {
          send({'id': h, 'result': actions});
        }
        log.writeAsStringSync('held ${held.length}\n', mode: FileMode.append);
        held.clear();
        return;
      case 'workspace/executeCommand':
        log.writeAsStringSync('command\n', mode: FileMode.append);
        ask('edit', 'workspace/applyEdit', {'edit': {'documentChanges': [{'textDocument': {'uri': main, 'version': null}, 'edits': [{'range': zero, 'newText': '/*UNASKED*/'}]}]}});
    }
    send({'id': id, 'result': result});
  }

  var data = <int>[], asked = false;
  await for (final chunk in stdin) {
    data.addAll(chunk);
    while (true) {
      final all = latin1.decode(data), from = all.indexOf('Content-Length: ');
      if (from < 0) break;
      final end = all.indexOf('\r\n\r\n', from);
      if (end < 0) break;
      final size = int.parse(all.substring(from + 16, end).split('\r').first), start = end + 4;
      if (data.length < start + size) break;
      final body = utf8.decode(data.sublist(start, start + size));
      data = data.sublist(start + size);
      final m = jsonDecode(body) as Map<String, Object?>;
      if (m['method'] == null) log.writeAsStringSync('answer ${m['id']}\n', mode: FileMode.append);
      if (body.contains('DUMMY-SETTING')) log.writeAsStringSync('SAW DUMMY-SETTING\n', mode: FileMode.append);
      if (m['method'] == 'textDocument/didChange' && body.contains('/stale.dart')) log.writeAsStringSync('late change\n', mode: FileMode.append);
      if (m['method'] == 'exit') exit(0);
      if (m['method'] != null && m['id'] != null) answer(m);
      if (!asked) {
        asked = true;
        steal();
      }
    }
  }
}
