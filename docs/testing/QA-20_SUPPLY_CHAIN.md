# QA-20 — Supply-chain assurance and provenance

**Cut:** 2026-12-12  
**Repository/branch:** `Neopram/whetzy` / `integration/whetzy-unified-2026-12-06`  
**Execution mode:** `DEFERRED_UNTIL_FINAL_ACCEPTANCE`  
**Status:** partial static preflight authored; dependency lock, full SBOM, upstream license review and history-aware secret scan remain open.

## 1. What the current repository actually establishes

- `frontend/package-lock.json` is npm lockfile v3. A static read of the branch found 392 entries in its `packages` map (including the root entry); every non-root package entry had version, license, HTTPS resolution and SHA-512 integrity metadata.
- `scripts/check_frontend_security_pins.py` guards seven named npm overrides, the corresponding package-lock entries and root manifest/lock consistency. It does not query vulnerability feeds.
- `backend/requirements.txt` contains exact direct `==` pins, but no transitive dependency lock exists in the repository. Exact direct pins do not freeze the complete resolved Python environment.
- The CI workflow contains dependency installation and audits, but the build toolchain itself is not entirely locked: `pip-audit`, `pytest-cov` and `types-passlib` are installed without exact versions in the current workflow command.
- The new offline provenance preflight reads nested workflow YAML files and rejects external action references that are not full commit SHAs. It also checks a narrow list of recognizable credential formats in tracked text files. It is not a history-aware secret scanner and has not been run.
- A green static metadata preflight would not prove the absence of known vulnerabilities, malicious packages, compromised maintainers, license incompatibility or historical secret exposure.

## 2. Python lock decision

The project should keep `backend/requirements.txt` as the human-reviewed direct-input file during the first lock migration. Generate, review and commit a separate transitive lock; do not hand-author its resolved versions or hashes.

**Candidate resolver:** `pip-tools==7.6.2`, pinned as a lock-generation tool rather than added to the application runtime. Its backtracking resolver can compile a requirements input to a fully pinned requirements file with artifact hashes. This version was the latest release shown by the official pip-tools release/changelog at the 2026-12-12 research cut.

Proposed final-only lock-generation procedure, from `backend/` in a disposable CPython 3.12 Linux environment:

```bash
python -m pip install "pip-tools==7.6.2"
pip-compile --resolver=backtracking --generate-hashes \
  --output-file requirements.lock requirements.txt
```

The generated `requirements.lock` must be committed as resolver output; reviewers must inspect the full diff and verify every resolved package has an exact version and SHA-256 artifact hash. A repeat compile must not silently update the lock during ordinary CI.

The installed environment must then consume the committed lock in hash-checking mode:

```bash
python -m pip install --require-hashes -r requirements.lock
```

This procedure is a planned migration, not an assertion that the lock already exists. Before switching consumers, inventory and update every installation path (CI, E2E, Docker builder/runtime, local setup and deployment). The current Dockerfile uses `backend/requirements.txt` in both builder and runtime stages. Do not change only CI and leave deploy paths resolving a different graph.

The existing direct list mixes application, test and security-tool packages. The lock migration must decide whether to retain one environment lock or split runtime and CI/test inputs. Any split must preserve the exact dependencies required by each consumer and generate a lock for each installed environment. The currently unpinned CI additions must become exact inputs before the CI environment can be described as fully locked.

**Rejected shortcut:** pip's current `pip lock` command is documented as experimental and its generated lock is only guaranteed for the Python version and platform on which it is created. Do not adopt it as the sole cross-environment contract without a separate compatibility decision.

## 3. SBOM generation plan

Produce two separate CycloneDX JSON inventories from the frozen locks and keep them tied to the same candidate commit:

**Frontend, lockfile-only mode:**

```bash
mkdir -p artifacts/sbom
cd frontend
npm sbom --sbom-format=cyclonedx --package-lock-only --sbom-type=application \
  > ../artifacts/sbom/frontend.cdx.json
cd ..
```

npm documents that `npm sbom` can emit CycloneDX and that package-lock-only mode reads the lockfile rather than requiring the installed dependency tree.

**Backend, from the committed Python transitive lock:**

```bash
cyclonedx-py requirements backend/requirements.lock \
  --sv 1.6 --of JSON --output-reproducible \
  -o artifacts/sbom/backend.cdx.json
```

The repository currently pins `cyclonedx-bom==7.6.0` in `backend/requirements.txt`. The command above must be checked against that exact installed CLI at the final gate; do not upgrade the SBOM generator implicitly while generating release evidence.

Both SBOMs must contain generator name/version and timestamp, CycloneDX schema version, unique component references, exact versions, PackageURLs, license evidence and a dependency graph without dangling or missing component nodes. The pair validator compares the third-party component identities against every package resolved by the corresponding lock. License metadata is evidence to review, not a legal conclusion.

The authored validator is `scripts/check_sbom_provenance.py`. It defaults to:
- `frontend/package-lock.json` and `backend/requirements.lock`;
- `artifacts/sbom/frontend.cdx.json` and `artifacts/sbom/backend.cdx.json`.

Without `--require-complete`, missing final artifacts are reported as `INCOMPLETE` so this construction phase does not become a false release gate. At final acceptance, run it with `--require-complete`; it must prove exact lock-to-SBOM inventory equality for npm and PyPI before QA-20-006 can pass.

Do not store secrets, private registry credentials or environment values in the SBOM. Attach artifact SHA-256 digests and the exact source commit to the final evidence bundle; do not embed mutable branch names as provenance.

## 4. License and vulnerability evidence

