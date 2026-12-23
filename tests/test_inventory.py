import unittest
from dx.linguist.candidates import inventory


class Inventory(unittest.TestCase):
    def test_duplicates_and_filters(self):
        repos = [dict(full_name=n, private=False, fork=n=='fork/c')
                 for n in ['other/a', 'SrMessiSOL/b', 'fork/c']]
        def get(url):
            if url.startswith('search/'):
                return dict(incomplete_results=False, total_count=3, items=repos)
            self.assertNotIn('fork/c', url)
            return dict(truncated=False, tree=[
                dict(mode='100644', path='a.root', sha='shared'),
                dict(mode='100644', path='b.root', sha=url),
                dict(mode='120000', path='c.root', sha='link'),
                dict(mode='100644', path='a.root.txt', sha='text')])
        result = inventory(get)
        self.assertEqual(result['paths'], 4)
        self.assertEqual(result['distinct_blobs'], 3)
        self.assertEqual(result['external_only_blobs'], 1)

    def test_partial(self):
        with self.assertRaises(ValueError):
            inventory(lambda _: dict(incomplete_results=True))
