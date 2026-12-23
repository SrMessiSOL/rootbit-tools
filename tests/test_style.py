import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from rb import style

class Style(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'demo.root'
            p.write_text('program  demo  \naccept\n')
            self.assertEqual(style.run(['fmt','--check',str(p)]),1)
            self.assertEqual(style.run(['fmt',str(p)]),0)
            self.assertEqual(p.read_text(),'program demo\naccept\n')
            self.assertEqual(style.run(['lint','--json',str(p)]),0)
            self.assertEqual(style.run(['fmt','--check',str(p)]),0)
            link=p.with_name('link.root')
            link.symlink_to(p)
            self.assertEqual(style.run(['fmt',str(link)]),1)
    def test_notes(self):
        self.assertEqual([n[1] for n in style.lint('\taccept  ')],['RB101','RB102'])
        self.assertEqual(style.formatted('  # x   y'),'# x   y\n')
