importScripts('pyodide.js');
async function start() {
  const py = await loadPyodide({indexURL:new URL('./',self.location.href).href});
  const response = await fetch('compiler.zip');
  if (!response.ok) throw Error('Missing compiler archive');
  py.unpackArchive(await response.arrayBuffer(),'zip');
  py.runPython(`
import json
from rb.play import compile_text

def build_case(source, fixture):
    case = None if fixture is None else json.loads(fixture)
    if fixture is not None and not isinstance(case,dict):
        raise ValueError("Expected a JSON test object")
    return json.dumps(compile_text(source, case))
`);
  return py.globals.get('build_case');
}
const ready = start();
self.onmessage = async ({data:{id,source,fixture}}) => {
  try {
    const compile = await ready;
    self.postMessage({id,result:JSON.parse(compile(source,fixture))});
  } catch (err) { self.postMessage({id,error:String(err)}); }
};
