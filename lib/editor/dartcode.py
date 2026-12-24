import re
OPEN={'(':')','[':']','{':'}'}
SPACE=re.compile(r'[ \t\r\n]+'); WORD=re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*'); QUOTE=re.compile(r"r?('''|\"\"\"|'|\")"); LINE=re.compile(r'//[^\r\n]*')
NUMBER=re.compile(r'0[xX][0-9a-fA-F_]+|(?:\d[\d_]*(?:\.\d[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d[\d_]*)?')
SIGN=re.compile(r'\.\.\.\?|\.\.\.|\?\?=|\?\?|\?\.\.|\?\.|\.\.|\+\+|--|\+=|-=|\*=|~/=|~/|/=|%=|&&=|&&|\|\|=|\|\||&=|\|=|\^=|==|!=|=>|<<=|<<|<=|[()\[\]{};,.:?!<>=+\-*/%&|^~@#]')
BEFORE_RECORD={'return','await','yield','throw','case','in','else','when','is','as','var','final','const','late','required','covariant','typedef','static','external'}
class Unclear(Exception): pass
def scan(text,at,out,nested):
    depth=0
    while at<len(text):
        if (m:=SPACE.match(text,at)): at=m.end(); continue
        if text.startswith('//',at): m=LINE.match(text,at); out.append(('comment',' '.join(m.group().split()))); at=m.end(); continue
        if text.startswith('/*',at):
            start=at; level=0
            while True:
                m=re.compile(r'/\*|\*/').search(text,at)
                if not m: raise Unclear
                at=m.end(); level+=1 if m.group()=='/*' else -1
                if not level: break
            out.append(('comment',' '.join(text[start:at].split()))); continue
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
GAP=r'[ \t\r\n]|//[^\r\n]*|/\*(?:(?!\*/|/\*).)*\*/'; TEXT=r"""(?:'[^'\r\n\\$]*'|"[^"\r\n\\$]*")"""; NAME='[A-Za-z_$][A-Za-z0-9_$]*'
HEAD=re.compile(rf'({GAP})|(?:@[A-Za-z_$][A-Za-z0-9_$.]*(?:\([^()]*\))?(?:{GAP})*)*(?:import|export|library|part)\b(?:{TEXT}|[^;\'"{{}}])*;',re.S)
IMPORT=re.compile(rf"""[ \t\r\n]{{0,9}}(?:import (?:'(?:dart:|package:)?[A-Za-z0-9_./-]+'|"(?:dart:|package:)?[A-Za-z0-9_./-]+")(?: deferred)?(?: as {NAME})?(?: (?:show|hide) {NAME}(?:, {NAME})*)*;[ \t\r\n]{{0,9}}){{1,20}}""")
def head(text):
    at=1 if text.startswith('\ufeff') else 0
    if text.startswith('#!',at): at=re.compile(r'[^\r\n]*').match(text,at).end()
    spots={at}
    while (m:=HEAD.match(text,at)): at=m.end(); spots.add(at)
    return spots
SHOW=re.compile(f'show {NAME}(?:, {NAME})*')
def imports(text,spots,edits):
    def fits(a,b,new):
        if len(new)>2000: return False
        if a==b: return a in spots and bool(IMPORT.fullmatch(new))
        old=text[a:b]; return a<b<=max(spots) and bool(SHOW.fullmatch(old) and SHOW.fullmatch(new)) and set(old[5:].split(', '))<=set(new[5:].split(', '))
    return all(fits(*e) for e in edits)
