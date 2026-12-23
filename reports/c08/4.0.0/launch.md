# Rootbit 4.0.0 distribution review

Local drafts only. Keep the signed source 45335ffe8475a71bb9eb00adc389b2384d6e212f and [bundle digest](bundle.sha256) fixed. The following documentation and workflow are separate review materials outside the bundle.

## Draft A · Release evidence and compiler

Base SrMessiSOL/rootbit-tools 8cd901838207b2b9f94cba523917ac97d9954cfa. Review the entire incoming history, including the compiler and packaging changes. Keep the signed [release inventory](SHA256SUMS), [migration results](migration.json) and [release notes](README.md) together. The local regression report for the frozen compiler covers 95 tests. An additional workflow regression covers the review process.

## Draft B · Manual PyPI publication

Review release/pypi-4.0.0 separately against the same base. Commit d335de2288e110a3afab246d62e57539e1f992c9 changes three lines in publish-pypi.yml. The old workflow remains on the compiler branch. Only the wheel filename, release path and SHA-256 change. Owner, repository, branch, environment, job permissions, dispatch trigger and action revision must stay unchanged. A new base or head requires renewed review.

From the evidence checkout, with both the local bundle and the separate workflow checkout available, run

    python3 -IB tools/review_400.py ../release40/rootbit-4.0.0-local.zip ../pypi400/.github/workflows/publish-pypi.yml

This checks the recorded comparison, archived C07 evidence, release bytes and exact workflow delta offline. The workflow was never dispatched. The check does not verify registry permissions or remote availability.

## Publication order after owner approval

1. Recheck repository heads, all parents, signatures on GitHub, required CI and review findings. Get an owner decision for each integration. Local signatures alone are insufficient.
2. Reconcile the main Rootbit documentation and website with the reviewed tools revision. Link the [C07 comparison](../../c07/public.md) and its underlying evidence separately from C06. Identify rootbit-dev as historical. Keep downloads on the last working version until replacements are verified.
3. Verify the intended editor identity before publishing any VSIX. Retest any changed artifact. After authorization, stage the signed release and compare the downloaded wheel and all other assets to the inventory.
4. Only after the exact v4.0.0 wheel is available on GitHub, review the manual dispatch with the owner. Check PyPI bytes against the same digest, install in a fresh environment, then update download links. Follow the [recovery plan](README.md) on any discrepancy.
5. Record public URLs, versions and downloaded hashes in STATUS.md before closing C07 and C08. Run the roadmap gate again.
