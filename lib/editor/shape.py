import re,urllib.parse
from access import named
COMMANDS={'dart.edit.codeAction.apply','dart.edit.sortMembers','dart.edit.organizeImports','dart.edit.fixAll','dart.edit.fixAllInWorkspace','dart.edit.fixAllInWorkspace.preview','dart.edit.sendWorkspaceEdit','dart.logAction','refactor.perform','refactor.validate','dart.refactor.add_constructor_name','dart.refactor.convert_all_formal_parameters_to_named','dart.refactor.convert_selected_formal_parameters_to_named','dart.refactor.move_selected_formal_parameters_left','dart.refactor.move_top_level_to_file','dart.refactor.remove_constructor_name'}
NOTHING=object(); LONG=1<<20; WORDS=100000; SHORT=20000; TOP=(1<<31)-1
def flag(v): return v if type(v) is bool else NOTHING
def no(v): return False if type(v) is bool else NOTHING
def num(v): return v if type(v) is int and 0<=v<=TOP else NOTHING
def share(v): return v if type(v) in (int,float) and 0<=v<=1 else NOTHING
def exact(v): return v if type(v) is str and len(v)<=64*LONG else NOTHING
def oneof(*values): return lambda v: v if type(v) in (int,str) and v in values else NOTHING
def every(wanted):
    def whole(v):
        out=pick(v,[wanted]); return out if out is not NOTHING and len(out)==len(v) else NOTHING
    return whole
def like(pattern,limit=300):
    rule=re.compile(pattern); return lambda v: v if type(v) is str and len(v)<=limit and rule.fullmatch(v) else NOTHING
def pick(value,wanted):
    if isinstance(wanted,type): return value if type(value) is wanted else NOTHING
    if callable(wanted): return wanted(value)
    if isinstance(wanted,tuple): return next((v for v in (pick(value,w) for w in wanted) if v is not NOTHING),NOTHING)
    if isinstance(wanted,list): return [v for v in (pick(i,wanted[0]) for i in value) if v is not NOTHING] if isinstance(value,list) else NOTHING
    if not isinstance(value,dict): return NOTHING
    out={}
    for name,w in wanted.items():
        key=name.rstrip('!'); v=pick(value[key],w) if value.get(key) is not None else NOTHING
        if v is not NOTHING: out[key]=v
        elif key!=name: return NOTHING
    return out
CONTROL=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'); URL=r'https://[A-Za-z0-9][A-Za-z0-9.-]{0,250}(?::[0-9]{1,5})?(?:[/?#][A-Za-z0-9/._~?#&=:+,@-]{0,1500})?'
WEB=re.compile(URL); LINK=re.compile(r'\]\((?!'+URL+r'(?: "[A-Za-z0-9 .,_-]{0,200}")?\))')
OPENING=re.compile(r'<(?=[A-Za-z/!?])(?!'+URL+'>)'); RISKY=re.compile(r'(?<![A-Za-z0-9+.-])(command|vscode(?:-[a-z]{1,20}){0,3}|javascript|vbscript|data|file|mailto):(?=\S)',re.I); FENCE=re.compile(r'```([A-Za-z0-9_+-]{0,40})(?:[ \t{][^`]*)?'); LANGUAGE=re.compile('[A-Za-z0-9_+-]{0,40}')
AUTO=re.compile('('+URL+r'(?![^\s()\[\]"\'<>.,;:!?*`]))|(?:https?|ftp|mailto)(?=:)|www(?=\.)|(?<=[A-Za-z0-9._+-])@(?=[A-Za-z0-9])',re.I)
def calmed(text): return AUTO.sub(lambda m:m.group() if m.group(1) else '@ ' if m.group()=='@' else m.group()+' ',text)
def simple(text,limit): return CONTROL.sub('',text[:limit].replace('\r\n','\n').replace('\r','\n'))
def note(v): return calmed(simple(v,SHORT)).replace('](','] (') if type(v) is str else NOTHING
def web(v): return v if type(v) is str and WEB.fullmatch(v) else NOTHING
def code(text,language=''): return '\n\n```'+language+'\n'+simple(text,WORDS).replace('```','` ` `').strip('\n')+'\n```\n\n'
def prose(text):
    text=LINK.sub('] (',text.replace('```','` ` `').replace('~~~','~ ~ ~')).replace('![','! [').replace(']:','] :'); text=RISKY.sub(r'\1 :',text)
    calm=all(l.count('`')%2==0 for l in text.split('\n')) and '``' not in text and '\\`' not in text; out=[]
    for line in text.split('\n'): out.append('`'.join((OPENING.sub('< ',p) if '=' in p else p) if n%2 and calm and '|' not in p else calmed(OPENING.sub('< ',p)) for n,p in enumerate(line.split('`'))))
    return '\n'.join(out)
