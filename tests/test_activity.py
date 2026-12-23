import base64
from unittest import TestCase,skipUnless
from importlib.util import find_spec
from rb import activity as a
from rb.observatory import address

class Activity(TestCase):
    def test_sample(self):
        def tx(key,err=None,cu=None):
            return dict(meta=dict(logMessages=['Program '+key+' invoke [2]'],err=err,computeUnitsConsumed=cu),
                        transaction=dict(message=dict(accountKeys=[dict(pubkey='payer')])))
        result=a.summarize('A',[None,tx('B'),tx('A',cu=17),tx('A','failed')])
        self.assertEqual(result,dict(invokingTransactions=2,failed=1,distinctFeePayers=1,
                                     metered=1,totalTransactionCU=17,meanTransactionCU=17))
        self.assertIsNone(a.summarize('A',[])['meanTransactionCU'])

    def test_missing_metadata(self):
        report = a.summarize('A',[None,{},dict(meta=None)])
        self.assertEqual(report['invokingTransactions'],0)
        self.assertIsNone(report['meanTransactionCU'])

    def test_statement(self):
        row=dict(compatible=True,network='devnet',program='program',deploySlot=2,sha256='a'*64)
        for signer,url in [(None,'https://github.com/dev/demo'),('a','https://example.com/dev/demo')]:
            with self.assertRaises(ValueError):
                a.statement(row,signer,url,'a'*40)

    @skipUnless(find_spec('cryptography'),'optional cryptography')
    def test_signed_declaration(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        key=Ed25519PrivateKey.generate()
        signer=address(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
        row=dict(compatible=True,network='devnet',program='program',deploySlot=2,sha256='a'*64)
        def msg():
            return a.statement(row,signer,'https://github.com/dev/demo','c'*40)
        sig=base64.b64encode(key.sign(msg()))
        a.verify_signature(msg(),signer,sig)
        row['deploySlot']=3
        with self.assertRaises(ValueError):
            a.verify_signature(msg(),signer,sig)
