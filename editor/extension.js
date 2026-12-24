const vscode = require('vscode');
const { spawn } = require('node:child_process');

exports.activate = function (ctx) {
  if (!vscode.workspace.isTrusted) return;
  const exe = vscode.workspace.getConfiguration('rootbit').get('compiler', 'rootbit');
  const child = spawn(exe, ['lsp'], {shell:false, stdio:['pipe','pipe','ignore']});
  const collection = vscode.languages.createDiagnosticCollection('rootbit');
  const pending = new Map(), timers = new Map(), docs = new Map();
  let buffer = Buffer.alloc(0), id = 0, stopped = false;

  function stop(err) {
    if (stopped) return;
    stopped = true;
    child.kill();
    for (const resolve of pending.values()) resolve([]);
    for (const timer of timers.values()) clearTimeout(timer);
    pending.clear();
    collection.clear();
    if (err) vscode.window.showWarningMessage('Rootbit LSP stopped: ' + err.message);
  }
  function send(method, params, id) {
    if (stopped) return;
    const body = JSON.stringify({jsonrpc:'2.0',id,method,params});
    child.stdin.write('Content-Length: ' + Buffer.byteLength(body) + '\r\n\r\n' + body);
  }
  function receive(msg) {
    if (pending.has(msg.id)) {
      pending.get(msg.id)(msg.result || []);
      pending.delete(msg.id);
    }
    if (msg.method !== 'textDocument/publishDiagnostics') return;
    const {uri, version, diagnostics} = msg.params;
    const doc = docs.get(uri);
    if (!doc || doc.version !== version) return;
    collection.set(doc.uri, diagnostics.map(d => {
      const range = doc.lineAt(Math.min(doc.lineCount-1, d.range.start.line)).range;
      return new vscode.Diagnostic(range, d.message, vscode.DiagnosticSeverity.Error);
    }));
  }
  child.on('error', stop);
  child.stdin.on('error', stop);
  child.on('close', () => stop(new Error('Check the configured rootbit executable.')));
  child.stdout.on('data', data => {
    buffer = Buffer.concat([buffer,data]);
    try {
      while (true) {
        const i = buffer.indexOf('\r\n\r\n');
        if (i < 0) break;
        const size = Number(buffer.toString('ascii',0,i).match(/Content-Length:\s*(\d+)/i)[1]);
        if (buffer.length < i+4+size) break;
        receive(JSON.parse(buffer.toString('utf8',i+4,i+4+size)));
        buffer = buffer.subarray(i+4+size);
      }
    } catch (e) { stop(e); }
  });
  async function navigate(method,doc,position,extra={}) {
    const uri=doc.uri.toString();
    if (timers.has(uri)) sync(doc);
    if (stopped || !docs.has(uri)) return [];
    const version=doc.version;
    const items=await new Promise(resolve=>{
      pending.set(++id,resolve);
      send(method,{textDocument:{uri},position,...extra},id);
    });
    return doc.version===version ? items : [];
  }
  function location(doc,item) {
    const {start,end}=item.range;
    return new vscode.Location(item.uri ? vscode.Uri.parse(item.uri) : doc.uri,new vscode.Range(start.line,start.character,end.line,end.character));
  }
  function close(doc) {
    const uri = doc.uri.toString();
    clearTimeout(timers.get(uri));
    timers.delete(uri);
    if (docs.delete(uri)) send('textDocument/didClose',{textDocument:{uri}});
    collection.delete(doc.uri);
  }
  function supported(doc) {
    return doc.languageId === 'rootbit' ||
      (doc.uri.scheme === 'file' && doc.uri.path.endsWith('/Rootbit.lock'));
  }
  function sync(doc) {
    if (stopped || !supported(doc) || doc.isClosed) return;
    const uri = doc.uri.toString();
    clearTimeout(timers.get(uri));
    timers.delete(uri);
    const text = doc.getText();
    if (text.length > 65536) { close(doc); return; }
    const textDocument = {uri, version:doc.version};
    if (docs.has(uri)) send('textDocument/didChange',{textDocument,contentChanges:[{text}]});
    else send('textDocument/didOpen',{textDocument:{...textDocument,languageId:'rootbit',text}});
    docs.set(uri,doc);
  }
  send('initialize',{processId:process.pid,capabilities:{},rootUri:null},0);
  send('initialized',{});
  ctx.subscriptions.push({dispose:()=>stop()}, collection,
    vscode.workspace.onDidOpenTextDocument(sync),
    vscode.workspace.onDidChangeTextDocument(({document:doc})=>{
      if (!supported(doc) || !doc.isDirty && !docs.has(doc.uri.toString())) return;
      const uri = doc.uri.toString();
      clearTimeout(timers.get(uri));
      timers.set(uri,setTimeout(()=>sync(doc),220));
    }),
    vscode.workspace.onDidCloseTextDocument(close),
    vscode.languages.registerHoverProvider('rootbit',{
      async provideHover(doc,position) {
        const hover=await navigate('textDocument/hover',doc,position);
        if (hover?.contents?.value) return new vscode.Hover(
          new vscode.MarkdownString().appendText(hover.contents.value));
      }
    }),
    vscode.languages.registerReferenceProvider('rootbit',{
      async provideReferences(doc,position,context) {
        const refs=await navigate('textDocument/references',doc,position,{context});
        return refs.map(item=>location(doc,item));
      }
    }),
    vscode.languages.registerDocumentFormattingEditProvider('rootbit',{
      async provideDocumentFormattingEdits(doc) {
        const edits=await navigate('textDocument/formatting',doc);
        return edits.map(edit=>vscode.TextEdit.replace(location(doc,edit).range,edit.newText));
      }
    }),
    vscode.languages.registerRenameProvider('rootbit',{
      async provideRenameEdits(doc,position,newName) {
        const result=await navigate('textDocument/rename',doc,position,{newName});
        const edits=result.changes?.[doc.uri.toString()];
        if (!edits) throw new Error('No unambiguous local rename available.');
        const changes=new vscode.WorkspaceEdit();
        for (const edit of edits) changes.replace(doc.uri,location(doc,edit).range,edit.newText);
        return changes;
      }
    }),
    vscode.languages.registerDefinitionProvider('rootbit',{
      async provideDefinition(doc,position) {
        return (await navigate('textDocument/definition',doc,position)).map(item=>location(doc,item));
      }
    }),
    vscode.languages.registerDocumentSymbolProvider('rootbit',{
      async provideDocumentSymbols(doc) {
        return (await navigate('textDocument/documentSymbol',doc)).map(item=>
          new vscode.SymbolInformation(item.name,vscode.SymbolKind.Variable,'',location(doc,item.location)));
      }
    }),
    vscode.languages.registerCompletionItemProvider('rootbit',{
      async provideCompletionItems(doc, position) {
        const uri = doc.uri.toString();
        if (timers.has(uri)) sync(doc);
        if (stopped || !docs.has(uri)) return [];
        const version = doc.version;
        const request = ++id;
        const items = await new Promise(resolve=>{
          pending.set(request,resolve);
          send('textDocument/completion',{textDocument:{uri},position},request);
        });
        return version === doc.version ? items.map(i=>{
          const item = new vscode.CompletionItem(i.label);
          item.detail = i.detail;
          return item;
        }) : [];
      }
    }, '.', ':'));
  const {snapshot} = require('./indexer');
  let revision=0, refreshTimer;
  let disk=new Map();
  async function refresh() {
    const ticket=++revision;
    const next=new Map();
    for (const folder of vscode.workspace.workspaceFolders || []) {
      if (folder.uri.scheme!=='file') continue;
      try {
        for (const [file,text] of await snapshot(folder.uri.fsPath)) {
          next.set(vscode.Uri.file(file).toString(),text);
        }
      } catch (e) { vscode.window.showWarningMessage('Rootbit index: '+e.message); }
    }
    if (ticket!==revision || stopped) return;
    for (const uri of disk.keys()) {
      if (!next.has(uri)) send('rootbit/index',{uri});
    }
    for (const [uri,text] of next) {
      if (disk.get(uri)!==text) send('rootbit/index',{uri,text});
    }
    disk=next;
    send('rootbit/refresh',{});
  }
  function schedule() {
    ++revision;
    clearTimeout(refreshTimer);
    refreshTimer=setTimeout(refresh,180);
  }
  const watcher=vscode.workspace.createFileSystemWatcher('**/{Rootbit.json,Rootbit.lock,*.root}');
  ctx.subscriptions.push(watcher,watcher.onDidCreate(schedule),watcher.onDidChange(schedule),
    watcher.onDidDelete(schedule),vscode.workspace.onDidChangeWorkspaceFolders(schedule),
    {dispose:()=>clearTimeout(refreshTimer)});
  refresh();
  vscode.workspace.textDocuments.forEach(sync);
};