def words(v):
    if type(v) is not str: return NOTHING
    out=[]; outside=[]; inside=None; language=''
    for line in simple(v,WORDS).split('## Other resources')[0].split('\n'):
        bare=line.strip(' \t')
        if inside is not None:
            if bare=='```': out.append(code('\n'.join(inside),language)); inside=None
            else: inside.append(line)
        elif (m:=FENCE.fullmatch(bare)): out.append(prose('\n'.join(outside))); outside=[]; inside=[]; language=m.group(1)
        else: outside.append(line)
    out.append(prose('\n'.join(outside)) if inside is None else code('\n'.join(inside),language)); return ''.join(out).strip('\n')
def plain(text): return {'kind':'markdown','value':code(text).strip('\n')}
def spoken(v):
    if isinstance(v,dict) and type(v.get('value')) is str:
        if v.get('kind')=='plaintext': return plain(v['value'])
        if v.get('kind')=='markdown': return {'kind':'markdown','value':words(v['value'])}
        if 'kind' not in v: language=v.get('language'); return {'kind':'markdown','value':code(v['value'],language if type(language) is str and LANGUAGE.fullmatch(language) else '').strip('\n')}
    return NOTHING
def contents(v):
    parts=v if isinstance(v,list) else [v]; said=[{'kind':'markdown','value':words(p)} if type(p) is str else spoken(p) for p in parts]; said=[p for p in said if p is not NOTHING]
    if len(said)==1: return said[0]
    return {'kind':'markdown','value':'\n\n---\n\n'.join(p['value'] for p in said)} if said else NOTHING
def documentation(v): return plain(v) if type(v) is str else spoken(v)
GATE=[None,{}]
def gate(access): GATE[:]=[access,{}]
def reached(v):
    if GATE[0] is None or type(v) is not str: return False
    if v not in GATE[1]: GATE[1][v]=GATE[0].reach(v) is not None
    return GATE[1][v]
def place(v): return 'file://'+urllib.parse.quote(named(v)) if reached(v) else NOTHING
def target(v):
    path=named(v)
    return web(v) if not path else 'file://'+urllib.parse.quote(path) if reached(v) and re.fullmatch(r'/[A-Za-z0-9/._+=-]{1,1000}',path) else NOTHING
def unsafe(text): return any(m.group(2) and not re.match(r'[0-9]|\{[0-9]{1,4}[}:|]',m.group(2)) for m in re.finditer(r'(\\.)|\$(?=(.{0,7}))',text,re.S))
KIND=like(r'[A-Za-z][A-Za-z0-9.]*')
YAML=('**/pubspec.yaml','**/analysis_options.yaml','**/lib/{fix_data.yaml,fix_data/**.yaml}')
def known(f):
    if not isinstance(f,dict) or f.get('scheme')!='file' or not set(f)<={'scheme','language','pattern'}: return False
    if 'pattern' in f: return f['pattern'] in YAML and f.get('language','yaml')=='yaml' if isinstance(f['pattern'],str) else False
    return f.get('language')=='dart'
def selector(value):
    kept=[f for f in value if known(f)] if isinstance(value,list) else []
    return kept or NOTHING
