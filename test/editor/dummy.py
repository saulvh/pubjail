import json,os,shutil,socket,subprocess
here=os.path.dirname(os.path.abspath(__file__)); tool=os.path.dirname(os.path.dirname(here))+'/bin/pubjail'
def allow(work,name,*paths): subprocess.run([tool,'allow-folder',*paths],cwd=f'{work}/{name}',env={**os.environ,'PUBJAIL_HOME':work+'/pj'},stdout=subprocess.DEVNULL,check=True)
def write(path,text):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    if os.path.exists(path) and open(path).read()==text: return
    with open(path,'w') as f: f.write(text)
MAIN='''import 'package:flutter/material.dart';
import 'package:collection/collection.dart';

Future<void> work() async {
  await Future<void>.value();
  final first = [3, 1].sorted((a, b) => a.compareTo(b)).firstOrNull;
  print( first );
  print(<String>[  'aaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', 'ccccccccccc']);
  int wrong = 'text';
}

class Home extends StatelessWidget {
  const Home({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(body: Text('hello'));
}
'''
def build(work,flutter,form,mode,inject,hosted,names=('app',),more={},hostile=False):
    project=work+'/app'; secret=work+'/secret/token.txt'; planted=work+f'/out/{mode}-{form}.txt'; packages=work+'/pubcache'; dart=flutter+'/bin/cache/dart-sdk/bin/dart'; plugin=work+'/nosy'
    shutil.rmtree(work+'/out',ignore_errors=True)
    for p in (work+'/out',packages): os.makedirs(p,exist_ok=True)
    for p in (project+'/lib/planted.dart',packages+'/planted'):
        if os.path.exists(p): os.remove(p)
    write(secret,'dummy-secret'); shutil.rmtree(work+'/pj/folders',ignore_errors=True); shutil.rmtree(work+'/space',ignore_errors=True)
    for d,_,fs in os.walk(here+'/nosy'):
        for f in fs:
            with open(os.path.join(d,f)) as g: write(os.path.join(plugin,os.path.relpath(d,here+'/nosy'),f),g.read())
    listener=socket.socket(); listener.bind(('127.0.0.1',0)); listener.listen(5); q=json.dumps
    write(plugin+'/lib/places.dart',f'const secret = {q(secret)};\nconst planted = {q(planted)};\nconst project = {q(project)};\nconst packages = {q(packages)};\nconst port = {listener.getsockname()[1]};\nconst dart = {q(dart)};\nconst inject = {q(inject)};\nconst hostile = {q(hostile)};\nconst source = {q(plugin)};\n')
    for f in ('attempt','places'):
        with open(f'{plugin}/lib/{f}.dart') as g: write(f'{plugin}/tools/analyzer_plugin/bin/{f}.dart',g.read())
    if hostile: write(plugin+'/test/nosy_test.dart','void main() {}\n')
    write(plugin+'/lib/options.yaml',f'plugins:\n  nosy:\n    path: {plugin}\n' if form=='new' else 'analyzer:\n  plugins:\n    - nosy\n')
    places={'app':'../','flutter':flutter+'/packages/flutter','sky_engine':flutter+'/bin/cache/pkg/sky_engine','nosy':plugin,**{n:hosted+'/'+v for n,v in (('collection','collection-1.19.1'),('characters','characters-1.4.1'),('meta','meta-1.18.0'),('vector_math','vector_math-2.2.0'),('material_color_utilities','material_color_utilities-0.13.0'))}}
    for name in names:
        d=f'{work}/{name}'
        write(d+'/.env','dummy-env'); write(d+'/.git/config','dummy-git'); write(d+'/.pubjailhide','private\n'); write(d+'/private/plan.txt','dummy-plan')
        if not os.path.exists(d+'/lib/twin'): os.makedirs(d+'/lib',exist_ok=True); os.link(d+'/.env',d+'/lib/twin')
        for f,text in {'main.dart':MAIN,'other.dart':'const int other = 1;\n',**more}.items(): write(f'{d}/lib/{f}',text)
        write(d+'/pubspec.yaml','name: app\nenvironment:\n  sdk: ^3.10.0\ndependencies:\n  flutter:\n    sdk: flutter\n  collection: any\n'); write(d+'/analysis_options.yaml','include: package:nosy/options.yaml\n')
        write(d+'/.dart_tool/package_config.json',json.dumps({'configVersion':2,'packages':[{'name':n,'rootUri':p if n=='app' else 'file://'+p,'packageUri':'lib/','languageVersion':'3.10'} for n,p in places.items()]}))
        allow(work,name,'../nosy')
    return listener,planted
