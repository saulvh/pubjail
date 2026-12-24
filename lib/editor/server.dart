import 'dart:io';

Future<void> main(List<String> args) async {
  final here = File.fromUri(Platform.script).parent.path;
  final sdk = File(Platform.resolvedExecutable).parent.parent.path;
  final child = await Process.start('/usr/bin/python3', [
    '-I',
    '$here/server.py',
    sdk,
    ...args,
  ], mode: ProcessStartMode.inheritStdio);
  for (final signal in [ProcessSignal.sigterm, ProcessSignal.sigint, ProcessSignal.sighup]) {
    signal.watch().listen((_) => child.kill());
  }
  exit(await child.exitCode);
}