def dart(value): return [f for f in value if known(f) and 'pattern' not in f] or NOTHING if isinstance(value,list) else NOTHING
def renamed(value): return ([f for f in value if f in ({'scheme':'file','pattern':{'glob':'**/*.dart','matches':'file'}},{'scheme':'file','pattern':{'glob':'**/','matches':'folder'}})] if isinstance(value,list) else []) or NOTHING
GIVE=(bool,{'documentSelector':selector})
CAPABILITIES={**{n+'Provider':GIVE for n in ('callHierarchy','color','definition','documentFormatting','documentHighlight','documentRangeFormatting','documentSymbol','foldingRange','hover','implementation','inlineValue','references','selectionRange','typeDefinition','typeHierarchy','workspaceSymbol')},
    'codeActionProvider':(bool,{'codeActionKinds':[KIND]}),'codeLensProvider':{'resolveProvider':no},'renameProvider':(bool,{'prepareProvider':bool}),'documentLinkProvider':{'resolveProvider':no},'inlayHintProvider':(bool,{'resolveProvider':no}),
    'completionProvider':{'resolveProvider':bool,'triggerCharacters':[str],'allCommitCharacters':[str],'completionItem':{'labelDetailsSupport':bool}},
    'documentOnTypeFormattingProvider':{'firstTriggerCharacter':str,'moreTriggerCharacter':[str]},'signatureHelpProvider':{'triggerCharacters':[str],'retriggerCharacters':[str]},
    'semanticTokensProvider':{'legend':{'tokenTypes':[str],'tokenModifiers':[str]},'full':(bool,{'delta':bool}),'range':bool,'documentSelector':selector},
    'workspace':{'workspaceFolders':{'supported':bool,'changeNotifications':(bool,str)},'fileOperations':{'willRename':{'filters':renamed}}},
    'experimental':{'updateDiagnosticInformation':{},'textDocument':{'super':{},'augmented':{},'augmentation':{}}}}
def options(provider):
    shape=CAPABILITIES[provider]; return next((w for w in shape if isinstance(w,dict)),{}) if isinstance(shape,tuple) else shape
REGISTER={**{'textDocument/'+n:options(n+'Provider') for n in ('hover','completion','inlayHint','inlineValue','signatureHelp','references','documentHighlight','documentLink','documentSymbol','definition','typeDefinition','implementation','codeAction','codeLens','rename','foldingRange','selectionRange','semanticTokens')},
    'textDocument/documentColor':{},'textDocument/formatting':{},'textDocument/rangeFormatting':{},'textDocument/onTypeFormatting':options('documentOnTypeFormattingProvider'),'textDocument/prepareCallHierarchy':{},'textDocument/prepareTypeHierarchy':{}}
SYNC=('textDocument/didOpen','textDocument/didChange','textDocument/didClose'); FOLLOWED=[{'scheme':'file','language':'dart'},*({'scheme':'file','language':'yaml','pattern':p} for p in YAML)]
def follow(ids): return [{'id':i,'method':m,'registerOptions':{'documentSelector':FOLLOWED,**({'syncKind':2} if m==SYNC[1] else {})}} for m,i in zip(SYNC,ids)]
def registration(r):
    if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not isinstance(r.get('method'),str): return None
    method=r['method']; given=r.get('registerOptions')
    if method=='workspace/didChangeConfiguration':
        if given is not None and (not isinstance(given,dict) or given.get('section','dart')!='dart'): return None
        kept={'section':'dart'}
    elif method=='workspace/willRenameFiles':
        kept=pick(given,{'filters':renamed})
        if kept is NOTHING or not kept: return None
    elif method in REGISTER:
        kept=pick(given,{**REGISTER[method],'documentSelector':dart if method.endswith('ormatting') else selector})
        if kept is NOTHING or 'documentSelector' not in kept: return None
    else: return None
    return {'id':r['id'],'method':method,'registerOptions':kept}
def welcome(result):
    if not isinstance(result,dict) or not isinstance(result.get('capabilities'),dict): return {'capabilities':{}},set()
    given=result['capabilities'].get('executeCommandProvider'); given=given.get('commands') if isinstance(given,dict) else None
    names=[c for c in given if isinstance(c,str) and c in COMMANDS] if isinstance(given,list) else []
    out={'capabilities':{**pick(result['capabilities'],CAPABILITIES),'executeCommandProvider':{'commands':names}}}; about=pick(result.get('serverInfo'),{'name':note,'version':note})
    if about is not NOTHING: out['serverInfo']=about
    return out,set(names)
