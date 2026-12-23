// Executed by VS Code's extension test host in a disposable profile.
const vscode = require('vscode');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(check, name) {
  for (let n=0; n<100; n++) {
    if (await check()) return;
    await delay(100);
  }
  throw new Error('Timeout waiting for ' + name);
}
exports.run = async function() {
  const out = path.join(__dirname,'result.json');
  const proof = {editor:vscode.version, trusted:vscode.workspace.isTrusted};
  try {
    assert(proof.trusted);
    const ext = vscode.extensions.getExtension('rootbit-local.rootbit-language');
    assert(ext);
    proof.extension = ext.packageJSON.version;
    const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(path.join(__dirname,'case.root')));
    assert.equal(doc.languageId,'rootbit');
    await vscode.window.showTextDocument(doc);
    await until(()=>ext.isActive,'activation');
    proof.active = ext.isActive;
    const diagnostics = ()=>vscode.languages.getDiagnostics(doc.uri);
    await until(()=>diagnostics().length,'invalid input');
    proof.invalid = diagnostics().length;
    const edit = new vscode.WorkspaceEdit();
    edit.replace(doc.uri,new vscode.Range(doc.positionAt(0),doc.positionAt(doc.getText().length)),
      'program fees\ninput rate:u64\nrequire rate > 0\naccept\n');
    assert(await vscode.workspace.applyEdit(edit));
    await until(()=>diagnostics().length===0,'diagnostic removal');
    proof.corrected = true;
    const run = (cmd,...args)=>vscode.commands.executeCommand('vscode.execute'+cmd+'Provider',doc.uri,...args);
    const position = new vscode.Position(2,9);
    const refs = await run('Reference',position);
    proof.references = refs.length;
    assert(refs.some(r=>r.range.start.line===1) && refs.some(r=>r.range.start.line===2));
    const defs = await run('Definition',position);
    assert(defs.some(r=>r.range.start.line===1));
    proof.definition = true;
    const items = await run('CompletionItem',new vscode.Position(2,8));
    assert(items.items.some(i=>i.label==='rate'));
    proof.completion = true;
    await vscode.commands.executeCommand('workbench.action.revertAndCloseActiveEditor');
    proof.passed = true;
  } catch (e) {
    proof.error = e.message;
    throw e;
  } finally {
    fs.writeFileSync(out,JSON.stringify(proof,null,2));
  }
};
