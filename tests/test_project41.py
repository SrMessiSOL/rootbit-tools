import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rb import lsp, project
from rb.play import compile_text

MAIN = 'file:///p/src/main.root'
LOCK = 'file:///p/Rootbit.lock'
BODY = 'fn twice(x) = x * 2\n'
HASH = hashlib.sha256(BODY.encode()).hexdigest()
VENDOR = 'file:///p/vendor/'+HASH+'.root'
TEXT = ('program sample\nuse arithmetic as math\ninput amount:u64\n'
        'account state signer mut owned value:u64\nstate.value = math::twice(amount)\naccept')
POS = dict(line=4,character=22)


class Project41(unittest.TestCase):
    def setUp(self):
        self.docs = {MAIN:TEXT,LOCK:json.dumps(dict(arithmetic=HASH)),VENDOR:BODY}

    def test_pins(self):
        self.assertEqual(lsp.project_issues(MAIN,self.docs),[])
        for invalid in (BODY+' ', '', 'accept'):
            self.docs[VENDOR]=invalid
            self.assertTrue(lsp.project_issues(MAIN,self.docs))
            self.assertFalse(lsp.jump(TEXT,MAIN,POS,self.docs))
        self.docs[VENDOR]=BODY
        self.docs[LOCK]='{"arithmetic":0,"arithmetic":1}'
        self.assertTrue(lsp.project_issues(MAIN,self.docs))
        self.assertFalse(lsp.jump(TEXT,MAIN,POS,self.docs))

    def test_references(self):
        self.docs['file:///p/src/two.root']=TEXT.replace('math','other')+'\n# other::twice'
        self.docs['file:///q/src/main.root']=TEXT
        self.assertEqual(lsp.jump(TEXT,MAIN,POS,self.docs)[0]['uri'],VENDOR)
        refs=lsp.project_refs(MAIN,POS,self.docs,True)
        self.assertEqual([r['uri'] for r in refs],[VENDOR,MAIN,'file:///p/src/two.root'])
        self.assertEqual(lsp.project_refs(VENDOR,dict(line=0,character=4),self.docs),refs[1:])

    def test_live(self):
        packets=io.BytesIO()
        def send(method,params,**extra):
            body=json.dumps(dict(method='textDocument/'+method,params=params,**extra)).encode()
            packets.write(f'Content-Length: {len(body)}\r\n\r\n'.encode()+body)
        for uri,text in self.docs.items():
            send('didOpen',dict(textDocument=dict(uri=uri,text=text,version=1)))
        query=dict(textDocument=dict(uri=MAIN),position=POS)
        send('completion',query,id=1)
        send('hover',query,id=2)
        send('didChange',dict(textDocument=dict(uri=VENDOR,version=2),contentChanges=[dict(text=BODY+' ')]))
        send('definition',query,id=3)
        packets.seek(0)
        out=io.BytesIO()
        lsp.serve(packets,out)
        out.seek(0)
        results={}
        reports=[]
        while header:=out.readline():
            out.readline()
            msg=json.loads(out.read(int(header.split(b':')[1])))
            if 'id' in msg:
                results[msg['id']]=msg['result']
            elif msg['params']['uri']==MAIN:
                reports.append(msg['params']['diagnostics'])
        self.assertEqual(results[1],[dict(label='twice',detail=BODY.strip())])
        self.assertEqual(results[2]['contents']['value'],BODY.strip())
        self.assertEqual(results[3],[])
        self.assertFalse(reports[-2])
        self.assertTrue(reports[-1])

    def test_docs(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'demo'
            project.create(base)
            lib=Path(d)/'arithmetic.root'
            lib.write_text(BODY)
            project.change(base,source=lib)
            (base/'src/main.root').write_text(TEXT)
            cli=Path(__file__).resolve().parents[1]/'rootbit.py'
            subprocess.run([sys.executable,'-B',cli,'build','--locked','--emit','md'],
                           cwd=base,check=True,stdout=subprocess.PIPE)
            docs=(base/'build/main.md').read_text()
            self.assertIn('signature required',docs)
            self.assertIn('`amount`',docs)
            self.assertEqual(docs,compile_text(project.source(base/'src/main.root'))['docs'])

    def test_play(self):
        text=TEXT.replace('use arithmetic as math',BODY.strip()).replace('math::','')
        case=dict(inputs=dict(amount=5),accounts=dict(state=dict(value=0)),expect={'state.value':10})
        result=compile_text(text,case)
        self.assertEqual(result['simulation']['state'],case['expect'])
        self.assertIn(5,[s['line'] for s in result['simulation']['steps']])
        self.assertTrue(result['sourceMap']['ranges'])
        with self.assertRaisesRegex(ValueError,'wrong state'):
            compile_text(text,dict(case,expect={'state.value':11}))

    def test_disk_overlay(self):
        packets=io.BytesIO()
        def send(method,params,**extra):
            body=json.dumps(dict(method=method,params=params,**extra)).encode()
            packets.write(f'Content-Length: {len(body)}\r\n\r\n'.encode()+body)
        for uri,text in self.docs.items():
            send('rootbit/index',dict(uri=uri,text=text))
        send('rootbit/index',dict(uri='file:///p/src/nested/b.root',text=TEXT))
        query=dict(textDocument=dict(uri=MAIN),position=POS)
        send('textDocument/references',query,id=1)
        send('textDocument/didOpen',dict(textDocument=dict(uri=VENDOR,text='unfinished',version=1)))
        send('rootbit/index',dict(uri=VENDOR,text=BODY))
        send('textDocument/definition',query,id=2)
        send('textDocument/didClose',dict(textDocument=dict(uri=VENDOR)))
        send('textDocument/definition',query,id=3)
        send('rootbit/index',dict(uri=VENDOR))
        send('textDocument/definition',query,id=4)
        packets.seek(0)
        out=io.BytesIO()
        lsp.serve(packets,out)
        out.seek(0)
        results={}
        while header:=out.readline():
            out.readline()
            msg=json.loads(out.read(int(header.split(b':')[1])))
            if 'id' in msg:
                results[msg['id']]=msg['result']
        self.assertEqual(len(results[1]),2)
        self.assertFalse(results[2])
        self.assertEqual(results[3][0]['uri'],VENDOR)
        self.assertFalse(results[4])
