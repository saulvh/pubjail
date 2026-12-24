import glob,json,os,random,re,subprocess,sys
HERE=os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0,HERE+'/../../lib/editor'); sys.path.insert(0,HERE+'/../../lib')
from shape import contents,documentation,URL
extensions,node=sys.argv[1:3]; script=glob.glob(extensions+'/dart-code.dart-code-*/out/dist/extension.js')[0]; failed=0
def check(name,good,more=''):
    global failed; failed+=not good; print(('ok    ' if good else 'FAIL  ')+name+('' if good else ': '+ascii(more)[:300]),flush=True)
def later(texts): return json.loads(subprocess.run([node,HERE+'/later.js',script],input=json.dumps(texts),capture_output=True,text=True,check=True).stdout)
LIVE=re.compile(r'<[A-Za-z/!?]|!\[|\]\((?!'+URL+r'(?: "[A-Za-z0-9 .,_-]{0,200}")?\)|[^)]*\Z)')
ICON='<i class="material-icons md-36">a</i> &#x2014; '; APPLE="<i class='cupertino-icons md-36'>a</i> &#x2014; "; TAG='<img src=https://x.y/z.png>'
CHANGES={'the cut':('`a ## Other resources`','`a '),'a name in signs':('[:a:]','[a]'),'an icon':(ICON,'![a](file:///material/a.png|width=32,height=32)\n\n'),'an iOS icon':(APPLE,'![a](file:///cupertino/a.png|width=32,height=32)\n\n'),'a note after a line':('a\n {@x}\nb','a\nb'),'a note at the start':('{@x}\nb','b'),'a note after U+2028':('a\u2028{@x}\nb','a\u2028b'),'a note after U+2029':('a\u2029{@x}\nb','a\u2029b'),'a name after a language':('```dart foo','```dart')}
for (name,(given,wanted)),got in zip(CHANGES.items(),later([g for g,_ in CHANGES.values()])): check(f'the Dart extension changes {name}',got==wanted,got)
FORMS={'text':lambda t:contents({'kind':'markdown','value':t}),'plain text':lambda t:contents({'kind':'plaintext','value':t}),'code':lambda t:contents({'language':'dart','value':t}),'parts':lambda t:contents([t,{'language':'dart','value':t},t]),'a completion':documentation}
def bad(texts):
    sent=[(f,t,make(t)['value']) for t in texts for f,make in FORMS.items()]; return [(f,t,o) for (f,t,v),o in zip(sent,later([v for _,_,v in sent])) if LIVE.search(v) or LIVE.search(o)]
HOSTILE={'a line end in code':['`<img '+e+'{@`}\n src=https://x.y/z.png>' for e in ('\u2028','\u2029','\x85','\r','\n')],'a line end in a block':['```\nx'+e+'{@x}\n```\n\n```\n'+TAG+'\n```' for e in ('\u2028','\u2029','\x85','\r','\n')],'a cut in code':['`'+TAG+' ## Other resources`','```\n'+TAG+'\n## Other resources\n```'],'an icon in code':['`'+i+TAG+'`' for i in (ICON,APPLE)],'a name in signs':['[:'+TAG+':]','![:a:](https://x.y/z.png)','<[:img src=x>:]'],'a tag in two pieces':['<'+e+'{@x}'+f+'img src=x>' for e in ('','\n','\u2028','\u2029','\x85','\x00') for f in ('','\n','\u2028','\u2029')]+['<\x00img src=x>','<<https://x.y>img src=x>','!\x00[a](https://x.y/z.png)',']\x00(command:x)'],'a name after a language':['```dart foo'+TAG+'\n```','```dart foo\n'+TAG+'\n```']}
for name,texts in HOSTILE.items(): got=bad(texts); check(f'{name} stays harmless',not got,got[:1])
PIECES=['<','<','>','img src=x>','i','/','!','?','[','](','](https://x.y/z.png)',')','[:',':]',':','{@','{@x}','}','`','```','```dart','~~~','\n','\n','\r','\u2028','\u2029','\x85','\xa0','\ufeff','\x00',' ','foo','## Other resources','## Other ','resources',ICON,APPLE,'</i> &#x2014; ','<https://x.y>','command:x','\\','|','=','&lt;',TAG]
dice=random.Random(1); got=bad([''.join(dice.choice(PIECES) for _ in range(dice.randint(2,14))) for _ in range(60000)]); check('60000 mixed texts stay harmless',not got,got[:1])
print(failed,'failed'); sys.exit(failed>0)
