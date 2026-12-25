import re
OPEN={'(':')','[':']','{':'}'}
SPACE=re.compile(r'[ \t\r\n]+'); WORD=re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*'); QUOTE=re.compile(r"r?('''|\"\"\"|'|\")"); LINE=re.compile(r'//[^\r\n]*'); EDGE=re.compile(r'/\*|\*/')
NUMBER=re.compile(r'0[xX][0-9a-fA-F_]+|(?:\d[\d_]*(?:\.\d[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d[\d_]*)?')
SIGN=re.compile(r'\.\.\.\?|\.\.\.|\?\?=|\?\?|\?\.\.|\?\.|\.\.|\+\+|--|\+=|-=|\*=|~/=|~/|/=|%=|&&=|&&|\|\|=|\|\||&=|\|=|\^=|==|!=|=>|<<=|<<|<=|[()\[\]{};,.:?!<>=+\-*/%&|^~@#]')
BEFORE_RECORD={'return','await','yield','throw','case','in','else','when','is','as','var','final','const','late','required','covariant','typedef','static','external'}
class Unclear(Exception): pass
def comment(text,at):
    if text.startswith('//',at): return LINE.match(text,at).end()
    level=0
    while level or text.startswith('/*',at):
        m=EDGE.search(text,at)
        if not m: raise Unclear
        at=m.end(); level+=1 if m.group()=='/*' else -1
        if not level: break
    return at
def remark(text): return text.rstrip(' ') if text.startswith('//') and '@dart' in text else SPACE.sub(' ',text).rstrip()
def scan(text,at,out,nested):
    depth=0; noted=None; last=''; gap=False
    while at<len(text):
        if (m:=SPACE.match(text,at)): at=m.end(); gap=True; continue
        if (end:=comment(text,at))>at: out.append(('comment',remark(text[at:end]))); at=end; gap=True; continue
        c=text[at]
        if noted is not None:
            if c=='<': noted+=1
            elif c=='>': noted=noted-1 if noted else None
            elif not noted:
                if c=='(' and gap: out.append(('space',''))
                if c!='.' and last not in ('@','.'): noted=None
        if c=='@': noted=0
        last=c; gap=False
        if (m:=QUOTE.match(text,at)): at=string(text,at,m,out); continue
        if (m:=WORD.match(text,at)): out.append(('word',m.group())); at=m.end(); continue
        if (m:=NUMBER.match(text,at)): out.append(('number',m.group())); at=m.end(); continue
        if nested and text[at]=='}' and not depth: return at
        if not (m:=SIGN.match(text,at)): raise Unclear
        depth+={'{':1,'}':-1}.get(m.group(),0); out.append(('sign',m.group())); at=m.end()
    if nested: raise Unclear
    return at
def string(text,at,m,out):
    quote=m.group(1); raw=m.group()[0]=='r'; start=at; at=m.end()
    while True:
        if at>=len(text): raise Unclear
        if text.startswith(quote,at): at+=len(quote); out.append(('string',text[start:at])); return at
        if len(quote)==1 and text[at] in '\r\n': raise Unclear
        if not raw and text[at]=='\\':
            if at+1>=len(text) or len(quote)==1 and text[at+1] in '\r\n': raise Unclear
            at+=2
        elif not raw and text.startswith('${',at): out.append(('string',text[start:at+2])); start=at=scan(text,at+2,out,True)
        else: at+=1
def tokens(text):
    out=[]; at=0
    if text.startswith('\ufeff'): at=1
    if text.startswith('#!',at): m=re.compile(r'[^\r\n]*').match(text,at); out.append(('script',m.group())); at=m.end()
    try: scan(text,at,out,False)
    except RecursionError: raise Unclear
    return trailing(out)
def trailing(found):
    drop=set(); stack=[]
    real=[i for i,t in enumerate(found) if t[0]!='comment']
    for n,i in enumerate(real):
        kind,value=found[i]
        if kind!='sign': continue
        if value in OPEN: stack.append([value,found[real[n-1]] if n else ('sign',''),0])
        elif value in OPEN.values():
            if not stack or OPEN[stack.pop()[0]]!=value: raise Unclear
        elif value==',':
            if stack: stack[-1][2]+=1
            after=found[real[n+1]] if n+1<len(real) else None
            if after and after[0]=='sign' and after[1] in (')',']','}','>',';'):
                if after[1]==')' and stack and stack[-1][2]==1:
                    kind,before=stack[-1][1]; follows=found[real[n+2]] if n+2<len(real) else None
                    if follows not in (('sign','{'),('word','async'),('word','sync')) and not (kind=='word' and before not in BEFORE_RECORD or before in (')',']','>','!')): continue
                drop.add(i)
    if stack: raise Unclear
    return [t for i,t in enumerate(found) if i not in drop]
def same(a,b):
    try: return tokens(a)==tokens(b)
    except Unclear: return False
def quoted(text,places):
    out=[]; at=0
    for p in sorted(places): out.append(text[at:p]+'\x01'); at=p
    try: tokens(''.join(out)+text[at:]); return True
    except Unclear: return False
