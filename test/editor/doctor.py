import os,sys
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
sdk=T+'/my "flutter'; put(sdk+'/packages/flutter_tools/x'); put(sdk+'/bin/flutter'); os.chmod(sdk+'/bin/flutter',0o755)
def command(name,where='/',path=sdk+'/bin:/usr/bin:/bin'): return subprocess.run([root+'/bin/pubjail',name],cwd=where,capture_output=True,text=True,env={'HOME':home,'PATH':path,'PUBJAIL_HOME':base,'USER':'me'})
r=command('editor'); shown=json.loads('{'+''.join(l for l in r.stdout.split('\n') if l.startswith('  "'))+'}'); check('the editor command prints settings that work',os.path.isfile(shown.pop('dart.analyzerPath')) and shown=={'dart.flutterSdkPath':sdk,'dart.flutterWidgetPreview':'disabled'})
for name,path in (('without Flutter','/usr/bin:/bin'),('with a launcher',T+'/launcher:/usr/bin:/bin')): put(T+'/launcher/flutter'); os.chmod(T+'/launcher/flutter',0o755); r=command('editor',path=path); check(f'the editor command {name} prints no settings',r.returncode==1 and 'dart.' not in r.stdout and 'flutter' in r.stderr)
own=home+'/code/deep/app'; put(own+'/pubspec.yaml','name: app\n'); up=home+'/code/deep'
def warned(): return [l for l in command('doctor',own).stdout.split('\n') if 'nothing in it runs in pubjail' in l]
check('doctor says nothing about a plain project',warned()==[])
put(up+'/WORKSPACE',''); check('doctor says nothing about WORKSPACE alone',warned()==[])
for name,path in {'.flutter':own+'/.flutter/bin/flutter','vendor/flutter':own+'/vendor/flutter/bin/flutter','the project itself':own+'/bin/flutter','WORKSPACE in a parent folder':up+'/dart/config/ide/flutter.json','.jiri_root in a parent folder':up+'/.jiri_root/x'}.items():
    put(path); got=warned(); check(f'doctor warns about {name}',len(got)==1 and (path in got[0] or os.path.dirname(path) in got[0] or own+'/'+name in got[0])); os.remove(path); shutil.rmtree(own+'/.flutter',ignore_errors=True); shutil.rmtree(own+'/vendor',ignore_errors=True); shutil.rmtree(up+'/.jiri_root',ignore_errors=True)
nested=own+'/packages/a b'; put(nested+'/pubspec.yaml','name: b\n'); put(nested+'/x/bin/flutter'); check('doctor says nothing about a plain nested package',warned()==[])
for n in ('.flutter','vendor/flutter','bin/flutter'): place=nested+'/'+n; put(place if n[0]=='b' else place+'/bin/flutter'); got=warned(); check(f'doctor warns about {n} in a nested package',len(got)==1 and place+' ' in got[0]); shutil.rmtree(nested+'/'+n.split('/')[0])
def named_settings(name='dart.analyzerPath'): return [l for l in command('doctor',own).stdout.split('\n') if f'names {name}' in l]
for name,place in {'the project':own,'a nested package':nested,'a parent folder':up}.items(): put(place+'/.vscode/settings.json','{"[dart]": {"editor.rename.enablePreview": false}}'); got=named_settings('editor.rename.enablePreview'); check(f'doctor names the settings of {name} that turn the rename preview off',len(got)==1 and place+'/.vscode/settings.json' in got[0] and named_settings()==[]); shutil.rmtree(place+'/.vscode')
for n in ('analyzerVmAdditionalArgs','analyzerVmServicePort','env','sdkPath','flutterSdkPath','getDartSdkCommand','getFlutterSdkCommand'): put(own+'/.vscode/settings.json',json.dumps({'dart.'+n:'x'})); check(f'doctor names a project that sets dart.{n}',len(named_settings('dart.'+n))==1)
put(own+'/.vscode/settings.json','{"dart.flutterSdkPathx": 1, "dart.environment": 2, "dart.sdkPaths": 3}'); check('doctor does not mix up similar settings',named_settings('dart.')==[]); shutil.rmtree(own+'/.vscode')
put(own+'/x\n  ok    fake\x1b[2K/.vscode/settings.json','{"dart.sdkPath": "x"}'); got=command('doctor',own).stdout; check('a folder name cannot write lines in doctor','names dart.sdkPath' in got and '\x1b' not in got and not any(l.startswith('  ok    fake') for l in got.split('\n'))); shutil.rmtree(own+'/x\n  ok    fake\x1b[2K')
check('doctor says nothing about it otherwise',named_settings('editor.rename.enablePreview')==[])
for name,place in {'the project':own,'a nested package':nested,'a parent folder':up}.items():
    for how,words in {'plain':'// a\n{"dart.analyzerPath": "x",}','with a coded letter':'{"d\\u0061rt.analyzerPath": "x"}','in wide letters':'\ufeff{"dart.analyzerPath": "x"}'.encode('utf-16-le')}.items():
        put(place+'/.vscode/settings.json','{"dart.lineLength": 80}'); before=named_settings(); open(place+'/.vscode/settings.json','wb').write(words if isinstance(words,bytes) else words.encode()); got=named_settings(); check(f'doctor names the settings of {name} that change the analysis, {how}',before==[] and len(got)==1 and place+'/.vscode/settings.json' in got[0]); shutil.rmtree(place+'/.vscode')
shutil.rmtree(own+'/packages')
def started(): return [l for l in command('doctor',own).stdout.split('\n') if 'starts the programs listed in' in l]
check('doctor says nothing without a list of programs',started()==[])
for name,place in {'the project':own,'a parent folder':up}.items(): put(place+'/.dart_code/autolaunch.json','{}'); got=started(); check(f'doctor names a list of programs in {name}',len(got)==1 and place+'/.dart_code/autolaunch.json' in got[0]); shutil.rmtree(place+'/.dart_code')
deep=own+'/packages/a b/.dart_code'; put(deep+'/autolaunch.json','{}'); os.makedirs(up+'/aside/.dart_code',exist_ok=True); put(up+'/aside/.dart_code/autolaunch.json','{}'); got=started(); check('doctor names a list of programs in a folder below the project, not in one beside it',len(got)==1 and deep+'/autolaunch.json' in got[0]); shutil.rmtree(own+'/packages'); os.symlink(up+'/aside',own+'/aside'); check('doctor does not follow links for it',started()==[]); os.remove(own+'/aside'); shutil.rmtree(up+'/aside')
halted=lambda: 'only the first 20000 folders' in command('doctor',own).stdout; before=halted(); [os.makedirs(f'{own}/many/{i}') for i in range(20001)]; check('doctor stops that search after 20000 folders and says so',not before and halted()); shutil.rmtree(own+'/many')
put(own+'/WORKSPACE',''); put(own+'/dart/config/ide/flutter.json'); check('doctor warns about WORKSPACE in the project',len(warned())==1)
done()
