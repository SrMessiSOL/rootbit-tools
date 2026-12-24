"""Loopback-only Rootbit playground. Compile text in memory, without project imports."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import base64
import json
import pkgutil
from .client import interface, sdk
from .compiler import Compiler
from .ir import encode
from .language import Program
from .profile import analyze

def compile_text(source, case=None):
    if len(source.encode())>16384:raise ValueError('16 KiB playground input limit')
    from pathlib import Path
    from .docgen import markdown
    from .sourcemap import sidecar, location
    metadata = {}
    origins = list(range(1,len(source.splitlines())+1))
    compiler=Compiler(Program(encode(source,metadata,origins)))
    binary,asm=compiler.build()
    abi=interface(compiler.p,metadata)
    result = None
    if case is not None:
        from .dev import simulate
        if not isinstance(case,dict) or 'generate' in case:
            raise ValueError('Enter one concrete JSON case')
        result = simulate(compiler,binary,case,True,256)
        for step in result['steps']:
            step['line']=location(step['section'],origins)
        result['traceLimit']=256
        # Preserve exact u64 values in browsers that use IEEE-754 numbers.
        def safe(value):
            if isinstance(value,dict):
                return {k:safe(v) for k,v in value.items()}
            if isinstance(value,list):
                return [safe(v) for v in value]
            return str(value) if type(value) is int and abs(value)>=2**53 else value
        result = safe(result)
    return dict(docs=markdown(abi),simulation=result,
                sourceMap=sidecar(Path('main.root'),source.encode(),binary,compiler,origins),
                assembly=asm,profile=analyze(compiler),interface=abi,sdk=sdk(abi),
                elf=base64.b64encode(binary).decode())

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,body,kind='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def allowed(self):
        return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def do_GET(self):
        if not self.allowed() or self.path!='/':return self.reply(404,b'{}')
        self.reply(200,pkgutil.get_data('rb','play.html'),'text/html')
    def do_POST(self):
        if (not self.allowed() or self.path not in ('/compile','/simulate') or
            self.headers.get('Origin')!='http://'+self.headers['Host'] or
            self.headers.get_content_type()!='text/plain'):
            return self.reply(403,b'{}')
        try:
            size=int(self.headers.get('Content-Length','-1'))
            if not 0<size<=16384:raise ValueError('Enter 1 to 16384 bytes of source')
            body=self.rfile.read(size).decode()
            if self.path=='/simulate':
                data=json.loads(body)
                case=json.loads(data['fixture'])
                if not isinstance(case,dict):
                    raise ValueError('Expected a JSON test object')
                result=compile_text(data['source'],case)
            else:
                result=compile_text(body)
        except Exception as e:
            return self.reply(400,json.dumps(dict(error=str(e))).encode())
        self.reply(200,json.dumps(result).encode())

def serve():
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        print('Open http://127.0.0.1:'+str(server.server_port),flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
