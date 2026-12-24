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
const steps = {
  basics,
  plugin: async () => { await show('main.dart'); await until(() => codes('main.dart').includes('nosy_rule'), 120); return codes('main.dart'); },
  codes: async () => codes('main.dart'),
  async edits() {
    const out = {}, main = await show('main.dart');
    const rename = await call('vscode.executeDocumentRenameProvider', main.uri, at(main, 'class Home', 7), 'House');
    out.rename = [await vs.workspace.applyEdit(rename), main.getText().includes('class House'), (await vs.workspace.openTextDocument(file('uses.dart'))).getText().includes('= House()')];
    await vs.workspace.saveAll();
    out.format = [fs.readFileSync(main.uri.fsPath, 'utf8').includes('  print(first);'), !main.isDirty];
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
