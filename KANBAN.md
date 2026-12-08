# Project Kanban

<!-- KANBAN:BOARD:START -->

| TODO (0 tasks) | DOING (0 tasks) | BLOCKED (1 task) | REVIEW (0 tasks) | TESTING (1 task) | DONE (4 tasks, 30 days) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| — | — | **[KB-003 · Validate native runtime](#kb-003)**<br>🟠 high · `task` · 5/10 | — | **[KB-006 · Fix CI and deliver portable CLI](#kb-006)**<br>🟠 high · `fix` · 7/10 | **[KB-005 · Implement performance profiles and tuning](#kb-005)**<br>🟠 high · `feature` · 7/10 |
| — | — | — | — | — | **[KB-004 · Simplify and review the project](#kb-004)**<br>🟠 high · `refactor` · 5/10 |
| — | — | — | — | — | **[KB-002 · Document and test the project](#kb-002)**<br>🟠 high · `task` · 5/10 |
| — | — | — | — | — | **[KB-001 · Refactor project architecture](#kb-001)**<br>🟠 high · `refactor` · 6/10 |

<!-- KANBAN:BOARD:END -->

## Cards

<!-- KANBAN:CARDS:START -->

### KB-001

- **Title:** Refactor project architecture
- **Status:** done
- **Type:** refactor
- **Priority:** high
- **Complexity:** 6
- **Finished:** 2026-12-08

#### Description

Separate configuration, model storage, download, server lifetime and inference. Keep the Make workflow and existing model storage contract.

#### Acceptance criteria

- [x] Minimal root entrypoint and focused implementation modules.
- [x] Separate process and model locks with explicit ownership.
- [x] Compatible model storage with validated manifest and integrity checks.
- [x] Offline behavioral checks pass.

#### Attachments

- [Architecture](docs/architecture.md)

### KB-002

- **Title:** Document and test the project
- **Status:** done
- **Type:** task
- **Priority:** high
- **Complexity:** 5
- **Finished:** 2026-12-08

#### Description

Provide project instructions, Markdown documentation, editor and ignore settings, uv lock and offline tests. Configure development checks and a local CI definition.

#### Acceptance criteria

- [x] README and docs describe the implemented commands.
- [x] AGENTS.md, editor rules and ignore rules exist.
- [x] Offline tests pass with Python 3.13.
- [x] Make help and dry run are checked.
- [x] Ruff settings and CI definition exist.

#### Attachments

- [Validation](docs/validation.md)
- [Commands](docs/commands.md)

### KB-003

- **Title:** Validate native runtime
- **Status:** blocked
- **Type:** task
- **Priority:** high
- **Complexity:** 5
- **Blocked from:** todo
- **Blocker:** The verification environment lacks Apple Silicon, the real model weights and a compatible native llama.cpp runtime. Actual device acceptance has not started.
- **Unblock action:** Run the documented native checks on a connected Apple Silicon Mac.

#### Description

Verify the actual model download, native inference, memory pressure and Cline integration on the target machine. Offline CI and formatter verification are tracked separately in KB-006.

#### Acceptance criteria

- [ ] Download and verify actual model files.
- [ ] Run a demo and verify the owned server stops.
- [ ] Observe memory pressure and test Cline separately.
- [ ] Validate MTP, KV cache, memory guard telemetry and actual benchmark selection on Apple Silicon.

#### Attachments

- [Validation](docs/validation.md)

### KB-004

- **Title:** Simplify and review the project
- **Status:** done
- **Type:** refactor
- **Priority:** high
- **Complexity:** 5
- **Finished:** 2026-12-08

#### Description

Remove duplicated defaults and unnecessary HTTP and diagnostic modules. Clarify lock ownership, validate prompts before model loading and review the native configuration boundary.

#### Acceptance criteria

- [x] Centralize defaults and remove redundant implementation modules.
- [x] Reject competing commands without indefinite waiting.
- [x] Exercise a real child process, streaming and redirect rejection in offline tests.
- [x] Update documentation and keep native and formatter checks explicitly blocked in KB-003.
- [x] Deliver only source, configuration, documentation and tests.

#### Attachments

- [Validation](docs/validation.md)

### KB-005

- **Title:** Implement performance profiles and tuning
- **Status:** done
- **Type:** feature
- **Priority:** high
- **Complexity:** 7
- **Finished:** 2026-12-08

#### Description

Define execution profiles in TOML, pass validated native flags, benchmark each profile serially, persist the measured selection, and monitor macOS pressure without changing OS limits. Keep native validation explicitly blocked in KB-003.

#### Acceptance criteria

- [x] Four named profiles and measured auto resolution with fingerprint invalidation.
- [x] Native benchmark metrics, deterministic selection and atomic persistence.
- [x] Memory warning gate and sustained critical pressure guard scoped to the owned process.
- [x] Offline tests for profile resolution, benchmark protocol, selection, persistence and guard behavior.
- [x] Updated documentation and clean source-only ZIP.

#### Attachments

- [Configuration](docs/configuration.md)
- [Operation](docs/operation.md)
- [Validation](docs/validation.md)

### KB-006

- **Title:** Fix CI and deliver portable CLI
- **Status:** testing
- **Type:** fix
- **Priority:** high
- **Complexity:** 7

#### Description

The macOS CI job failed because a running child was no longer recognized as the owned server. Use stable process start time rather than mutable command text, preserve state on inspection errors, and keep the guard safe during transient failures. Standardize on Python 3.15 and one workflow run per push to main. Version this board at the owner's request. The subsequent CI failed on Ruff formatting. Add a portable CLI, Windows locks and process handling, a small model smoke test, and the owner's FastKit README identity.

#### Acceptance criteria

- [x] Remove mutable command text from process identity and add regression tests.
- [x] Keep process state on failed inspection and retry guard inspection safely.
- [x] Use only Python 3.15 in project metadata, development tools and CI.
- [x] Version the board and document one-commit, one-push delivery.
- [x] Apply the known Ruff formatting corrections from the last CI logs.
- [x] Implement small-model downloads and portable command, process and lock handling.
- [x] Add original logo, MIT license, Ko-fi funding and author credit.
- [x] Verify Ruff and the complete offline suite on Python 3.15 on all three CI operating systems (commit 640ccc8, workflow 48081096371).
- [x] Rename the application package to `app` and update imports, tests, subprocess commands, cleanup and documentation.
- [x] Exclude `extras/` from workflow triggers for asset-only pushes and from Ruff discovery.
- [ ] Verify the updated package and workflow on all three CI operating systems.
- [x] Remove redundant CLI commands and Make aliases; consolidate hardware diagnostics and benchmark reporting.
- [x] Pass explicit settings without mutating process environment; add regression tests.
- [x] Correct the Ruff formatting failures from workflow 48085913592 and add regression checks for restart preflight, prompt validation, GGUF publication, stream payloads and benchmark failures.
- [ ] Verify actual small-model inference on Windows and Linux; macOS native validation remains in KB-003.

#### Attachments

- [Validation](docs/validation.md)
- [Validate workflow](.github/workflows/validate.yml)

<!-- KANBAN:CARDS:END -->

## Working agreements

### Scope and flow

- **Scope:** Local Qwen model download, lifecycle, inference, documentation and verification.
- **Start boundary:** First actual entry into doing.
- **Finish boundary:** Accepted outcome and applicable verification recorded before done.
- **Active WIP limit:** 1, an initial single-worker policy.
- **WIP membership:** Started unfinished cards in doing, review and testing, plus started blocked cards. Archived cards never count.
- **Service expectation:** Not established. No measured forecast is available.
- **Time convention:** UTC.
- **Version control:** Versioned at the owner's request. Deliver each task in one commit and one push to main; run Validate once for that push unless all changes are under `extras/`.
- **Updates:** Edit the board and card records together immediately after a change in work.
- **Sensitive data:** None. Do not store secrets, private endpoints, account data or personal details.

### Board rules

- **Layout:** Fixed title and board first, active card records in numeric ID order, agreements, then archive.
- **Next ID:** KB-007. Use the larger of the highest retained ID plus one and this value. Advance it with every new card. Never reuse an ID.
- **Records:** Card records are the source of truth. Maintain the board by direct Markdown edits.
- **Cells:** One linked ID and title per cell, with priority, type and complexity. Empty cells contain `—`.
- **Column counts:** Counts match the number of cards in each column. Use singular for one task. DONE includes the window.
- **Card links:** Use the ID-only heading and lowercase anchor. Never use HTML anchors.
- **Terms:** Use common types, six statuses and four priority values. Canceled and duplicate work are withdrawals.
- **Column order:** All columns except DONE sort by priority, then numeric ID ascending.
- **DONE order:** Finished date descending, then numeric ID descending. Unknown dates go last.
- **Unblock:** Restore the prior status and remove blocked fields.
- **Moves:** Change affected columns and counts only. Shift cells up or down and remove empty final rows except the first.
- **Done window:** 30 calendar days. Archive completed cards on the first edit after their date plus 30 days. Changing the window does not restore archived records.
- **Finished:** Required for done cards. Use actual date or `unknown`.
- **Priority change:** Move the cell within its column except DONE.
- **Reopen:** Remove Finished and Archived, restore to Cards if necessary, record why and move to the correct column.
- **Priority labels:** 🔴 critical, 🟠 high, 🟡 medium, 🟢 low.
- **Archive:** Archived records live only below Archive. Append with Archived date and remove their board cells. Delete only on request.
- **Withdrawal:** Keep last status, add Archived and Closed as (`canceled`, `duplicate` or `replaced`) with the reason. Remove the board cell.
- **Restore:** Only on request. Remove archive fields and return to Cards in ID order. Done cards outside the window remain archived.

## Archive

<!-- KANBAN:ARCHIVE -->
