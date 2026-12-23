"""Build the public Observatory sample from metadata only."""
import datetime as dt
import json
from urllib.error import URLError
from urllib.request import urlopen
from urllib.parse import urlencode
from candidates import inventory, fetch


def snapshot():
    now = dt.datetime.now(dt.timezone.utc)
    since = (now - dt.timedelta(days=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
    sample = inventory()
    authors = set()
    capped = []
    for repo, count in sample['repositories'].items():
        if not count:
            continue
        commits = fetch('repos/'+repo+'/commits?'+urlencode(dict(since=since,per_page=100)))
        if len(commits) == 100:
            capped.append(repo)
        authors.update(c['author']['id'] for c in commits if (c.get('author') or {}).get('type') == 'User')
    downloads = None
    try:
        with urlopen('https://pypistats.org/api/packages/rootbit-solana/recent', timeout=15) as response:
            value = json.load(response)['data']['last_month']
            if type(value) is int and value >= 0:
                downloads = value
    except (URLError, ValueError, KeyError, TypeError, TimeoutError):
        pass
    return dict(sample,date=now.date().isoformat(), since=since, active_authors=len(authors),
                capped=capped, pypi_last_month=downloads)


if __name__ == '__main__':
    print(json.dumps(snapshot(),indent=2,sort_keys=True))
