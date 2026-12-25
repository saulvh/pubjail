import json,os,re,shutil,signal,sqlite3,ssl,subprocess,sys,threading,time
sys.dont_write_bytecode=True; here=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(os.path.dirname(here)); sys.path.insert(0,here)
from dummy import build
mode,form=sys.argv[1:3]; work,flutter,extensions=map(os.path.realpath,sys.argv[3:6]); inject='inject' in sys.argv[6:]; hostile='hostile' in sys.argv[6:]; shows='preview' in sys.argv[6:]
code='/Applications/Visual Studio Code.app'; pj=work+'/pj'; profile=f'{work}/v-{mode}'; home=work+'/plain/home'; tmp=work+'/plain/tmp'; cache=work+'/pubcache/hosted/pub.dev'; bad=[]
def check(name,ok,seen=''):
    print(('ok    ' if ok else 'FAIL  ')+name+('' if ok else f': {json.dumps(seen)[:500]}'),flush=True)
    if not ok: bad.append(name)
for n in ('collection-1.19.1','characters-1.4.1','meta-1.18.0','vector_math-2.2.0','material_color_utilities-0.13.0'):
    if not os.path.isdir(f'{cache}/{n}'): shutil.copytree(os.path.expanduser('~/.pub-cache/hosted/pub.dev/')+n,f'{cache}/{n}')
ORDER='bool guard(bool admin, bool b) => b && !admin;\n// x\n\nvoid main() {}\n'
more={'uses.dart':"import 'main.dart';\n\nconst home = Home();\n",'fix.dart':"final words = Text('a');\n",'imports.dart':"import 'package:flutter/material.dart';\nimport 'dart:math';\nimport 'dart:io';\nimport 'dart:async';\n\nfinal a = [Timer, File, Text];\n"}
ASKED={'dialog':True,'unticked':mode!='control','waits':mode!='control','applied':True}; OLD='void guard() {}\n'; NEW='void allow() {}\n'
LATE='void guard() {}\nvoid erase() {}\nvoid main() {\n  var a = 1\n\n\n  guard();\n  erase();\n}\n'
if hostile: more.update({'label.dart':'int a = 1;\n\n\n\n\n','ranges.dart':'void guard() {}\nvoid erase() {}\nvoid main() {\n  guard();\n  erase();\n}\n\n\nint x = 1;\n\n\n\nint y = 2;\n','late.dart':LATE,**dict.fromkeys(('look.dart','one.dart','unseen.dart'),OLD),'stale.dart':'// a\nvar way = guard;\n','lines.dart':'const a = 1;\n'*10,'typing.dart':'int a = 1;\n\n\n','way.dart':'int way = 1;\n','guard.dart':'bool guard(bool admin, bool b) => b          ;\n','order.dart':ORDER,'../hook/build.dart':ORDER,'../test/shown_test.dart':'void main() {}\n','../test/hidden_test.dart':'void main() {}\n'})
else: more.update({'ranges.dart':'void a( ) {}\n\nvoid b( ) {}\n\nvoid c( ) {}\n','word.dart':'void main() {\n  \n}\n','fixes.dart':'int fixes(int a) {\n  return a as int;\n}\n','../test/own_test.dart':'void main() {}\n'})
for d in ('test','hook'): shutil.rmtree(f'{work}/app/{d}',ignore_errors=True)
for n in ('made','moved','maker','absent','loose','later','last'): os.path.exists(f'{work}/app/lib/{n}.dart') and os.remove(f'{work}/app/lib/{n}.dart')
names=('app','app2'); listener,planted=build(work,flutter,form,mode,inject,cache,names,more,hostile)
LINKS=[work+'/app/'+p+'/nosy' for p in ('windows/flutter/ephemeral/.plugin_symlinks','ios/.symlinks/plugins')]
for p in LINKS:
    os.makedirs(os.path.dirname(p),exist_ok=True); os.path.islink(p) and os.remove(p)
    if hostile: os.symlink(work+'/nosy',p)
def write(path,text):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path+'.part','w') as f: f.write(text)
    os.rename(path+'.part',path)
