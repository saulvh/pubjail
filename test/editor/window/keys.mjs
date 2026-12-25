import fs from 'fs';
const port = fs.readFileSync(process.argv[2], 'utf8').split('\n')[0];
const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const socket = new WebSocket(list.find((p) => p.type === 'page' && p.url.includes('workbench')).webSocketDebuggerUrl);
await new Promise((done) => socket.onopen = done);
let id = 0;
const send = (method, params) => new Promise((done) => {
  const n = ++id;
  const on = (e) => { if (JSON.parse(e.data).id === n) { socket.removeEventListener('message', on); done(); } };
  socket.addEventListener('message', on);
  socket.send(JSON.stringify({ id: n, method, params }));
});
const key = async (name, number, text, more = {}) => {
  await send('Input.dispatchKeyEvent', { type: text ? 'keyDown' : 'rawKeyDown', key: name, code: name, windowsVirtualKeyCode: number, nativeVirtualKeyCode: number, ...(text ? { text, unmodifiedText: text } : {}), ...more });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: name, code: name, windowsVirtualKeyCode: number, nativeVirtualKeyCode: number, ...more });
};
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const logs = process.argv.slice(3), asked = () => logs.some((f) => fs.existsSync(f) && fs.readFileSync(f, 'utf8').split('\n').includes('late rename'));
if (logs.length) {
  while (!asked()) await pause(50);
  await pause(300);
  await key('2', 50, undefined, { code: 'Digit2', modifiers: 4 });
  await pause(100);
  await send('Input.insertText', { text: 'void f() {erase();} ' });
} else {
  await send('Input.insertText', { text: ';' });
  await pause(1500);
  await key('ArrowDown', 40);
  await key('ArrowDown', 40);
  await key('Enter', 13, '\r');
}
await pause(500);
socket.close();
