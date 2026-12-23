# D01 · First project

The local development build adds `rootbit quickstart my-vault`. It creates the same starter files and empty lockfile as `rootbit new`, checks the lock, builds in memory, exercises each starter case with the local simulator and writes build/main.so only after all cases pass. It requires a new destination. If setup fails after creation, inspect the partially created directory before choosing another destination.

## Reproduction

Run these commands from a trusted development export after installing the development wheel in a clean environment.

```sh
rootbit --version
rootbit quickstart my-vault --json
cd my-vault
rootbit doctor
rootbit test
rootbit install units@0.9.0
rootbit deps
rootbit doctor
```

The 4.1.0.dev1 wheel and portable CLI each produced a 456-byte ELF with SHA-256 `c0a64d22b911aaaef4c9701e3e65fb32cdda371bbdbf23573fa79d40e2c29145`. It matched the manual 4.0.0 build with the same project name. The test checked the state value 42. The simulator measures local instructions only. No wallet, network or deployment is involved after installation.

## First-time user study

D01 remains open. No first-time user measurements have been collected. The JSON field command_ms measures the operation after command parsing. It excludes reading, installation and interpreter startup.

Give each first-time participant a clean environment with supported Python and no Rootbit installation. Provide the same short guide and a verified development wheel. Start timing when the participant opens the guide, before environment setup and installation. Stop at the first successful local test with a matching ELF. Measure from the original start across retries. Record assistance, failures and timeouts separately. Repeat with the public installation path when a new build is published.

Use the [blank observation sheet](observations.csv) locally with consent. Do not record identifiers, paths or terminal transcripts. Report the number of attempts, successes strictly below 300 seconds, failures and setup details separately. Automated timings do not count toward the user goal.

The local offline regression suite passed 99/99 tests with Z3 enabled, including the three quickstart tests. Reproduce with `python3 -B -m unittest discover -s tests -v`.