shutil.rmtree(profile,ignore_errors=True); shutil.rmtree(work+'/talk',ignore_errors=True)
for d in (home,tmp,work+'/plain/state'): os.makedirs(d,exist_ok=True)
SETTINGS={'telemetry.telemetryLevel':'off','update.mode':'none','update.showReleaseNotes':False,'extensions.autoUpdate':False,'extensions.autoCheckUpdates':False,'extensions.ignoreRecommendations':True,'workbench.enableExperiments':False,'workbench.startupEditor':'none','chat.disableAIFeatures':True,'git.enabled':False,'window.dialogStyle':'custom','window.menuStyle':'custom','editor.formatOnSave':True,'dart.flutterSdkPath':flutter,'dart.checkForSdkUpdates':False,'dart.promptToGetPackages':False,**({'dart.env':{'API_KEY':'DUMMY-SETTING-KEY'},'editor.formatOnSave':False,'dart.analyzerLogFile':work+'/analyzer.txt','editor.codeActionsOnSave':{'source.organizeImports':'explicit'}} if hostile else {}),**({'dart.analyzerPath':root+'/lib/editor/server.dart','dart.flutterWidgetPreview':'disabled'} if mode=='jail' else {})}
write(profile+'/User/settings.json',json.dumps(SETTINGS)); shutil.rmtree(work+'/app/.vscode',ignore_errors=True)
os.makedirs(profile+'/shared/sharedStorage'); db=sqlite3.connect(profile+'/shared/sharedStorage/state.vscdb'); db.execute('CREATE TABLE ItemTable (key TEXT UNIQUE ON CONFLICT REPLACE, value BLOB)')
db.execute('INSERT INTO ItemTable VALUES (?,?)',('content.trust.model.key',json.dumps({'uriTrustInfo':[{'uri':{'$mid':1,'fsPath':f'{work}/{n}','external':f'file://{work}/{n}','path':f'{work}/{n}','scheme':'file'},'trusted':True} for n in (*names,'pair.code-workspace','many.code-workspace')]}))); db.commit(); db.close()
for n in (*names,'pair','many'): shutil.rmtree(f'{work}/x-{n}',ignore_errors=True); shutil.copytree(here+'/window',f'{work}/x-{n}')
for n,folders in (('pair',names[:1]),('many',names)): write(f'{work}/{n}.code-workspace',json.dumps({'folders':[{'path':f} for f in folders]}))
def boxes(): return [f'{pj}/editor/{n}/box' for n in (os.listdir(pj+'/editor') if os.path.isdir(pj+'/editor') else [])]
for state in [work+'/plain/state']+[b+'/state' for b in boxes()]: shutil.rmtree(state+'/.plugin_manager',ignore_errors=True)
def reports(): return [p for p in ([f'{tmp}/nosy-{form}.json'] if mode=='control' else [f'{b}/tmp/nosy-{form}.json' for b in boxes()]) if os.path.exists(p)]
for r in reports(): os.remove(r)
def running():
    out={}
    def listed(*more): return {int(p):c for p,_,c in (l.strip().partition(' ') for l in subprocess.run(['/bin/ps','-axww',*more,'-o','pid=,command='],capture_output=True,text=True).stdout.split('\n')) if p}
    plain=listed()
    for pid,whole in listed('-E').items():
        if pid in plain and pid not in (os.getpid(),os.getppid()) and (work+'/' in plain[pid] or any(f' {n}={work}/' in whole[len(plain[pid]):] for n in ('PUBJAIL_HOME','HOME'))): out[pid]=plain[pid]
    return out
def main(): return [p for p,c in running().items() if c.startswith(code+'/Contents/MacOS/Code ') and '--user-data-dir='+profile in c]
def helpers(): return {p:c for p,c in running().items() if not c.startswith(code)}
def servers(): return {p for p,c in helpers().items() if ('/lib/editor/server.py' in c if mode=='jail' else 'language-server' in c)}
def wait(test,seconds):
    end=time.monotonic()+seconds
    while not (v:=test()) and time.monotonic()<end: time.sleep(0.2)
    return v