SPOT={'line!':num,'character!':num}; RANGE={'start!':SPOT,'end!':SPOT}; LOCATION={'uri!':place,'range!':RANGE}
LOCATIONS=([({'targetUri!':place,'targetRange!':RANGE,'targetSelectionRange!':RANGE,'originSelectionRange':RANGE},LOCATION)],LOCATION)
def snippet(shape):
    def checked(v):
        out=pick(v,shape)
        if out is NOTHING or out.get('insertTextFormat')!=2: return out
        texts=[out.get('newText'),out.get('insertText'),out.get('textEditText'),(out.get('textEdit') or {}).get('newText'),out['label'] if 'label' in out and 'insertText' not in out and 'textEdit' not in out else None]
        return NOTHING if any(t is not None and unsafe(t) for t in texts) else out
    return checked
EDIT=snippet({'range!':RANGE,'newText!':exact,'insertTextFormat':oneof(1,2)}); PLAIN={'range!':RANGE,'newText!':exact}
ITEM=snippet({'label!':note,'labelDetails':{'detail':note,'description':note},'kind':num,'tags':[num],'detail':note,'documentation':documentation,'deprecated':flag,'preselect':flag,'sortText':exact,'filterText':exact,'insertText':exact,'insertTextFormat':oneof(1,2),'insertTextMode':oneof(1,2),'textEdit':({'newText!':exact,'insert!':RANGE,'replace!':RANGE},PLAIN),'textEditText':exact,'additionalTextEdits':every(PLAIN),'commitCharacters':[like('.',4)],'data':lambda v:v})
def tree(shape,name):
    def grow(v):
        out=pick(v,shape)
        if out is not NOTHING and isinstance(v.get(name),list): out[name]=[c for c in map(grow,v[name]) if c is not NOTHING]
        return out
    return grow
def widening(v):
    out=[]
    while isinstance(v,dict) and len(out)<1000 and (r:=pick(v.get('range'),RANGE)) is not NOTHING: out.append(r); v=v.get('parent')
    made=None
    for r in reversed(out): made={'range':r,**({'parent':made} if made else {})}
    return made or NOTHING
NODE={'name!':note,'kind!':num,'tags':[num],'detail':note,'uri!':place,'range!':RANGE,'selectionRange!':RANGE,'data':lambda v:v}
DIAGNOSTIC={'range!':RANGE,'severity':oneof(1,2,3,4),'code':(num,note),'codeDescription':{'href!':web},'source':note,'message!':note,'tags':[oneof(1,2)],'relatedInformation':[{'location!':LOCATION,'message!':note}]}
NAME=r'[A-Za-z_$][A-Za-z0-9_$]*'; ELEMENT={'name!':note,'kind!':note,'range':RANGE,'parameters':note,'typeParameters':note,'returnType':note}
OUTLINE=tree({'element!':ELEMENT,'range!':RANGE,'codeRange!':RANGE},'children')
FLUTTER=tree({'kind!':note,'label':note,'className':note,'variableName':note,'attributes':[{'name!':note,'label':note,'valueRange':RANGE}],'dartElement':ELEMENT,'range!':RANGE,'codeRange!':RANGE},'children')
def answers(jump,action): return {
    'textDocument/hover':{'contents!':contents,'range':RANGE},
    'textDocument/completion':({'isIncomplete':flag,'items!':[ITEM],'itemDefaults':{'commitCharacters':[like('.',4)],'editRange':({'insert!':RANGE,'replace!':RANGE},RANGE),'insertTextFormat':oneof(1),'insertTextMode':oneof(1,2),'data':lambda v:v}},[ITEM]),'completionItem/resolve':ITEM,
    **{'textDocument/'+n:LOCATIONS for n in ('definition','typeDefinition','implementation','references')},**{'dart/textDocument/'+n:LOCATIONS for n in ('super','imports','augmented','augmentation')},
    'textDocument/documentHighlight':[{'range!':RANGE,'kind':oneof(1,2,3)}],'textDocument/documentSymbol':[(tree({'name!':note,'detail':note,'kind!':num,'tags':[num],'deprecated':flag,'range!':RANGE,'selectionRange!':RANGE},'children'),{'name!':note,'kind!':num,'tags':[num],'deprecated':flag,'containerName':note,'location!':LOCATION})],
    'workspace/symbol':[{'name!':note,'kind!':num,'tags':[num],'deprecated':flag,'containerName':note,'location!':LOCATION}],
    'textDocument/documentColor':[{'range!':RANGE,'color!':{'red!':share,'green!':share,'blue!':share,'alpha!':share}}],'textDocument/colorPresentation':[{'label!':note,'textEdit':PLAIN,'additionalTextEdits':every(PLAIN)}],
    'textDocument/codeLens':[{'range!':RANGE,'command!':jump}],'textDocument/codeAction':[action],'textDocument/documentLink':[{'range!':RANGE,'target!':target}],
    'textDocument/foldingRange':[{'startLine!':num,'endLine!':num,'startCharacter':num,'endCharacter':num,'kind':oneof('comment','imports','region'),'collapsedText':note}],'textDocument/selectionRange':[widening],
    'textDocument/semanticTokens/full':{'data!':every(num)},'textDocument/semanticTokens/range':{'data!':every(num)},
    'textDocument/signatureHelp':{'signatures!':[{'label!':note,'documentation':documentation,'parameters':every({'label!':(note,every(num)),'documentation':documentation}),'activeParameter':num}],'activeSignature':num,'activeParameter':num},
    'textDocument/inlayHint':[{'position!':SPOT,'label!':(note,every({'value!':note,'tooltip':documentation,'location':LOCATION})),'kind':oneof(1,2),'tooltip':documentation,'paddingLeft':flag,'paddingRight':flag}],
    'textDocument/inlineValue':[({'range!':RANGE,'text!':note},{'range!':RANGE,'variableName!':like(NAME),'caseSensitiveLookup!':flag},{'range!':RANGE,'expression!':like(NAME+r'(\.'+NAME+r'){0,9}')})],
    'textDocument/prepareCallHierarchy':[NODE],'textDocument/prepareTypeHierarchy':[NODE],'typeHierarchy/supertypes':[NODE],'typeHierarchy/subtypes':[NODE],'callHierarchy/incomingCalls':[{'from!':NODE,'fromRanges!':[RANGE]}],'callHierarchy/outgoingCalls':[{'to!':NODE,'fromRanges!':[RANGE]}],
    'textDocument/prepareRename':({'range!':RANGE,'placeholder!':note},{'defaultBehavior!':flag},RANGE),'workspace/executeCommand':{'valid':flag,'message':note}}
