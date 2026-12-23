import base64
import unittest
from unittest.mock import patch
from rb import observatory as o

class Observatory(unittest.TestCase):
    def setUp(self):
        self.bin=o.elf(bytes(range(16)))
        def account(state,exe):
            return dict(data=[base64.b64encode(state).decode(),'base64'],owner=o.LOADER,executable=exe)
        self.p=account(bytes([2])+bytes(35),True)
        self.d=account(bytes([3])+bytes(44)+self.bin+bytes(300),False)
        self.key='1'*32

    def test_header(self):
        self.assertEqual(o.normalize(self.bin+bytes(8)),self.bin)
        for malformed in (self.bin[:-1],self.bin+b'x',bytes(140),self.bin[:104]+bytes(8)+self.bin[112:]):
            self.assertIsNone(o.normalize(malformed))

    def test_program(self):
        with patch.object(o,'rpc',side_effect=[dict(value=self.p),dict(context=dict(slot=12),value=[self.p,self.d])]):
            self.assertEqual(o.compare('devnet',self.key,self.bin)['sha256'],o.digest(self.bin))

    def test_changed(self):
        with patch.object(o,'rpc',side_effect=[dict(value=self.p),dict(context=dict(slot=12),value=[self.p,self.d])]):
            with self.assertRaises(ValueError):
                o.compare('devnet',self.key,self.bin[:-1])

    def test_owner(self):
        self.d['owner']='wrong'
        with patch.object(o,'rpc',side_effect=[dict(value=self.p),dict(value=[self.p,self.d])]):
            with self.assertRaises(ValueError):
                o.inspect('devnet',self.key)

    def test_index(self):
        def snap(ids):
            return dict(network='devnet',slot=2,candidates=[dict(program=k,deploySlot=v,sha256='hash') for k,v in ids.items()])
        self.assertEqual(o.changes(snap({'a':1,'b':1}),snap({'a':2,'c':2})),
                         dict(added=['c'],missing=['b'],updated=['a']))

    def test_addresses(self):
        self.assertEqual(o.address(bytes(32)),self.key)
        with self.assertRaises(ValueError):
            o.inspect('devnet','invalid')

    def test_history(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        first=dict(network='devnet',slot=1,candidates=[])
        second=dict(network='devnet',slot=2,candidates=[dict(program=self.key,deploySlot=1,sha256='x')])
        with TemporaryDirectory() as tmp, patch.object(o,'scan',side_effect=[first,second,OSError()]):
            directory=Path(tmp)
            o.index_once('devnet',directory)
            result=o.index_once('devnet',directory)
            self.assertEqual(result['changes']['added'],[self.key])
            self.assertTrue((directory/'history/devnet/1.json').is_file())
            before=(directory/'devnet.json').read_bytes()
            with self.assertRaises(OSError):
                o.index_once('devnet',directory)
            self.assertEqual(before,(directory/'devnet.json').read_bytes())