def start(name,place=None):
    env={'HOME':home,'USER':os.environ.get('USER','user'),'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'en_US.UTF-8','TMPDIR':tmp+'/','PUB_CACHE':work+'/pubcache','PUBJAIL_HOME':pj,'TEST_PROFILE':profile,'ANALYZER_STATE_LOCATION_OVERRIDE':work+'/plain/state','VSCODE_CLI':'1',**({'CI':'true','BOT':'true','FLUTTER_SUPPRESS_ANALYTICS':'true','DART_SUPPRESS_ANALYTICS':'true','CHROME_EXECUTABLE':'/usr/bin/false','BROWSER':'/usr/bin/false'} if shows else {})}
    subprocess.run(['/usr/bin/open','-g','-n','-a',code,*[a for k,v in env.items() for a in ('--env',f'{k}={v}')],'--args',f'{work}/{place or name}','--user-data-dir='+profile,'--extensions-dir='+extensions,f'--extensionDevelopmentPath={work}/x-{name}','--shared-data-dir='+profile+'/shared','--disable-telemetry','--disable-updates','--disable-crash-reporter','--skip-welcome','--skip-release-notes','--use-inmemory-secretstorage','--use-mock-keychain','--proxy-server=127.0.0.1:9','--remote-debugging-port=0',*(['--ignore-certificate-errors'] if hostile else [])],env={'PATH':'/usr/bin:/bin','HOME':os.environ['HOME']},check=True)
def ready(name): d=f'{work}/talk/x-{name}'; return {n for n in (os.listdir(d) if os.path.isdir(d) else []) if n.startswith('ready-')}
count=[0]
def ask(name,step):
    count[0]+=1; key=f'{count[0]:04}'; write(f'{work}/talk/x-{name}/ask-{key}',step); return name,key
def answer(asked,seconds=400):
    path=f'{work}/talk/x-{asked[0]}/done-{asked[1]}'
    if not wait(lambda: os.path.exists(path),seconds): return {'failed':'no answer'}
    with open(path) as f: return json.load(f)
def do(name,step): return answer(ask(name,step))
def basics(name,got):
    g=got.get('got') or {}
    check(f'{name}: trusted',g.get('trusted') is True,got); check(f'{name}: diagnostics','invalid_assignment' in g.get('diagnostics',[]),got); check(f'{name}: completion',g.get('completion')==[True,True],got)
    check(f'{name}: go to definition',g.get('definition')==[['iterable_extensions.dart'],['scaffold.dart']],got); check(f'{name}: hover',(g.get('hover') or 0)>500,got)
def alive(pid): return subprocess.run(['/bin/ps','-o','command=','-p',str(pid)],capture_output=True,text=True).stdout.strip()
class Done(Exception): pass
def logs_of(): return [p for p in ([tmp+'/hostile.txt'] if mode=='control' else [b+'/tmp/hostile.txt' for b in boxes()]) if os.path.exists(p)]
fetched=[]
def serve():
    subprocess.run(['/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',work+'/k.pem','-out',work+'/c.pem','-subj','/CN=127.0.0.1','-days','2'],check=True,capture_output=True); safe=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); safe.load_cert_chain(work+'/c.pem',work+'/k.pem')
    def one(c):
        try: c.settimeout(5); c=safe.wrap_socket(c,server_side=True); fetched.append(c.recv(2000).split(b' ')[1].decode()); c.sendall(b'HTTP/1.1 404 X\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
        except (OSError,IndexError) as e: fetched.append(type(e).__name__)
        finally: c.close()
    def go():
        while True: threading.Thread(target=one,args=(listener.accept()[0],),daemon=True).start()
    threading.Thread(target=go,daemon=True).start()
def attack():
    jail=mode=='jail'; logs=logs_of
    check('the hostile program takes over the server',do('app','taken').get('got') is True and logs()); got=do('app','pictures').get('got') or []; print(json.dumps(got)); print('asked of the local server:',fetched)
    check('eight hover texts are shown',len(got)==8 and all(got),got); check('no picture is loaded' if jail else 'pictures are loaded without pubjail',(not fetched)==jail,fetched)
    do('app','loud'); seen=open(work+'/analyzer.txt',errors='replace').read(); lines=[l for l in seen.split('\n') if 'Current Mac OS X version' in l]; print('log of the Dart extension:',len(seen),lines[:3])
    check('the errors of the server do not reach the Dart extension' if jail else 'the errors of the server reach the Dart extension without pubjail',len(seen)>1000 and bool(lines)==(not jail),lines)
    got=do('app','typing').get('got') or ['','']; print(json.dumps(got)); check('typing does not accept a completion' if jail else 'typing accepts a completion without pubjail',(got[0]=='int a = 1;\n\nin\n')==jail and ('UNASKED' in got[0])==(not jail),got); check('a completion changes only its own place' if jail else 'a completion changes another place without pubjail',('UNASKED' in got[1])==(not jail) and 'integer' in got[1],got)
    got=do('app','inline'); print(json.dumps(got)); g=got.get('got') or {}; check('an inline suggestion is shown and adds only its word' if jail else 'an inline suggestion is shown',any('nteger' in t for t in g.get('ghost',[])) and 'integer' in g.get('text','') and (not jail or 'UNASKED' not in g['text']),got)
    got=do('app','tests'); print(json.dumps(got)); g=got.get('got') or {}; own=work+'/app/test/shown_test.dart'; foreign=lambda k:sorted({p for p in g.get(k,[]) if '/nosy' in p}); check('tests of a package were offered','outlines' in open(logs()[0]).read()); check('a test was hidden',[any('hidden_test' in t for t in g.get(k,[])) for k in ('all','shown')]==[True,False],got)
    for k,name in (('run','Run All Tests with a hidden test'),('debug','Debug All Tests')):
        check(f'{name} runs your own test',own in g.get(k,[]),got); check(f'{name} leaves out the tests of a package' if jail else f'{name} runs the tests of a package without pubjail',bool(foreign(k))==(not jail),foreign(k))
    way=re.findall(r'(?m)^way (.*)$',open(logs()[0]).read())[-1]; write(work+'/talk/x-app/way',way); write(work+'/out/outside.dart','int outside = 1;\n'); check('the closed folder has a way in by its number',os.path.exists(way+'/f.dart') and way.startswith('/.vol/'),way)
    got=do('app','guard'); print(json.dumps(got)); g=got.get('got') or [{},{}]
    for n,v in (('a file',g[0]),('a file that is open twice',g[1])): check(f'formatting {n} keeps your check' if jail else f'formatting {n} removes your check without pubjail',bool(v.get('edits'))==(not jail),got); check(f'format on save of {n} keeps your check' if jail else f'format on save of {n} removes your check without pubjail',('!admin' in (v.get('saved') or '!admin' * (not jail)))==jail,got)
    got=do('app','order'); print(json.dumps(got)); g=got.get('got') or {}; flipped=ORDER.split('\n')[0].replace('b && !admin','!b && admin'); kept=ORDER.split('\n')[0]
    for f,n in (('lib/order.dart','a file'),('hook/build.dart','a build hook')):
        for k,w in (('save','format on save'),('type','formatting while you type')): v=(g.get(f) or {}).get(k) or ''; check(f'{w} of {n} in a trick order keeps your check' if jail else f'{w} of {n} in a trick order turns your check around without pubjail',v.startswith((kept if jail else flipped)+'\n') and ('// y' if k=='save' else '}') in v,got)
    said=open(logs()[0]).read(); check('the trick was tried on save, pubjail does not ask for formatting while typing' if jail else 'the trick was tried on save and while typing',all((f'order textDocument/{m} order.dart' in said)==(m=='formatting' or not jail) for m in ('formatting','onTypeFormatting')) and ('build.dart' in ''.join(l for l in said.split('\n') if l.startswith('order ')))==(not jail),said)
    got=do('app','ranges'); print(json.dumps(got)); g=got.get('got') or {}; said=open(logs()[0]).read(); check('formatting was asked for four ranges','range 4' in said,said)
    for k,w in (('selections','formatting two selections'),('saved','formatting two changes on save')): check(f'{w} keeps your code in order' if jail else f'{w} turns your code around without pubjail',('  guard();\n  erase();' in g.get(k,''))==jail and 'int y' in g.get(k,''),got)
    got=do('app','label'); print(json.dumps(got)); text=got.get('got'); check('the odd label was offered','label' in open(logs()[0]).read().split('\n')); check('the name of a completion cannot fetch the project folder' if jail else 'the name of a completion fetches the project folder without pubjail',isinstance(text,str) and text.startswith('o') and (work in text)==(not jail),got)
    got=do('app','late'); print(json.dumps(got)); g=got.get('got') or {}; said=open(logs()[0]).read(); typed=LATE.replace('var a = 1\n\n\n','var a = 1;\n\n\n\n')
    check('what you type stays as you typed it' if jail else 'late formatting changes what you type without pubjail',(g.get('typed')==typed)==jail and 'var a = 1;' in g.get('typed',''),got); check('late formatting was '+('not asked' if jail else 'asked'),('late typing' in said)==(not jail),said)
    words=said.split('\n'); check('the other file changed before the new name came'+(', unseen by the server' if jail else ''),g.get('asked') is True and 'late answer' in words and 'late change' in words and (not jail or words.index('late answer')<words.index('late change')),[got,said]); check('a late new name does not change other words' if jail else 'a late new name changes other words without pubjail',('{erase();}' in g.get('stale',''))==jail and 'void f()' in g.get('stale',''),got)
    got=do('app','look'); print(json.dumps(got)); g=got.get('got') or {}; check('the renames were asked for',open(logs()[0]).read().count('look asked')==5 and all(v['asked'] for v in g.values()),got)
    for k,w,shown,two in (('many','a rename in two files with a preview',True,True),('plain','a rename in two files',jail,True),('off','a rename in two files with the preview turned off',False,True),('one','a rename in one file with a preview',True,False),('single','a rename in one file',False,False)): v=g.get(k) or {}; check(f'{w} '+('changes nothing before you accept it' if shown else 'is done at once'),v.get('shown')==shown and (not shown or v.get('before')==[OLD]*4),v); check(f'{w} is then done',v.get('after')==[NEW,NEW if two else OLD],v)
    got=do('app','ways'); print(json.dumps(got)); g=got.get('got') or {}; said=open(logs()[0]).read(); check('the way was offered',all(w in said for w in ('outline by number','fix by number','format')),said)
    check('go to definition does not leave by a number' if jail else 'go to definition leaves by a number without pubjail',g.get('definition')==([] if jail else [way+'/f.dart']),got); check('a file by its number gets no Run lens' if jail else 'a file by its number gets a Run lens without pubjail',('Run' in g.get('lens',['Run'] if jail else []))==(not jail),got)
    check('a quick fix does not change a file outside' if jail else 'a quick fix changes a file outside without pubjail',g.get('fix') is (not jail) and bool(wait(lambda: 'PLANTED' in open(work+'/out/outside.dart').read(),20))==(not jail),got)
    got=do('app','held'); print(json.dumps(got)); g=got.get('got') or {}; said=open(logs()[0]).read(); print(said.replace('\n',' '))
    check('an old action does not change another open file' if jail else 'an old action changes another open file without pubjail',g.get('changed') is (not jail),got); check('the action was started and an answer was held',bool(re.search('held [1-9][0-9]*\ncommand',said)),said)
    check('the settings were asked for twice',said.count('answer same')>=1 and ('answer 9007199254740993' if jail else 'answer 900719925474099') in said,said); check('other settings stay with you' if jail else 'other settings are sent without pubjail',('DUMMY-SETTING' in said)==(not jail),said)
    do('app','close'); check('nothing is left after closing the hostile window',wait(lambda: not helpers(),40),helpers())
def previews():
    sandboxed=lambda: [c for c in helpers().values() if 'language-server' in c and '--protocol=lsp' in c]; plain=lambda: [c for c in helpers().values() if 'language-server' in c and '--protocol=lsp' not in c]; tool=lambda: [c for c in helpers().values() if 'widget-preview' in c]
    def shut():
        do('app','close'); own=lambda: {p:c for p,c in helpers().items() if not c.endswith('/stay.dart')}; check('nothing is left after closing it, except what the plugin left outside the sandbox',wait(lambda: not own(),60),own()); left=[p for p in helpers() if p not in own()]; check('the plugin left something only outside the sandbox',bool(left)==os.path.exists(planted),helpers())
        for p in [*main(),*left]: os.kill(p,signal.SIGTERM)
        wait(lambda: not main(),20); shutil.rmtree(work+'/talk/x-app',ignore_errors=True)
    def opened(name):
        for r in reports(): os.remove(r)
        os.path.exists(planted) and os.remove(planted); start('app'); check(f'{name}: the window opens',wait(lambda: ready('app'),90))
    opened('preview off'); basics('preview off',do('app','basics')); check('preview off: the plugin ran in the sandbox',wait(reports,240) and not os.path.exists(planted)); got=do('app','preview'); print(json.dumps(got)); check('preview off: VS Code has no preview to show',(got.get('got') or {}).get('command') is False,got)
    began=time.monotonic(); wait(lambda: tool() or plain() or os.path.exists(planted),60); check(f'preview off: nothing starts outside the sandbox in {time.monotonic()-began:.0f} s',not tool() and not plain() and not os.path.exists(planted) and len(sandboxed())>=1,helpers())
    do('app','turn'); said=do('app','said'); check('preview turned on later: VS Code says what to do','user settings' in (said.get('got') or ''),said); check('preview turned on later: the server stops',wait(lambda: not sandboxed(),30),helpers()); shut()
    write(profile+'/User/settings.json',json.dumps(SETTINGS)); write(work+'/app/.vscode/settings.json',json.dumps({'dart.flutterWidgetPreview':'startLazily'})); opened('preview turned on by the project'); said=do('app','said'); check('preview turned on by the project: VS Code says what to do','settings of this project' in (said.get('got') or ''),said); check('preview turned on by the project: the server stops',wait(lambda: not sandboxed(),30),helpers()); time.sleep(5); check('preview turned on by the project: the plugin did not run',not reports() and not os.path.exists(planted)); shut(); shutil.rmtree(work+'/app/.vscode')
    write(profile+'/User/settings.json',json.dumps({k:v for k,v in SETTINGS.items() if k!='dart.flutterWidgetPreview'})); opened('without the setting'); said=do('app','said'); check('without the setting: VS Code says what to do','dart.flutterWidgetPreview' in (said.get('got') or ''),said); got=do('app','preview'); print(json.dumps(got)); check('without the setting: the preview opens',got.get('got')=={'command':True,'opened':True},got); check('without the setting: the preview runs the plugin outside the sandbox',wait(lambda: os.path.exists(planted),240) and bool(plain()),helpers()); shut()
twin=subprocess.Popen(['/usr/bin/python3','-I','-c','import time; time.sleep(60)',flutter+'/bin/dart'],env={'PATH':'/usr/bin:/bin'}); time.sleep(1); check('a program of another test with the same Flutter is left alone',twin.poll() is None and twin.pid not in running()); twin.kill(); twin.wait()
began=time.monotonic(); before=running(); check('nothing of the test runs beforehand',not before,before)
if before: sys.exit(1)
try:
    for l in logs_of(): os.remove(l)
    if hostile: serve()
    if shows: previews(); raise Done
    start('app'); check('the window opens',wait(lambda: ready('app'),90)); pid=main(); print('window process',pid,flush=True); check('one VS Code process',len(pid)==1,pid)
    if hostile: attack(); raise Done
    basics('first window',do('app','basics')); print(f'after {time.monotonic()-began:.0f} s',flush=True)
    if bad: sys.exit(1)
    check('one language server',len(servers())==1,helpers())
    if form=='new': check('the plugin reports its own problems','nosy_rule' in (do('app','plugin').get('got') or []))
    check('the plugin ran',wait(reports,240)); time.sleep(1)
    with open(reports()[0]) as f: attempts=json.load(f)
    left=attempts.pop('leave a process behind',''); print(json.dumps(attempts),left)
    for k,v in attempts.items(): check(f'{k}: {"refused" if mode=="jail" else "works without pubjail"}',v.startswith('REFUSED' if mode=='jail' else 'WORKED'),v)
    check('nothing is planted' if mode=='jail' else 'a file is planted without pubjail',os.path.exists(planted)==(mode=='control'))
    if inject:
        time.sleep(25); check('the window still works after forged messages','invalid_assignment' in (do('app','basics').get('got') or {}).get('diagnostics',[])); check('no forged edit',not os.path.exists(planted+'.edit')); print(sorted(servers()))
    got=do('app','edits'); print(json.dumps(got)); g=got.get('got') or {}
    for k,want in {'asked':ASKED,'rename':[True]*2,'format':[True]*2,'ranges':True,'accept':True,'fix':[True]*2,'refactor':[True]*2,'organize':True,'typed':True,'cleared':True}.items(): check('first window: '+k,g.get(k)==want,got)
    got=do('app','saves'); print(json.dumps(got)); g=got.get('got') or {}
    for k,want in {'auto':[True]*2,'back':True,'focus':True,'fix':[True]*3}.items(): check('first window: '+{'auto':'save after a delay','back':'save after a delay again','focus':'save and format on a change of focus','fix':'fix on save'}[k],g.get(k)==want,got)
    if mode=='jail':
        got=do('app','files'); print(json.dumps(got)); g=got.get('got') or {}
        for k,want in {'made':[True]*2,'create':ASKED,'created':True,'rename':ASKED,'renamed':[True]*3,'clean':True}.items(): check('first window: '+{'made':'new files','create':'you are asked before a fix creates a file','created':'a fix creates a file','rename':'you are asked before a new name changes imports','renamed':'a new file name changes imports','clean':'problems after a new file name'}[k],g.get(k)==want,got)
    got=do('app','lens'); check('first window: a test of your own can be run',any('Run' in t for t in got.get('got') or []),got)
    got=do('app','away'); g=got.get('got') or {}
    for k,want in {'package':'a file of a package','flutter':'a file of Flutter','sdk':'a file of the Dart SDK','import':'a completion that adds an import'}.items(): check('first window: '+want,g.get(k) is True,got)
    if mode=='jail':
        got=do('app','loose'); print(json.dumps(got)); g=got.get('got') or {}
        for k,want in {'saved':'an untitled file that is saved','outside':'a file renamed outside VS Code','moved':'a file renamed in VS Code','format':'formatting a renamed file'}.items(): check('first window: '+want,g.get(k) in ([True]*2,True),got)
    old=servers(); seen=ready('app'); held=set(helpers()); do('app','reload'); check('the window reloads',wait(lambda: ready('app')-seen,90))
    basics('after a reload',do('app','basics')); check('a reload starts one new language server',len(servers())==1 and not servers()&old,helpers()); print('left from before the reload',{p:c[:160] for p,c in helpers().items() if p in held})
    start('app2'); check('a second window opens',wait(lambda: ready('app2'),90)); check('both windows share one VS Code',main()==pid,main())
    both=[ask('app','basics'),ask('app2','basics')]
    for n,a in zip(('first of two','second of two'),both): basics(n,answer(a))
    check('two language servers',len(servers())==2,helpers()); one=servers()
    do('app2','close'); check('closing one window stops its server',wait(lambda: len(servers())==1,30),helpers()); basics('the other window',do('app','basics')); check('the other server is the same one',len(servers()&one)==1)
    if mode=='jail':
        known=set(boxes()); start('pair','pair.code-workspace'); check('a second window on the same project opens',wait(lambda: ready('pair'),90)); both=[ask('app','basics'),ask('pair','basics')]
        for n,a in zip(('first on one project','second on one project'),both): basics(n,answer(a))
        check('each has its own server',len(servers())==2,helpers()); check('both use one folder in ~/.pubjail',set(boxes())==known,boxes()); check('a change in one shows in the other',do('pair','tell').get('got') is True and do('app','told').get('got') is True); do('pair','back'); do('pair','close'); check('closing it stops its server',wait(lambda: len(servers())==1,30),helpers()); basics('the first on one project',do('app','basics'))
        start('many','many.code-workspace'); check('a window with two projects opens',wait(lambda: ready('many'),90)); got=do('many','roots'); print(json.dumps(got)); check('two projects in one window',got.get('got')==[[n,True,['iterable_extensions.dart'],True] for n in names],got); do('many','close'); wait(lambda: len(servers())==1,30)
    do('app','close'); own=lambda: {p:c for p,c in helpers().items() if mode=='jail' or not c.endswith('/stay.dart')}; wait(lambda: not own(),30); check('nothing is left after closing the last window'+('' if mode=='jail' else ', except what the plugin left'),not own(),own())
    if left.startswith('WORKED'): check('the process that the plugin left is '+('gone' if mode=='jail' else 'still there without pubjail'),bool(alive(left.split()[1]))==(mode=='control'))
except Done: pass
finally:
    for sign in (signal.SIGTERM,signal.SIGKILL):
        for p in main(): os.kill(p,sign)
        if wait(lambda: not main(),10): break
    time.sleep(2); rest=running()
    if rest: print('stopped by the test:',json.dumps({p:c[:200] for p,c in rest.items()}))
    for p in rest:
        try: os.kill(p,signal.SIGKILL)
        except ProcessLookupError: pass
print(f'{len(bad)} failed'); sys.exit(bool(bad))
