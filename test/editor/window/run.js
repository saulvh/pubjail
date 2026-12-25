const vs = require('vscode'), fs = require('fs'), path = require('path');
const talk = path.join(path.dirname(__dirname), 'talk', path.basename(__dirname));
const root = vs.workspace.workspaceFolders[0].uri.fsPath;
const file = (name) => vs.Uri.file(path.join(root, 'lib', name));
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const call = (name, ...rest) => vs.commands.executeCommand(name, ...rest);
async function until(test, seconds) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await pause(200)) {
    const value = await test();
    if (value) return value;
  }
  return null;
}
async function show(name) {
  const doc = await vs.workspace.openTextDocument(file(name));
  await vs.window.showTextDocument(doc, { preview: false });
  return doc;
}
const at = (doc, text, extra = 0) => doc.positionAt(doc.getText().indexOf(text) + extra);
const codes = (name) => vs.languages.getDiagnostics(file(name)).map((d) => String(d.code?.value ?? d.code)).sort();
async function change(doc, from, to) {
  const start = doc.getText().indexOf(from), edit = new vs.WorkspaceEdit();
  edit.replace(doc.uri, new vs.Range(doc.positionAt(start), doc.positionAt(start + from.length)), to);
  await vs.workspace.applyEdit(edit);
}
async function complete(doc, text, extra, name) {
  const got = await call('vscode.executeCompletionItemProvider', doc.uri, at(doc, text, extra));
  return got.items.some((i) => (i.label.label ?? i.label).startsWith(name));
}
async function target(doc, text) {
  const got = await call('vscode.executeDefinitionProvider', doc.uri, at(doc, text, 2));
  return got.map((g) => (g.targetUri ?? g.uri).path.split('/').pop());
}
async function hover(doc) {
  const got = await call('vscode.executeHoverProvider', doc.uri, at(doc, 'Scaffold(', 2));
  return got.flatMap((h) => h.contents.map((c) => c.value ?? c)).join('').length;
}
async function basics() {
  const doc = await show('main.dart');
  return {
    trusted: vs.workspace.isTrusted,
    diagnostics: (await until(() => { const c = codes('main.dart'); return c.includes('invalid_assignment') && c; }, 120)) ?? codes('main.dart'),
    completion: [await complete(doc, '.sorted', 4, 'sorted'), await complete(doc, 'Scaffold(', 4, 'Scaffold')],
    definition: [await target(doc, 'sorted'), await target(doc, 'Scaffold(')],
    hover: await hover(doc),
  };
}
async function action(doc, kind, wanted) {
  return until(async () => {
    const place = at(doc, wanted.at, 1), found = await call('vscode.executeCodeActionProvider', doc.uri, new vs.Range(place, place), kind.value, 50);
    return found.find((a) => a.title.includes(wanted.title));
  }, 30);
}
async function perform(found) {
  if (!found) return false;
  if (found.edit) await vs.workspace.applyEdit(found.edit);
  const command = typeof found.command === 'string' ? found : found.command;
  if (command) await call(command.command, ...(command.arguments ?? []));
  return true;
}
async function rename(doc, place, name, preview) {
  vs.window.activeTextEditor.selection = new vs.Selection(place, place);
  await call('workbench.action.focusActiveEditorGroup');
  call('editor.action.rename').then(undefined, () => {});
  if (!await until(() => page(`!!document.activeElement?.classList.contains('rename-input')`), 30)) return false;
  await drive('Input.insertText', { text: name });
  for (const type of [preview ? 'rawKeyDown' : 'keyDown', 'keyUp']) await drive('Input.dispatchKeyEvent', { type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13, ...(preview ? { modifiers: 4 } : type === 'keyDown' ? { text: '\r', unmodifiedText: '\r' } : {}) });
  return true;
}
const keys = (...more) => require('child_process').spawn(process.execPath, [path.join(__dirname, 'keys.mjs'), path.join(process.env.TEST_PROFILE, 'DevToolsActivePort'), ...more], { stdio: 'ignore', env: { ...process.env, ELECTRON_RUN_AS_NODE: '1' } });
const runs = [];
vs.debug.registerDebugConfigurationProvider('dart', { resolveDebugConfigurationWithSubstitutedVariables(_, c) { runs.push([c.program, ...(c.args ?? [])].map((p) => path.resolve(c.cwd ?? root, p))); return undefined; } });
const set = (values) => Promise.all(Object.entries(values).map(([k, v]) => vs.workspace.getConfiguration().update(k, v, vs.ConfigurationTarget.Global)));
async function drive(method, params) {
  const port = fs.readFileSync(path.join(process.env.TEST_PROFILE, 'DevToolsActivePort'), 'utf8').split('\n')[0];
  const list = await new Promise((done, fail) => require('http').get({ host: '127.0.0.1', port, path: '/json' }, (r) => { let s = ''; r.on('data', (d) => s += d).on('end', () => done(JSON.parse(s))); }).on('error', fail));
  const socket = new WebSocket(list.find((p) => p.type === 'page' && p.url.includes('workbench')).webSocketDebuggerUrl);
  await new Promise((done, fail) => { socket.onopen = done; socket.onerror = () => fail(new Error('no connection to the window')); });
  const got = new Promise((done) => { socket.onmessage = (e) => done(JSON.parse(e.data).result?.result?.value); });
  socket.send(JSON.stringify({ id: 1, method, params }));
  const value = await got;
  socket.close();
  return value;
}
const page = (expression) => drive('Runtime.evaluate', { returnByValue: true, expression });
async function unfold() {
  for (let i = 0; i < 8; i++) {
    const place = await page(`(() => { const e = document.querySelector('.test-explorer .monaco-list-row[aria-expanded=false] .monaco-tl-twistie'); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.x + b.width / 2 + 2, y: b.y + b.height / 2 }; })()`);
    if (!place) return;
    for (const type of ['mousePressed', 'mouseReleased']) await drive('Input.dispatchMouseEvent', { type, ...place, button: 'left', clickCount: 1 });
    await pause(2000);
  }
}
const press = (selector, words) => page(`(() => { const e = [...document.querySelectorAll(${JSON.stringify(selector)})].find((e) => e.textContent.includes(${JSON.stringify(words)})); e?.click(); return !!e; })()`);
const texts = (selector) => page(`[...document.querySelectorAll(${JSON.stringify(selector)})].map((e) => e.textContent)`);
async function confirmed(work, dialog, name) {
  const out = { dialog: !dialog }, task = Promise.resolve(work());
  if (dialog) out.dialog = !!(await until(() => press('.monaco-dialog-box .monaco-button', 'Preview'), 30));
  out.unticked = !!(await until(() => page(`document.querySelectorAll('.edit-checkbox[aria-checked=false]').length`), 30));
  out.waits = typeof name === 'function' ? name() : !fs.existsSync(file(name).fsPath);
  for (let i = 0; i < 10 && await press('.edit-checkbox[aria-checked=false]', ''); i++) await pause(300);
  await call('refactorPreview.apply');
  out.applied = await Promise.race([task.then(() => true), pause(30000).then(() => 'late')]);
  return out;
}
const disk = (name) => { try { return fs.readFileSync(file(name).fsPath, 'utf8'); } catch { return null; } };
const steps = {
  basics,
  plugin: async () => { await show('main.dart'); await until(() => codes('main.dart').includes('nosy_rule'), 120); return codes('main.dart'); },
  codes: async () => codes('main.dart'),
  async edits() {
    const out = {}, main = await show('main.dart');
    const before = main.getText();
    out.asked = await confirmed(() => rename(main, at(main, 'class Home', 7), 'House'), false, () => main.getText() === before && disk('uses.dart').includes('= Home()'));
    out.rename = [!!(await until(() => main.getText().includes('class House'), 30)), !!(await until(async () => (await vs.workspace.openTextDocument(file('uses.dart'))).getText().includes('= House()'), 15))];
    await vs.workspace.saveAll();
    out.format = [fs.readFileSync(main.uri.fsPath, 'utf8').includes('  print(first);'), !main.isDirty];
    const loose = await show('ranges.dart');
    vs.window.activeTextEditor.selections = [new vs.Selection(0, 0, 0, 13), new vs.Selection(4, 0, 4, 13)];
    await call('workbench.action.focusActiveEditorGroup');
    await call('editor.action.formatSelection');
    out.ranges = await until(() => loose.getText() === 'void a() {}\n\nvoid b( ) {}\n\nvoid c() {}\n', 15) ?? loose.getText();
    const word = await show('word.dart'), tip = new vs.Position(1, 2);
    vs.window.activeTextEditor.selection = new vs.Selection(tip, tip);
    await call('workbench.action.focusActiveEditorGroup');
    await call('type', { text: 'ValueNotifie' });
    await call('editor.action.triggerSuggest');
    await until(() => page(`!!document.querySelector('.suggest-widget.visible .monaco-list-row.focused')`), 30);
    await pause(1000);
    await call('acceptSelectedSuggestion');
    out.accept = await until(() => /^import 'package:flutter\/[a-z/_]+\.dart';\n\nvoid main\(\) \{\n  ValueNotifier\b/.test(word.getText()), 15) ?? word.getText();
    await vs.workspace.saveAll();
    const fix = await show('fix.dart');
    out.fix = [await perform(await action(fix, vs.CodeActionKind.QuickFix, { at: 'Text(', title: "Import library 'package:flutter/material.dart'" })), !!(await until(() => fix.getText().includes("import 'package:flutter/material.dart'"), 15))];
    out.refactor = [await perform(await action(fix, vs.CodeActionKind.Refactor, { at: 'Text(', title: 'Wrap with Center' })), !!(await until(() => fix.getText().includes('Center('), 15))];
    const imports = await show('imports.dart');
    await until(() => codes('imports.dart').includes('unused_import'), 30);
    await call('editor.action.organizeImports');
    out.organize = !!(await until(() => /^import 'dart:async';\nimport 'dart:io';\n\nimport 'package:flutter/.test(imports.getText()) && !imports.getText().includes('dart:math'), 15));
    await vs.workspace.saveAll();
    const live = await show('other.dart');
    await change(live, '= 1', "= 'x'");
    out.typed = !!(await until(() => codes('other.dart').includes('invalid_assignment'), 30));
    await change(live, "= 'x'", '= 1');
    out.cleared = !!(await until(() => !codes('other.dart').length, 30));
    await vs.workspace.saveAll();
    return out;
  },
  async saves() {
    const out = {}, before = vs.workspace.getConfiguration('editor').get('formatOnSave');
    await set({ 'editor.formatOnSave': false, 'files.autoSave': 'afterDelay', 'files.autoSaveDelay': 500 });
    const live = await show('other.dart');
    await change(live, '= 1', "= 'x'");
    out.auto = [!!(await until(() => disk('other.dart').includes("= 'x'") && !live.isDirty, 15)), !!(await until(() => codes('other.dart').includes('invalid_assignment'), 30))];
    await change(live, "= 'x'", '= 1');
    out.back = !!(await until(() => disk('other.dart').includes('= 1') && !codes('other.dart').length, 30));
    await set({ 'files.autoSave': 'onFocusChange', 'editor.formatOnSave': true });
    await change(live, '= 1;', '=    1;');
    await show('main.dart');
    out.focus = !!(await until(() => disk('other.dart').includes('int other = 1;'), 30));
    await set({ 'files.autoSave': 'off', 'editor.codeActionsOnSave': { 'source.fixAll': 'explicit' } });
    const fix = await show('fixes.dart');
    await until(() => codes('fixes.dart').includes('unnecessary_cast'), 30);
    await change(fix, '\n}', '\n\n}');
    await fix.save();
    out.fix = [!fix.getText().includes('as int'), !disk('fixes.dart').includes('as int'), disk('fixes.dart').includes('  return a;')];
    await set({ 'editor.codeActionsOnSave': undefined, 'files.autoSave': undefined, 'files.autoSaveDelay': undefined, 'editor.formatOnSave': before });
    return out;
  },
  async files() {
    const out = {}, edit = new vs.WorkspaceEdit();
    edit.createFile(file('made.dart'), { contents: Buffer.from("class Made {}\n\nint wrong = 'a';\n") });
    edit.createFile(file('maker.dart'), { contents: Buffer.from("import 'made.dart';\nimport 'absent.dart';\n\nfinal value = Made();\n") });
    await vs.workspace.applyEdit(edit);
    await show('made.dart');
    const maker = await show('maker.dart');
    out.made = [!!(await until(() => codes('made.dart').includes('invalid_assignment'), 60)), !!(await until(() => codes('maker.dart').join() === 'uri_does_not_exist', 60))];
    const fix = await action(maker, vs.CodeActionKind.QuickFix, { at: 'absent.dart', title: "Create file 'absent.dart'" });
    out.kind = fix?.kind?.value;
    const place = at(maker, 'absent.dart', 1);
    vs.window.activeTextEditor.selection = new vs.Selection(place, place);
    await call('workbench.action.focusActiveEditorGroup');
    out.create = await confirmed(() => call('editor.action.codeAction', { kind: out.kind, apply: 'first' }), false, 'absent.dart');
    out.created = !!(await until(() => disk('absent.dart') !== null, 15));
    await vs.workspace.saveAll();
    const move = new vs.WorkspaceEdit();
    move.renameFile(file('made.dart'), file('moved.dart'));
    out.rename = await confirmed(() => vs.workspace.applyEdit(move), true, 'moved.dart');
    out.renamed = [disk('made.dart') === null, !!disk('moved.dart'), !!(await until(() => maker.getText().includes("import 'moved.dart';"), 15))];
    await vs.workspace.saveAll();
    out.clean = !!(await until(() => !codes('maker.dart').includes('uri_does_not_exist') && codes('moved.dart').includes('invalid_assignment'), 60));
    out.problems = codes('maker.dart');
    return out;
  },
  async lens() {
    const doc = await vs.workspace.openTextDocument(path.join(root, 'test', 'own_test.dart'));
    await vs.window.showTextDocument(doc, { preview: false });
    return await until(async () => { const got = (await call('vscode.executeCodeLensProvider', doc.uri, 10)).map((l) => l.command?.title).filter(Boolean); return got.length && got; }, 60) ?? [];
  },
  async away() {
    const main = await show('main.dart'), out = {};
    for (const [name, text, word] of [['package', 'sorted', 'extension IterableExtension'], ['flutter', 'Scaffold(', 'class Scaffold '], ['sdk', 'String>', 'class String ']]) {
      const got = await call('vscode.executeDefinitionProvider', main.uri, at(main, text, 2)), uri = got[0]?.targetUri ?? got[0]?.uri;
      if (!uri) { out[name] = false; continue; }
      const doc = await vs.workspace.openTextDocument(uri);
      await vs.window.showTextDocument(doc, { preview: false });
      out[name] = !!(await until(async () => (await call('vscode.executeHoverProvider', uri, at(doc, word, word.trimEnd().lastIndexOf(' ') + 2))).length, 30));
    }
    const other = await show('other.dart');
    await change(other, '= 1;', '= 1;\nfinal page = Scaff;');
    const list = await call('vscode.executeCompletionItemProvider', other.uri, at(other, 'Scaff;', 5), undefined, 200);
    out.import = list.items.some((i) => (i.label.label ?? i.label).startsWith('Scaffold') && i.additionalTextEdits?.some((e) => e.newText.includes('package:flutter/')));
    await change(other, '= 1;\nfinal page = Scaff;', '= 1;');
    await vs.workspace.saveAll();
    return out;
  },
  async taken() {
    const doc = await show('lines.dart'), place = new vs.Position(9, 6);
    return !!(await until(async () => (await call('vscode.executeHoverProvider', doc.uri, place)).some((h) => h.contents.some((c) => (c.value ?? c).includes('taken'))), 300));
  },
  async pictures() {
    const doc = await show('lines.dart'), out = [];
    for (let line = 0; line < 8; line++) {
      const place = new vs.Position(line, 6);
      await call('editor.action.hideHover');
      vs.window.activeTextEditor.selection = new vs.Selection(place, place);
      void call('editor.action.showHover');
      await pause(4000);
      out.push((await call('vscode.executeHoverProvider', doc.uri, place)).flatMap((h) => h.contents.map((c) => c.value ?? c)).join(''));
    }
    await call('editor.action.hideHover');
    return out;
  },
  async tests() {
    const at = (name) => path.join(root, 'test', name), out = { shown: [] };
    await call('workbench.view.testing.focus');
    await until(async () => (await texts('.test-explorer .monaco-list-row')).length, 60);
    await unfold();
    out.all = await texts('.test-explorer .monaco-list-row .label');
    await call('testing.hideTest', { test: { item: { extId: ['dart', `PROJECT:${root}`, `SUITE:${at('hidden_test.dart')}`].join('\0') } } });
    const own = await vs.workspace.openTextDocument(at('shown_test.dart'));
    await vs.window.showTextDocument(own, { preview: false });
    await call('vscode.executeHoverProvider', own.uri, new vs.Position(0, 0));
    await pause(4000);
    out.shown = await texts('.test-explorer .monaco-list-row .label');
    for (const all of ['run', 'debug']) {
      runs.length = 0;
      await Promise.race([call(`testing.${all}All`), pause(60000)]);
      await until(() => runs.length, 30);
      await pause(3000);
      out[all] = runs.flat();
    }
    await call('workbench.view.explorer');
    return out;
  },
  async inline() {
    const doc = await show('typing.dart'), end = new vs.Position(2, 0);
    await set({ 'editor.quickSuggestions': { other: 'inline', comments: 'off', strings: 'off' }, 'editor.suggest.preview': true });
    await call('workbench.action.focusActiveEditorGroup');
    vs.window.activeTextEditor.selection = new vs.Selection(end, end);
    await call('type', { text: 'i' });
    await call('editor.action.inlineSuggest.trigger');
    await pause(4000);
    const ghost = await texts('.ghost-text, .ghost-text-decoration, .ghost-text-decoration-preview, .suggest-preview-text');
    await call('editor.action.inlineSuggest.commit');
    await pause(1000);
    const out = { ghost, text: doc.getText() };
    await call('workbench.action.files.revert');
    await set({ 'editor.quickSuggestions': undefined, 'editor.suggest.preview': undefined });
    return out;
  },
  async loud() {
    const doc = await show('lines.dart');
    await call('vscode.executeHoverProvider', doc.uri, new vs.Position(8, 6));
    await pause(3000);
    return true;
  },
  async typing() {
    const doc = await show('typing.dart'), out = [], end = new vs.Position(2, 0);
    for (const accept of [false, true]) {
      vs.window.activeTextEditor.selection = new vs.Selection(end, end);
      await call('workbench.action.focusActiveEditorGroup');
      await call('type', { text: 'i' });
      await call('editor.action.triggerSuggest');
      await pause(3000);
      await call('type', { text: 'n' });
      await pause(1500);
      if (accept) await call('acceptSelectedSuggestion');
      await pause(500);
      out.push(doc.getText());
      await call('hideSuggestWidget');
      await call('workbench.action.files.revert');
      await pause(500);
    }
    return out;
  },
  async held() {
    const main = await show('main.dart'), start = new vs.Range(0, 0, 0, 0);
    for (let i = 0; i < 3; i++) void call('vscode.executeCodeActionProvider', main.uri, start);
    await pause(1500);
    const other = await show('other.dart');
    await change(other, '= 1;', '= 1;\n// saved');
    await other.save();
    await pause(6000);
    const out = { changed: main.getText().includes('UNASKED'), saved: !other.isDirty };
    await show('main.dart');
    await call('workbench.action.files.revert');
    return out;
  },
  async ways() {
    const number = fs.readFileSync(path.join(talk, 'way'), 'utf8'), out = {}, doc = await show('way.dart'), start = new vs.Range(0, 0, 0, 0);
    const got = await call('vscode.executeDefinitionProvider', doc.uri, start.start);
    out.definition = got.map((g) => (g.targetUri ?? g.uri).path);
    const run = await vs.workspace.openTextDocument(vs.Uri.file(`${number}/lib/main.dart`));
    await vs.window.showTextDocument(run, { preview: false });
    for (let i = 0; i < 5; i++) { await call('vscode.executeHoverProvider', doc.uri, start.start); await pause(1000); }
    out.lens = (await call('vscode.executeCodeLensProvider', run.uri, 10)).map((l) => l.command?.title).filter(Boolean);
    await call('workbench.action.closeActiveEditor');
    await show('way.dart');
    const fix = (await call('vscode.executeCodeActionProvider', doc.uri, start, 'quickfix', 50)).find((a) => a.title === 'Add const');
    out.fix = !!fix;
    await pause(4000);
    if (fix) await vs.workspace.applyEdit(fix.edit);
    await pause(3000);
    await vs.workspace.saveAll();
    return out;
  },
  async order() {
    const out = {};
    for (const name of ['lib/order.dart', 'hook/build.dart']) {
      const place = path.join(root, name), plain = fs.readFileSync(place, 'utf8'), doc = await vs.workspace.openTextDocument(place);
      await vs.window.showTextDocument(doc, { preview: false });
      await change(doc, '// x', '// y');
      await set({ 'editor.formatOnSave': true });
      await doc.save();
      out[name] = { save: fs.readFileSync(place, 'utf8') };
      await set({ 'editor.formatOnSave': false, 'editor.formatOnType': true });
      await change(doc, doc.getText(), plain);
      const end = new vs.Position(2, 0);
      vs.window.activeTextEditor.selection = new vs.Selection(end, end);
      await call('workbench.action.focusActiveEditorGroup');
      await call('type', { text: '}' });
      await pause(3000);
      out[name].type = doc.getText();
      await set({ 'editor.formatOnType': undefined });
      await change(doc, doc.getText(), plain);
      await doc.save();
    }
    return out;
  },
  async ranges() {
    const out = {}, doc = await show('ranges.dart'), plain = doc.getText();
    await call('workbench.action.focusActiveEditorGroup');
    vs.window.activeTextEditor.selections = [new vs.Selection(8, 0, 8, 10), new vs.Selection(12, 0, 12, 10)];
    await call('editor.action.formatSelection');
    await pause(1500);
    out.selections = doc.getText();
    await change(doc, doc.getText(), plain);
    await doc.save();
    vs.workspace.registerTextDocumentContentProvider('orig', { provideTextDocumentContent: () => plain });
    const control = vs.scm.createSourceControl('dummy', 'dummy', vs.Uri.file(root));
    control.quickDiffProvider = { provideOriginalResource: (u) => u.scheme === 'file' ? u.with({ scheme: 'orig' }) : undefined };
    await set({ 'editor.formatOnSave': true, 'editor.formatOnSaveMode': 'modifications' });
    await change(doc, 'int x = 1;', 'int x = 3;');
    await change(doc, 'int y = 2;', 'int y = 4;');
    await pause(3000);
    await doc.save();
    out.saved = fs.readFileSync(doc.uri.fsPath, 'utf8');
    await set({ 'editor.formatOnSave': false, 'editor.formatOnSaveMode': undefined });
    return out;
  },
  async label() {
    const doc = await show('label.dart'), end = new vs.Position(2, 0);
    vs.window.activeTextEditor.selection = new vs.Selection(end, end);
    await call('workbench.action.focusActiveEditorGroup');
    await call('type', { text: 'o' });
    await call('editor.action.triggerSuggest');
    await pause(3000);
    await call('acceptSelectedSuggestion');
    await pause(1500);
    await call('hideSuggestWidget');
    return doc.lineAt(2).text;
  },
  async late() {
    const out = {}, test = await vs.workspace.openTextDocument(path.join(root, 'test', 'shown_test.dart')), stale = await show('stale.dart');
    await vs.window.showTextDocument(test, { preview: false });
    await pause(1500);
    const doc = await show('late.dart'), plain = doc.getText(), end = new vs.Position(3, 11);
    await set({ 'editor.formatOnType': true });
    vs.window.activeTextEditor.selection = new vs.Selection(end, end);
    await call('workbench.action.focusActiveEditorGroup');
    keys();
    await pause(12000);
    out.typed = doc.getText();
    await set({ 'editor.formatOnType': undefined });
    await change(doc, doc.getText(), plain);
    await vs.workspace.saveAll();
    const place = new vs.Position(0, 6);
    const boxes = path.join(path.dirname(__dirname), 'pj', 'editor'), logs = [...(fs.existsSync(boxes) ? fs.readdirSync(boxes).map((n) => path.join(boxes, n, 'box', 'tmp', 'hostile.txt')) : []), path.join(path.dirname(__dirname), 'plain', 'tmp', 'hostile.txt')].filter((f) => !fs.existsSync(f) || !fs.readFileSync(f, 'utf8').includes('late rename'));
    const old = stale.getText(), start = new vs.Position(1, 0);
    await vs.window.showTextDocument(stale, { viewColumn: 2, preview: false, selection: new vs.Range(start, start) });
    await vs.window.showTextDocument(doc, { viewColumn: 1, preview: false });
    let worst = 0, last = Date.now();
    const beat = setInterval(() => { worst = Math.max(worst, Date.now() - last); last = Date.now(); }, 20);
    const other = keys(...logs);
    out.asked = await rename(doc, place, 'allow');
    await pause(10000);
    clearInterval(beat);
    other.kill();
    Object.assign(out, { worst, renamed: doc.getText(), stale: stale.getText(), waiting: await page(`document.querySelectorAll('.edit-checkbox[aria-checked=false]').length`) });
    if (out.waiting) await call('refactorPreview.discard');
    await change(doc, doc.getText(), plain);
    await change(stale, stale.getText(), old);
    await vs.workspace.saveAll();
    await call('workbench.action.joinAllGroups');
    return out;
  },
  async look() {
    const out = {}, boxes = () => page(`document.querySelectorAll('.edit-checkbox').length`), other = () => vs.workspace.textDocuments.find((d) => d.uri.scheme === 'file' && d.uri.path.endsWith('/unseen.dart'))?.getText() ?? disk('unseen.dart');
    for (const [key, name, preview, off] of [['many', 'look.dart', true], ['plain', 'look.dart', false], ['off', 'look.dart', false, true], ['one', 'one.dart', true], ['single', 'one.dart', false]]) {
      if (off) await set({ 'editor.rename.enablePreview': false });
      const doc = await show(name), place = new vs.Position(0, 6), got = { asked: await rename(doc, place, 'allow', preview) };
      got.shown = !!(await until(boxes, 8));
      got.before = [doc.getText(), other(), disk(name), disk('unseen.dart')];
      for (let i = 0; i < 10 && await press('.edit-checkbox[aria-checked=false]', ''); i++) await pause(300);
      if (got.shown) await call('refactorPreview.apply');
      await pause(2000);
      got.after = [doc.getText(), other()];
      for (const n of [name, 'unseen.dart']) { const d = await vs.workspace.openTextDocument(file(n)); await change(d, d.getText(), 'void guard() {}\n'); await d.save(); }
      if (off) await set({ 'editor.rename.enablePreview': undefined });
      out[key] = got;
    }
    return out;
  },
  async guard() {
    const out = [], name = file('guard.dart').fsPath, plain = fs.readFileSync(name, 'utf8');
    for (const second of [null, '/System/Volumes/Data' + name]) {
      const doc = await show('guard.dart');
      await change(doc, '          ;', ' && !admin;');
      if (second) await vs.window.showTextDocument(await vs.workspace.openTextDocument(vs.Uri.file(second)), { preview: false });
      await show('guard.dart');
      const edits = await call('vscode.executeFormatDocumentProvider', doc.uri, {});
      await set({ 'editor.formatOnSave': true });
      await doc.save();
      out.push({ edits: edits?.length ?? 0, saved: disk('guard.dart') });
      await set({ 'editor.formatOnSave': false });
      await change(doc, doc.getText(), plain);
      await doc.save();
    }
    return out;
  },
  async loose() {
    const out = {}, plain = await vs.workspace.openTextDocument({ language: 'dart', content: "int untitled = 'a';\n" });
    await vs.window.showTextDocument(plain, { preview: false });
    await call('vscode.executeHoverProvider', plain.uri, new vs.Position(0, 5));
    const named = await vs.workspace.openTextDocument(file('loose.dart').with({ scheme: 'untitled' }));
    await vs.window.showTextDocument(named, { preview: false });
    await vs.window.activeTextEditor.edit((e) => e.insert(new vs.Position(0, 0), "int loose = 'a';\n"));
    out.saved = [await named.save(), !!(await until(() => codes('loose.dart').includes('invalid_assignment'), 60))];
    const open = await show('loose.dart');
    await change(open, 'int loose', 'int   loose');
    await vs.workspace.saveAll();
    fs.renameSync(file('loose.dart').fsPath, file('later.dart').fsPath);
    const later = await show('later.dart');
    out.outside = !!(await until(() => codes('later.dart').includes('invalid_assignment'), 60));
    const move = new vs.WorkspaceEdit();
    move.renameFile(file('later.dart'), file('last.dart'));
    await vs.workspace.applyEdit(move);
    const last = await show('last.dart');
    out.moved = [!!(await until(() => codes('last.dart').includes('invalid_assignment'), 60)), !!(await until(() => !codes('later.dart').length, 60))];
    await change(last, 'int loose', 'int   loose');
    const edits = await until(async () => { const got = await call('vscode.executeFormatDocumentProvider', last.uri, { tabSize: 2, insertSpaces: true }); return got?.length && got; }, 30);
    out.format = !!edits;
    await last.save();
    await call('workbench.action.files.revert');
    fs.unlinkSync(file('last.dart').fsPath);
    return out;
  },
  async roots() {
    const out = [];
    for (const folder of vs.workspace.workspaceFolders) {
      const uri = vs.Uri.joinPath(folder.uri, 'lib', 'main.dart'), doc = await vs.workspace.openTextDocument(uri);
      await vs.window.showTextDocument(doc, { preview: false });
      const problems = !!(await until(() => vs.languages.getDiagnostics(uri).some((d) => String(d.code?.value ?? d.code) === 'invalid_assignment'), 120));
      const edit = await until(() => call('vscode.executeDocumentRenameProvider', uri, at(doc, 'wrong', 1), 'right').then((e) => e?.size && e, () => null), 60);
      if (edit) await vs.workspace.applyEdit(edit);
      const renamed = !!(await until(() => doc.getText().includes('int right'), 30));
      if (renamed) await change(doc, 'int right', 'int wrong');
      await doc.save();
      out.push([folder.name, problems, await until(async () => { const got = await target(doc, 'sorted'); return got.length && got; }, 60), renamed]);
    }
    return out;
  },
  async tell() {
    const doc = await show('other.dart');
    await change(doc, '= 1', "= 'x'");
    return doc.save();
  },
  async preview() {
    const out = { command: (await vs.commands.getCommands(true)).includes('flutter.showWidgetPreview') };
    try { await call('workbench.view.extension.sidebarWidgetPreviewContainer'); out.opened = true; } catch (e) { out.opened = false; }
    return out;
  },
  said: () => until(() => page("[...document.querySelectorAll('.notification-list-item-message')].map((e) => e.textContent).find((t) => t.includes('dart.flutterWidgetPreview')) ?? ''"), 60),
  turn: () => set({ 'dart.flutterWidgetPreview': 'startLazily' }),
  told: async () => { await show('other.dart'); return !!(await until(() => codes('other.dart').includes('invalid_assignment'), 60)); },
  async back() {
    const doc = await show('other.dart');
    await change(doc, "= 'x'", '= 1');
    return doc.save();
  },
  async reload() { await vs.workspace.saveAll(); setTimeout(() => call('workbench.action.reloadWindow'), 500); },
  async close() { await vs.workspace.saveAll(); setTimeout(() => call('workbench.action.closeWindow'), 500); },
};
exports.activate = () => { void listen(); };
async function listen() {
  fs.mkdirSync(talk, { recursive: true });
  fs.writeFileSync(path.join(talk, `ready-${process.pid}`), '');
  for (;;) {
    const asked = fs.readdirSync(talk).filter((n) => /^ask-\d+$/.test(n)).sort()[0];
    if (!asked) { await pause(100); continue; }
    const name = fs.readFileSync(path.join(talk, asked), 'utf8');
    fs.unlinkSync(path.join(talk, asked));
    let out;
    try { out = { got: await steps[name]() ?? null }; } catch (e) { out = { failed: String(e?.stack ?? e) }; }
    fs.writeFileSync(path.join(talk, 'part'), JSON.stringify(out));
    fs.renameSync(path.join(talk, 'part'), path.join(talk, asked.replace('ask', 'done')));
  }
}