The npm lock contains license metadata for the inspected packages, but package metadata is not a verified license text or a legal compatibility decision. Python's current direct requirements list likewise does not establish transitive licenses.

Final evidence must include:
- a license inventory for every direct and transitive component in both ecosystems;
- links or archived copies of upstream license evidence, package/version identity, source URL and reviewer disposition;
- explicit handling of `NOASSERTION`, missing, custom, dual and non-SPDX licenses;
- npm and Python vulnerability audit outputs generated from the same locked candidate;
- dated, narrow, Owner-approved exceptions for any finding that remains unresolved. An exception must identify package, advisory, affected range, reachability analysis, mitigation, owner, expiry and re-review date.

Do not use a successful SBOM generation as a substitute for dependency vulnerability scanning. Do not silently add ignores to make audits pass.

A read-only queue exporter, `scripts/export_license_review.py`, converts the CycloneDX license declarations into a deterministic human-review JSON queue. It preserves SPDX identifiers/expressions, license names and URLs, and classifies `NONE`, `NOASSERTION`, custom names and missing declarations as manual-review cases. Every row starts with `decision: PENDING`, no reviewer or review date, and no legal approval. The exporter performs no upstream URL fetch, compatibility conclusion or license grant. CI invokes it in incomplete-tolerant mode and includes `tests/test_license_review_queue.py` in the deferred regression list. QA-20-008 tracks the contract; actual queue generation waits until the real SBOM pair exists.

## 5. History-aware secret scanning

`scripts/check_supply_chain_provenance.py` scans recognizable credential patterns in tracked working-tree text. This is intentionally a small defensive preflight, not a release secret scan.

A dedicated history-aware scan must inspect commit patches reachable from repository refs, not only the current file tree. Gitleaks' Git mode scans patches via `git log -p` and accepts `--log-opts`; the authored invocation uses `--log-opts=--all` after CI fetches complete repository history. Upstream explicitly describes Gitleaks as feature-complete, with future releases limited to security patches, and points future development toward Betterleaks. It is therefore a **provisionally pinned compatibility choice**, not a long-term tool commitment; reassess Gitleaks/Betterleaks before future upgrades rather than silently switching providers.

Pinned release evidence at this cut:
- Version: `8.30.1` (upstream release marked latest on 2026-12-12).
- Linux x64 archive: `gitleaks_8.30.1_linux_x64.tar.gz`.
- URL: `https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz`.
- Published SHA-256: `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`.
- Wrapper: `scripts/check_secret_history.py`. It validates the binary version before invoking `gitleaks git --redact --report-format json --log-opts=--all`.
- CI job: `secret_history` checks out `fetch-depth: 0`, downloads the official Linux x64 archive, verifies its published SHA-256 before extraction, and invokes the wrapper over `$GITHUB_WORKSPACE`.
- Output: Gitleaks writes redacted JSON to stdout; the job does not persist a raw machine-readable report artifact. The wrapper propagates findings and scanner errors as non-zero statuses.

The final secret-scan evidence must identify tool/version, source commit, ref scope, full-history vs selected-range mode, configuration hash, redaction policy, finding fingerprints, allowlist rationale/expiry and scan completion. Secret values must never be copied into issues, artifacts or logs. Any confirmed exposure requires secret revocation/rotation and a repository-history remediation decision; deleting the current file alone is insufficient.

The test fixture uses mocked subprocess calls only. The pinned binary has not been downloaded and the repository history has not been scanned. Gitleaks' upstream repository is marked MIT, but that license metadata is not a legal review of the tool or its distribution.


## 6. Construction artifacts and states

| Artifact | Purpose | Current state |
|---|---|---|
| `scripts/check_supply_chain_provenance.py` | Offline lock/metadata/action-reference/narrow-secret preflight | Authored; NOT_RUN |
| `tests/test_supply_chain_provenance.py` | Synthetic metadata regressions | Authored; NOT_RUN |
| `tests/fixtures/supply_chain/provenance_cases.json` | Positive/negative static provenance inputs | Authored |
| `scripts/check_sbom_provenance.py` | Validate CycloneDX pair and compare each ecosystem to its lock | Authored; NOT_RUN |
| `tests/test_sbom_provenance.py` | SBOM structure, graph and lock-equality regressions | Authored; NOT_RUN |
| `tests/fixtures/supply_chain/cyclonedx_pair_cases.json` | Synthetic CycloneDX npm/PyPI pair | Authored |
| Python transitive lock | Freeze every transitive package and artifact hash | TO_AUTHOR; resolver execution deferred |
| CycloneDX artifacts | Actual repository SBOMs | TO_AUTHOR; generation deferred |
| License inventory/review | Verify all direct/transitive license evidence | TO_AUTHOR / independent legal review |
| `scripts/check_secret_history.py` | Verify pinned scanner version and scan all reachable Git history with redaction | Authored; NOT_RUN |
| `tests/test_secret_history_scan.py` | Synthetic contracts for version pin, checksum, full-history invocation and fail-closed wrapper | Authored; NOT_RUN |
| `tests/fixtures/supply_chain/secret_history_cases.json` | Synthetic scanner metadata and positive/negative version outputs | Authored |
| `scripts/export_license_review.py` | Create a deterministic pending human-review queue from CycloneDX license declarations | Authored; NOT_RUN |
| `tests/test_license_review_queue.py` | Synthetic license evidence classification; verifies that no automatic approval is created | Authored; NOT_RUN |
| History-aware secret scan evidence | Actual repository-history findings and redacted dispositions | TO_AUTHOR; scanner has not been downloaded or executed |

No package resolver, dependency install, SBOM generator, vulnerability audit, license scanner, secret scanner, test, build or workflow was executed while authoring this document.
