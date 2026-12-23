"""Public metadata only. Never download blobs or execute repository contents."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen


def fetch(path):
    with urlopen('https://api.github.com/' + path, timeout=25) as response:
        return json.load(response)


def inventory(get=fetch):
    query = 'rootbit solana in:readme is:public fork:false'
    data = get('search/repositories?' + urlencode(dict(q=query, per_page=100)))
    if data['incomplete_results'] or data['total_count'] != len(data['items']):
        raise ValueError('Incomplete repository search. Paginate before reporting.')
    own, other = set(), set()
    counts = {}
    for repo in data['items']:
        if repo['private'] or repo['fork']:
            continue
        name = repo['full_name']
        tree = get('repos/' + name + '/git/trees/HEAD?recursive=1')
        if tree['truncated']:
            raise ValueError('Incomplete tree for ' + name)
        blobs = [entry['sha'] for entry in tree['tree']
                 if entry['mode'] in ('100644', '100755') and entry['path'].endswith('.root')]
        counts[name] = len(blobs)
        target = own if name.split('/')[0].lower() == 'srmessisol' else other
        target.update(blobs)
    return dict(query=query, repositories=counts, paths=sum(counts.values()),
                distinct_blobs=len(own | other), external_only_blobs=len(other - own))


if __name__ == '__main__':
    print(json.dumps(inventory(), indent=2, sort_keys=True))
