# Publishing Rootbit DX

## PyPI

Configure a pending trusted publisher at https://pypi.org/manage/account/publishing/
using project `rootbit-solana`, owner `SrMessiSOL`, repository `rootbit-tools`,
workflow `publish-pypi.yml` and environment `pypi`. Restrict that environment to
main. After review and integration, the owner can run the workflow manually on main.
It checks the exact wheel from the signed DX release before uploading. No PyPI
password or API key is required. Check the PyPI file digest against SHA256SUMS.

## VS Code Marketplace

Use https://marketplace.visualstudio.com/manage to confirm the publisher ID.
The GitHub preview uses rootbit-local. Never upload a preview under an unconfirmed ID.
From the repository root run the following with the actual publisher ID.

```sh
python3 -ISB tools/marketplace.py PUBLISHER_ID
```

Review the resulting staging directory under dist. In a separate clean build
environment with a reviewed installation of Microsoft vsce, run
`vsce package --no-dependencies` from that directory. Inspect the archive,
test it in a disposable VS Code profile with a trusted example, then upload
the VSIX manually in Marketplace. Do not commit publisher credentials.
