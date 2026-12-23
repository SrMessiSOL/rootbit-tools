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

## 4.1.0.dev2 · Package and lockfile review

The development CLI groups search, install, add, remove, list, verify and restore under `rootbit pkg`. Existing spellings are supported. The lock remains a 4.0-compatible map of names to content digests. Package changes stage the lock in the same directory before replacing it. Duplicate names in lockfiles and registry indexes fail validation. Use one writer per project. A failed update may leave an unused cached file. The lock does not store registry origins or version ranges.

The optional `--locked` mode for check, build and test verifies every cached dependency under the current project before proceeding. It rejects sources outside that project's src directory. Restore only fills missing entries and requires matching content. Keep copies of local libraries when a registry cannot supply them.

The Linux offline smoke test used both a fresh wheel installation and the standalone CLI. Each ran quickstart, installed units@0.9.0, verified the resulting lock and passed check, build and test with --locked. Both produced identical locks and the same 456-byte ELF as the manual 4.0.0 build.

## Participant kit

Use a fresh copy of the kit per participant. Verify the hashes before handoff. Extract the kit before opening [start.html](start.html) in a browser that supports Web Crypto on local files. The participant chooses their platform and Python version. Pressing Empezar reveals the commands and starts timing. Choose the generated main.so immediately after the first passing test. A valid file stops timing at selection. An invalid file leaves the timer running. This includes the time to choose the file. Record retries and assistance honestly. A facilitator should observe the test output because a hash alone cannot prove that a person followed the instructions. Do not leave prior projects, virtual environments or prebuilt demo files in the study folder.

The guide checks the file locally and exports a CSV only on request. It sends nothing. Keep the original CSV files separate and combine at most one row per first attempt in a copy of observations.csv. Report withdrawals separately if consent permits. A trial on Windows, macOS or Linux requires Python with venv and pip support and the corresponding Python launcher. Browser simulations of the three command variants and automated smoke tests are excluded from user data.

### Evidence for dev2

The two independent offline exports reproduced the same eight build files. [Kit hash](kit.sha256) · [File hashes](kit-files.sha256). A temporary Windows environment with Python 3.13.9 installed the verified wheel offline, created the project, installed units@0.9.0 and passed test --locked. The ELF digest matched Linux. Chrome validated all three guide variants, rejection of an incorrect ELF, and export of both complete and incomplete attempts. No native macOS installation was tested.

The full offline regression passed 104/104 tests with Z3. Run `python3 -B -m unittest discover -s tests -v`. There are zero human attempts on record. D01 remains open.

## Bilingual public beta

The original single-language study archive stays local. The bilingual archive has a [separate digest](beta.sha256). To reproduce it, run `python3 -I reports/d01/pack.py PATH_TO_REVIEWED_WHEEL` with the exact wheel in kit-files.sha256. The archive contains start.html in English, inicio.html in Spanish and one identical compiler wheel. Choose one language and record one attempt. Submitting a result on the website is optional and creates a public GitHub issue only after confirmation on GitHub. Do not attach programs, paths, screenshots, wallets or logs.
