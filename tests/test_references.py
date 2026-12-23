import io
import unittest
from rb.lsp import definition, references, serve

SOURCE = ('account a mut owned fee:u64\naccount b mut owned fee:u64\n'
          'a.fee = b.fee # a.fee\n"😀# a.fee" a.fee\na.fee2 = 0')


class Navigation(unittest.TestCase):
    def hits(self, line, col, include=False, text=SOURCE):
        refs = references(text, 'file:///x.root', dict(line=line, character=col), include)
        return [(r['range']['start']['line'], r['range']['start']['character']) for r in refs]

    def test_fields(self):
        self.assertEqual(self.hits(0, 21), [(2, 2), (3, 14)])
        self.assertEqual(self.hits(2, 11, True), [(1, 20), (2, 10)])
        self.assertEqual(self.hits(2, 0), [(2, 0), (3, 12), (4, 0)])

    def test_ignored(self):
        for pos in [(2, 19), (3, 6), (4, 3), (20, 3)]:
            self.assertEqual(self.hits(*pos), [])
        self.assertEqual(self.hits(0, 1, True, 'x\nlet x = 0\nlet x = 1'), [])

    def test_definition(self):
        found = definition(SOURCE, 'u', dict(line=3, character=14))
        self.assertEqual(found[0]['range']['start'], dict(line=0, character=20))

    def test_stdio(self):
        import json
        def packet(**message):
            body = json.dumps(message).encode()
            return f'Content-Length: {len(body)}\r\n\r\n'.encode() + body
        doc = dict(uri='file:///example.root')
        query = dict(textDocument=doc, position=dict(line=1, character=7),
                     context=dict(includeDeclaration=True))
        messages = [packet(id=1, method='initialize'),
                    packet(method='textDocument/didOpen', params=dict(
                        textDocument=dict(doc, text='program fees\ninput rate:u64\naccept'))),
                    packet(id=2, method='textDocument/references', params=query),
                    packet(method='textDocument/didClose', params=dict(textDocument=doc)),
                    packet(id=3, method='textDocument/references', params=query)]
        out = io.BytesIO()
        serve(io.BytesIO(b''.join(messages)), out)
        out.seek(0)
        def read():
            size = int(out.readline().split(b':')[1])
            out.readline()
            return json.loads(out.read(size))
        self.assertTrue(read()['result']['capabilities']['referencesProvider'])
        read()
        self.assertEqual(len(read()['result']), 1)
        read()
        self.assertEqual(read()['result'], [])