DIRECTIVES={'import','export','library','part'}; NAME='[A-Za-z_$][A-Za-z0-9_$]*'; SHOW=re.compile(f'show {NAME}(?:, {NAME})*'); GAP='[ \t\r\n]'; ADDRESS=r"""(?:'[^'"$\\\r\n]*'|"[^'"$\\\r\n]*")"""; NAMES=rf'{GAP}+(show|hide){GAP}+{NAME}(?:{GAP}*,{GAP}*{NAME})*'; PART=re.compile(NAMES)
WHOLE=re.compile(rf'import{GAP}*{ADDRESS}(?:{GAP}*if{GAP}*\([^()]*\){GAP}*{ADDRESS})*(?:{GAP}*deferred)?(?:{GAP}*as{GAP}+{NAME})?((?:{NAMES})*){GAP}*;'); NOTE=re.compile(rf'@{NAME}(?:\.{NAME}){{0,9}}')
IMPORT=re.compile(rf"""[ \t\r\n]{{0,9}}(?:import (?:'[A-Za-z0-9_./:-]+'|"[A-Za-z0-9_./:-]+")(?: deferred)?(?: as {NAME})?(?: (?:show|hide) {NAME}(?:, {NAME})*)*;[ \t\r\n]{{0,9}}){{1,20}}"""); PLACE=re.compile(r"""import ['"]([^'"]+)""")
class Head:
    def __init__(self,text):
        at=1 if text.startswith('\ufeff') else 0; self.text=text; self.shows=set(); self.strings=[]
        if text.startswith('#!',at): at=re.compile(r'[^\r\n]*').match(text,at).end()
        self.spots={at}; noted=False
        try:
            while at<len(text):
                if (end:=self.skip(at))>at:
                    if not noted: self.spots.update(range(at,end+1) if text[at] in ' \t\r\n' else (end,))
                    at=end
                elif (m:=NOTE.match(text,at)): at=self.rest(m.end(),'(',')') if text.startswith('(',m.end()) else m.end(); noted=True
                elif (m:=WORD.match(text,at)) and m.group() in DIRECTIVES: self.shown(at,end:=self.rest(m.end(),'',';')); at=end; noted=False; self.spots.add(at)
                else: break
        except (Unclear,RecursionError): pass
    def skip(self,at): m=SPACE.match(self.text,at); return m.end() if m else comment(self.text,at)
    def shown(self,at,end):
        m=WHOLE.fullmatch(self.text,at,end); at=m.start(1) if m else end
        while m and (n:=PART.match(self.text,at,m.end(1))):
            if SHOW.fullmatch(self.text,n.start(1),n.end()): self.shows.add((n.start(1),n.end()))
            at=n.end()
    def rest(self,at,opening,closing):
        depth=0; text=self.text
        while at<len(text):
            if (end:=self.skip(at))>at: at=end; continue
            if (m:=QUOTE.match(text,at)):
                end=string(text,at,m,[]); inner=text[m.end():end-len(m.group(1))]
                if not opening and len(m.group(1))==1 and '$' not in inner and '\\' not in inner: self.strings.append((m.end(),m.end()+len(inner)))
                at=end; continue
            if (m:=WORD.match(text,at)): at=m.end(); continue
            c=text[at]; at+=1
            if c==opening: depth+=1
            elif c==closing:
                depth-=1
                if depth<=0: return at
            elif not opening and c in '{}@': raise Unclear
        raise Unclear
    def imports(self,edits):
        places=[]; spans=sorted((a,b) for a,b,_ in edits if a<b)
        if any(x[1]>y[0] for x,y in zip(spans,spans[1:])): return None
        for a,b,new in edits:
            if len(new)>2000: return None
            if a==b:
                if a not in self.spots or not IMPORT.fullmatch(new): return None
                places+=PLACE.findall(new)
            elif (a,b) not in self.shows or not SHOW.fullmatch(new) or not set(self.text[a+5:b].split(', '))<=set(new[5:].split(', ')): return None
        return places
NUMBERS=r'\((?:[0-9][0-9A-Fa-fxX_.]*(?:, ?(?=[0-9])|(?=\)))){1,4}\)|\((?:(?:alpha|red|green|blue): [0-9][0-9.]*(?:, (?=[a-z])|(?=\)))){1,4}\)'
CONSTRUCTOR=rf'Color(?:\.from(?:ARGB|RGBO)?)?(?:{NUMBERS})'; COLOR=re.compile(rf'(?:const )?((?:{NAME}\.)?)(?:{CONSTRUCTOR}|(?:Cupertino)?Colors\.{NAME}(?:\.shade[0-9]{{2,3}}|\[[0-9]{{2,3}}\])?)'); MADE=re.compile(rf'(?:const )?((?:{NAME}\.)?){CONSTRUCTOR}')
def color(text,a,b):
    m=COLOR.fullmatch(text[a:b]) if a<b<=a+200 else None; return m and not re.match(r'[\w$.]',text[a-1:a]) and not re.match(r'[\w$]',text[b:b+1]) and m
