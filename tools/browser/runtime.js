let engine, sequence = 0, pending;
function abortCompile(message) {
  engine?.terminate();
  engine = null;
  if (pending) {
    clearTimeout(pending.timer);
    pending.reject(Error(message));
    pending = null;
  }
}
window.browserCompile = (source,fixture) => new Promise((resolve,reject)=>{
  if (pending) abortCompile('Replaced by a new build');
  if (!engine) {
    engine = new Worker('worker.js');
    engine.onerror = event => abortCompile(event.message || 'Browser runtime failed');
    engine.onmessage = ({data})=>{
      if (data.id !== pending?.id) return;
      clearTimeout(pending.timer);
      if (data.error) pending.reject(Error(data.error));
      else pending.resolve(data.result);
      pending = null;
    };
  }
  const id = ++sequence;
  pending = {id,resolve,reject,timer:setTimeout(()=>abortCompile('Compiler timed out'),45000)};
  engine.postMessage({id,source,fixture});
});