FILE={'uri!':place}
MESSAGES={'window/showMessage':{'type!':oneof(1,2,3,4),'message!':note},'window/logMessage':{'type!':oneof(1,2,3,4),'message!':note},'window/showMessageRequest':{'type!':oneof(1,2,3,4),'message!':note,'actions':[{'title!':note}]},
    'window/workDoneProgress/create':{'token!':(num,note)},'$/progress':{'token!':(num,note),'value!':({'kind!':oneof('begin'),'title!':note,'message':note,'percentage':num,'cancellable':flag},{'kind!':oneof('report'),'message':note,'percentage':num,'cancellable':flag},{'kind!':oneof('end'),'message':note})},
    '$/analyzerStatus':{'isAnalyzing!':flag},'textDocument/publishDiagnostics':{**FILE,'version':num,'diagnostics!':[DIAGNOSTIC]},
    'workspace/configuration':{'items!':every({'section!':oneof('dart'),'scopeUri':place})},**{'workspace/'+n+'/refresh':None for n in ('semanticTokens','inlayHint','codeLens','diagnostic')},'client/unregisterCapability':{'unregisterations!':[{'id!':str,'method!':oneof(*REGISTER,*SYNC,'workspace/didChangeConfiguration','workspace/willRenameFiles')}]},
    'dart/textDocument/publishClosingLabels':{**FILE,'labels!':[{'label!':note,'range!':RANGE}]},'dart/textDocument/publishOutline':{**FILE,'outline!':OUTLINE},'dart/textDocument/publishFlutterOutline':{**FILE,'outline!':FLUTTER}}
def settings(value): return {k:v for k,v in value.items() if k in SETTINGS} if isinstance(value,dict) else None
REPLIES={'workspace/configuration':[settings],'workspace/applyEdit':{'applied!':bool},'window/showMessageRequest':{'title!':str}}
SETTINGS={'analysisExcludedFolders','completeFunctionCalls','enableSdkFormatter','enableSnippets','includeDependenciesInWorkspaceSymbols','inlayHints','lineLength','maxCompletionItems','previewCommitCharacters','renameFilesWithClasses','showTodos','updateImportsOnRename','experimentalRefactors','documentation','codeLens','onlyAnalyzeProjectsWithOpenFiles'}
