// Only trusted, local workspace roots. Never follow links into other projects.
const fs = require('node:fs/promises');
const path = require('node:path');

async function snapshot(root) {
  const files = new Map();
  const base = await fs.realpath(root);
  async function regular(file, directory=false) {
    try {
      const stat = await fs.lstat(file);
      if (stat.isSymbolicLink() || (directory ? !stat.isDirectory() :
          !stat.isFile() || stat.size > 65536 || stat.nlink !== 1)) return false;
      return await fs.realpath(file) === file;
    } catch { return false; }
  }
  if (!await regular(path.join(base,'Rootbit.json'))) return files;
  async function add(relative) {
    const file = path.join(base,relative);
    if (!await regular(file)) return;
    const data = await fs.readFile(file);
    if(data.length <= 65536) files.set(path.join(root,relative),new TextDecoder('utf-8',{fatal:true}).decode(data));
  }
  await add('Rootbit.lock');
  let pins = new Set();
  try {
    pins = new Set(Object.values(JSON.parse(files.get(path.join(root,'Rootbit.lock')))));
  } catch { /* The server diagnoses malformed or missing locks. */ }
  async function scan(rel, depth) {
    const dir = path.join(base,rel);
    if (!await regular(dir,true)) return;
    if (depth>12) throw Error('Rootbit source tree exceeds depth 12');
    for (const item of await fs.readdir(dir,{withFileTypes:true})) {
      if (item.isSymbolicLink()) continue;
      const child = path.join(rel,item.name);
      if (item.isDirectory() && rel!=='vendor') await scan(child,depth+1);
      if (!item.isFile() || !item.name.endsWith('.root')) continue;
      if (rel==='vendor' && !pins.has(item.name.slice(0,-5))) continue;
      if (files.size>=512) throw Error('Rootbit project exceeds 512 files');
      await add(child);
    }
  }
  await scan('vendor',0);
  await scan('src',0);
  return files;
}
module.exports = {snapshot};
