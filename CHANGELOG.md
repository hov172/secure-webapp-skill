# Changelog

All notable changes to this skill. Versions follow the `VERSION` file, which
must match `package.json`.

## 1.4.30

### Fixed

- **References** (`auth-and-sessions.md`, `tokens-and-oauth.md`,
  `authorization.md`): a cross-model review (Codex, `gpt-6.2-astra`) of the
  1.4.22 to 1.4.29 guidance found 34 problems, and a second pass over the fixes
  found 12 more. All were checked against the primary specs where available
  and corrected:
  - SAML: replay window follows the bearer `SubjectConfirmationData`
    `NotOnOrAfter`; the Redirect binding can't carry the SSO Response; bearer
    `NotBefore` must be absent; every `AudienceRestriction` must admit the SP;
    the expected IdP is bound to the key and issuer; `InResponseTo` rules for
    solicited and unsolicited responses; safe XML parsing; use a maintained
    library.
  - OAuth/OIDC: mix-up defense bound to the browser transaction, RFC 8414
    metadata issuer rule, back-channel logout token verification and the ASVS
    L2 `typ` requirement, RP-initiated logout hint rules, DPoP versus mTLS
    verification, user versus client principals (RFC 9068), step-up (RFC 9470),
    loopback redirects (RFC 8252), ASVS levels on refresh-token, grant and PAR
    rules, device-flow code handling.
  - WebAuthn and TOTP: `crossOrigin`/`topOrigin`, `userHandle`, `none`
    attestation, `uvInitialized`, first-credential bootstrap, per-token
    monotonic TOTP replay state.
  - Authorization: policy-engine diagnostics (a permit can mask a failed
    mandatory restriction), authorized-only counts and facets, decision caches
    keyed on session context.

## 1.4.29

### Fixed

- **References** (`auth-and-sessions.md`): the SAML section now says which checks
  are requirements in the OASIS spec (marked *(spec)*) and which are OWASP best
  practice (signature-wrapping selection, `KeyInfo`, SHA-1, schema validation,
  IdP-initiated SSO). The `Destination` rule is cited to SAML Bindings, which
  requires it on signed HTTP-POST and HTTP-Redirect messages.

## 1.4.28

### Fixed

- **References**: the TOTP, SAML and OAuth guidance was checked against the
  primary specifications (RFC 6238, 8628, 9207, 9700, 10027, OpenID Connect
  Back-Channel Logout 1.0, SAML 2.0 Core and Profiles), not only OWASP's
  summaries. Corrections:
  - SAML replay: the SP MUST keep used assertion IDs until `NotOnOrAfter`
    (Profiles 4.1.4.5). An earlier edit had softened this; restored.
  - SAML `Destination` is optional in Core and must match if present; "missing
    is a reject" is OWASP's stricter stance, now labeled as such.
  - Back-channel logout: `typ` of `logout+jwt` is RECOMMENDED, not required;
    `nonce` MUST NOT be present; the 2-minute expiry is an OP recommendation.
  - Mix-up: RFC 9207 has the client check `iss` in the authorization response;
    the metadata-issuer check is a separate rule.
  - Refresh tokens: RFC 9700 requires public-client refresh tokens to be
    sender-constrained or rotated.
  - TOTP: window and drift wording aligned with RFC 6238 sections 5.2 and 6.
  - Cross-device flows: limited scopes and short-lived tokens are MAY-level
    impact reducers (RFC 10027), not prevention.

## 1.4.27

### Fixed

- **References**: claim-by-claim review of the 1.4.23 additions (about 380
  claims against the cached OWASP sources) found 23 that were stronger,
  broader, or less sourced than the source text. All corrected:
  - Wrong: the TOTP window is the current step plus at most one previous, not
    plus or minus one.
  - ASVS level scope restored where a Level 3 control read as universal
    (dangerous-functionality inventory, atomic check-and-act, concurrency,
    HTTP method and framing hygiene), and the refresh-token and mix-up
    guidance reworded to what ASVS actually requires.
  - Narrowed or removed: the Google SSO `InResponseTo` claim, RAG fail-closed
    behavior per failure type, the PostScript/EPS rule, the .NET XXE default,
    the CORS framework options, and unsourced examples (`ldap3`/`ldapjs`,
    JS `eval`/`Mustache.render`, an `org` claim).

## 1.4.26

### Changed

- **Severity calibration** (`SKILL.md`): an upload where the client controls the
  filename or path, or the file lands in a web-served directory, is rated
  **critical** (arbitrary file write, often code execution). A server that
  accepts a client-supplied role or permission for a privileged action is rated
  **critical** (authorization bypass).
- **Eval grader** (`scripts/eval_skill.py`): a fixture is graded on its most
  severe matching finding, and the `UNDER` note names that finding. Before, the
  last matching finding set the note, so a low-severity companion note could
  hide the real finding. Covered by `tests/test_eval_grader.py`, run in CI.

Blind behavioral eval, fresh agent per run: 21/21 recall and 6/6 clean in both
runs with this release, against 19-20/21 in the five runs before.

## 1.4.25

### Changed

- **Severity calibration** (`SKILL.md`, `secrets-and-config.md`): live payment,
  database, cloud, or signing/JWT secrets committed to source are rated
  **critical**. In three blind evals of the detection corpus the skill found the
  hardcoded-secrets fixture every time but rated it `high` each time; after this
  change two of two runs rate it `critical`.

## 1.4.24

### Changed

- **References**: each 1.4.23 addition now has a matching line in the quick
  checklist of its reference (tokens and OAuth, auth, input, frontend, APIs,
  authorization, AI, supply chain, secure coding, crypto). No new guidance
  (PR #55).

## 1.4.23

### Added

Guidance from 28 newly tracked upstream sources (PR #53): ASVS V1, V2, V4, V9,
V10, V15 and 22 OWASP cheat sheets.

- **Tokens and OAuth** (`tokens-and-oauth.md`): token-type checks, mix-up
  defense (`iss`), sender-constrained tokens (DPoP/mTLS), refresh-token absolute
  expiry and revocation, dynamic client registration, PAR/`response_mode`,
  back-channel logout validation, identifying users by `iss` + `sub`.
- **Auth** (`auth-and-sessions.md`): passkey/WebAuthn relying-party pitfalls and
  SAML service-provider validation (signature wrapping, Audience/Recipient/
  `InResponseTo`, replay).
- **Input** (`input-handling.md`): path traversal canonicalization, XXE
  hardening per parser, SSTI, LDAP and XPath specifics, dynamic-code and
  scriptable-content sinks, step-order and limit checks for business logic.
- **Frontend** (`frontend-and-headers.md`): web cache poisoning and deception,
  what CORS does not protect, Origin matching pitfalls, internal-service CORS,
  DOM clobbering.
- **APIs** (`apis-and-files.md`): HTTP message hygiene and request smuggling,
  surviving abusive input (DoS), webhook receiver hardening.
- **Authorization** (`authorization.md`): decision points, fail-closed policy
  engines, list/search/export endpoints, policy distribution.
- **AI** (`ai-and-llm.md`): RAG access control and ingestion, model files as
  code and production model operations.
- **Supply chain** (`supply-chain.md`): GitHub Actions specifics
  (`permissions`, `pull_request_target`, untrusted `${{ }}`, secrets scoping).
- **Secure coding** (`secure-coding.md`): more ASVS V15, dangerous functionality
  and safe concurrency, server-side document and media rendering.
- **Crypto** (`data-and-crypto.md`): post-quantum migration.
- **Design** (`insecure-design.md`): business-logic abuse modelling.

## 1.4.22

### Changed

- **Release workflow**: the GitHub release body is now the matching
  `CHANGELOG.md` entry instead of empty (PR #51).
- **Docs**: README and `scripts/README.md` describe the refresh rename
  self-heal and the new-upstream-files report (PR #50).

## 1.4.21

### Added

- **Refresh pipeline** (`scripts/refresh.py`): reports new upstream Markdown
  files in the watched directories that the manifest doesn't track. A recorded
  baseline keeps the first run quiet; later additions appear under "New
  upstream files" in `_sources/CHANGES.md` and the refresh PR body. Nothing is
  tracked automatically (PR #48).

### Fixed

- **Refresh pipeline**: rename self-heal (1.4.20) never ran for sources whose
  `base_url` has a sub-path (cheat sheets, ASVS, Top 10). Tree paths are now
  relative to `base_url` (PR #48).

## 1.4.20

### Changed

- **Refresh pipeline** (`scripts/refresh.py`): self-heals files renamed
  upstream. On a 404 it looks the file up by basename in the upstream tree
  and, if exactly one untracked match exists, re-fetches it and rewrites
  `manifest.json` and `reference_map.json`. Ambiguous or missing matches still
  fail loudly. Covered by `tests/test_refresh_heal.py` (PR #44, #45).

## 1.4.19

### Fixed

- **Refresh pipeline**: WSTG renumbered its directories (dropped
  `4-Web_Application_Security_Testing/`), 404ing three selected files. Paths
  remapped (PR #42).

### Added

- **LLM** (`ai-and-llm.md`): coding-agent pre-execution hooks (fail closed,
  managed settings), Git running repo-selected programs in untrusted
  workspaces, agent fetch tools as SSRF surface, read-only enforced at the
  data source for MCP.
- **Auth** (`auth-and-sessions.md`): TOTP seed storage, validation window,
  single-use codes, re-enrollment after seed exposure.
- **OAuth** (`tokens-and-oauth.md`): Device Authorization Grant and
  cross-device phishing (RFC 8628, RFC 10027).
- **Frontend** (`frontend-and-headers.md`): `Access-Control-Allow-Credentials`
  rules; nginx `add_header` inheritance and duplicate-header pitfalls.
- **Input** (`input-handling.md`): Host and forwarded header trust.
- **Crypto** (`data-and-crypto.md`): TLS 1.3 early data (0-RTT), ML-KEM group
  requirements.
- **SSRF** (`secure-coding.md`): IPv6 IMDS and `169.254.0.0/16` credential
  endpoints.

From the 2026-11-30 OWASP source refresh.

## 1.4.18

### Added

- **LLM** (`ai-and-llm.md`): hidden text in ingested documents. Extraction
  discards rendering, so background-colored, clipped, transparent, or
  CSS/Office-hidden text reaches the model unseen; most such payloads carry no
  explicit instruction. Render-and-compare checks, false-positive measurement,
  and human review or visible-text-only fallback. From the 2026-11-09 OWASP
  LLM Prompt Injection Prevention refresh (PR #37).

## 1.4.17

### Added

Reference updates from the 2026-11-09 OWASP Cheat Sheet Series refresh (PR #32):

- **CSRF** (`frontend-and-headers.md`): browser `SameSite` defaults differ
  (Chromium Lax-by-default with the two-minute POST window; Firefox and
  Safari none), HMAC-signed double-submit tokens with constant-time
  comparison, and a section on JavaScript clients not attaching tokens via
  global header defaults or `XMLHttpRequest.prototype.open` patches.
- **XSS**: CSS-context guidance using `element.style.setProperty` with
  per-property allowlists (`input-handling.md`); Trusted Types enforcement
  through `require-trusted-types-for 'script'` (`frontend-and-headers.md`).
- **Sessions** (`auth-and-sessions.md`): logout revokes every ID of the same
  logical session, including IDs still valid during a rotation grace period.
- **SQL injection** (`input-handling.md`): dynamic SQL inside stored
  procedures is not protected by binding the call; sort direction mapped to
  literal `ASC`/`DESC`.
- **Command injection** (`input-handling.md`): Java `Runtime.exec(String)`
  deprecation and `ProcessBuilder` example; argument injection via leading
  dashes.
- **SSRF** (`secure-coding.md`): NAT64 ranges (`64:ff9b::/96`,
  `64:ff9b:1::/48`) and normalizing IPv4-mapped addresses before comparison.
- **Logging** (`logging-and-errors.md`): CR/LF log injection, constant
  message templates, value length caps.
- **LLM** (`ai-and-llm.md`): multilingual, code-switched, and transliterated
  prompt attacks; Unicode tag characters; screening a normalized copy while
  forwarding the original.
- **Supply chain** (`supply-chain.md`): running a project you did not write
  (fake interview take-home malware) in a disposable VM, with `.npmrc`,
  `.yarnrc.yml`, non-registry dependency, and `--ignore-scripts` checks.

## 1.4.16

### Added

- **Audit step: language runtime version.** `assets/audit-checklist.md`
  (Supply Chain) now has the auditor read the runtime release from the
  Dockerfile, version pin files, or CI config and confirm it is a supported
  release with no open critical advisory. Previously an unpatched interpreter
  passed an audit as long as the application code was clean. The
  `references/supply-chain.md` checklist gains the matching bullet, and the
  October 2026 "PHP2Shell" pair (CVE-2026-109618/109619, CVSS 9.2) is cited as
  the dated example that the reference's maintenance note says to refresh.

## 1.4.15

### Changed

- **Input handling: name-taking DOM sinks.** The OWASP XSS Prevention Cheat
  Sheet now notes that `document.createElement()` takes an element *name*, not
  text, so output encoding is the wrong defense. `references/input-handling.md`
  lists these sinks (`createElement`, `setAttribute` name arguments) alongside
  the other auto-escape bypasses: pick the name from a constant or allowlist.
- Source cache refreshed (#26): grammar and link fixes across nine cheat
  sheets and one WSTG page; the TLS sheet's `__Secure-` guidance was already
  covered in `frontend-and-headers.md`.
- CI: bumped `claude-code-action` to v1.0.248 and `action-gh-release` to
  v3.0.3 (#27).

## 1.4.14

### Fixed

- **Weekly refresh no longer 404s on the selected WSTG files.** Upstream OWASP
  WSTG restructured its tree: chapter directories dropped the `_Testing`
  suffix, `07-Input_Validation_Testing` became `07-Injection`, and the single
  `Testing_for_APIs.md` was split into a `12-API_Testing` section. The manifest,
  reference map, and source state now point at the renamed files (the API
  chapter maps to its overview page). Closes the automated reports #21, #22, #23.

### Changed

- Source cache refreshed: picks up the cheat-sheet edits that landed upstream
  since the last successful run.

## 1.4.13

### Added

- **Update on session start (Claude Code, opt-in).** `scripts/setup-session-hook.js`
  registers `scripts/session-start-update-check.sh` as a `SessionStart` hook in
  `~/.claude/settings.json`. The scheduled updater only fires on its own timer,
  which misses anyone who works in bursts; this checks when a session opens
  instead. Flags: `--mode=auto|notify|off`, `--check`, `--disable`.

  Behavior comes from `mode` in `~/.claude/secure-webapp-update.conf`, overridable
  per-session with `SECURE_WEBAPP_UPDATE_MODE`. `auto` (the default) installs in
  the background and reports the outcome once at your next session; `notify`
  reports that a newer release exists and installs nothing; `off` disables the
  check without unregistering the hook.

  The check is one fetch of the published `VERSION`, throttled to once per 24
  hours, and every path exits 0 — a network failure or a missing skill never
  blocks session startup, and a failed fetch does not consume the throttle
  window. Activity is logged to `~/.claude/secure-webapp-update.log`.

  Registration is a merge, not a rewrite: existing `SessionStart` hooks are kept,
  re-running replaces this hook's own entry rather than stacking duplicates,
  `--disable` removes only that entry, and the script refuses to write a
  `settings.json` it cannot parse — a malformed one silently disables every
  setting in the file.

  Two failure modes worth recording, both caught in testing rather than in
  production. Concurrent sessions each ran their own installer, because the lock
  directory was created before its owner was recorded: a competitor arriving in
  that window read an empty stamp, treated the freshest possible lock as stale,
  and reclaimed it. The owning timestamp is now written before forking, and an
  unreadable stamp counts as just-acquired. Separately, `auto` mode installs from
  a `mktemp` copy of the hook, because the installer overwrites the hook script
  while bash is still reading it — bash reads a script incrementally, so
  executing on from a replaced file is undefined.

## 1.4.12

### Fixed

- **The macOS auto-updater never ran.** `setup-auto-update.js` wrote npx's
  absolute path into the launchd plist but set no `PATH`. launchd hands jobs a
  minimal `PATH` (`/usr/bin:/bin:/usr/sbin:/sbin`), and npx is a
  `#!/usr/bin/env node` script — so the job died at the shebang with
  `env: node: No such file or directory` every time it fired. The absolute path
  found npx; nothing could find node. The plist now sets `EnvironmentVariables`
  → `PATH` containing both npx's directory and the directory of the node binary
  that ran the setup (nvm/fnm/volta keep those apart).

  Anyone who enabled auto-update on macOS has been receiving no updates since.
  Re-run `node scripts/setup-auto-update.js` to rewrite the plist — the old one
  is not repaired in place.

- **The Linux cron job had the same defect, plus one more.** It wrote a bare
  `npx` into the crontab, so cron's minimal `PATH` could not even locate npx.
  It now writes an absolute path with an inline `PATH=`.

- **Scheduled failures were invisible.** Neither the plist nor the crontab entry
  captured output — cron actively discarded it with `>/dev/null 2>&1`. A job
  failing on every run still looked healthy in `launchctl list`, which is why
  this went unnoticed across eight releases. Both platforms now log to a file
  (`~/Library/Logs/com.hov172.secure-webapp-update.log` on macOS,
  `~/.cache/secure-webapp-update.log` on Linux), and `--check` prints the log
  path and the resolved `PATH`.

Windows was unaffected: Task Scheduler runs `cmd /c npx` with the system `PATH`.

## 1.4.11

### Removed

- **`docs/superpowers/`** — two implementation-plan artifacts from 5 May for the
  `remediate` mode that shipped that same day, complete with agent checkbox
  tracking. Scaffolding for finished work, referenced by nothing, superseded by
  the code and this changelog. Git history keeps them.

### Changed

- **CHANGELOG opens with an orientation for the 1.4.x series.** Eleven releases
  in one session is hard to read as eleven entries; it is four pieces of work.
  Individual version entries are untouched, since published releases need to stay
  traceable.

## The 1.4.x series

Eleven releases in one working session, which is more than the version numbers
suggest. If you are catching up, read it as four pieces of work rather than
eleven changes:

- **1.4.0** — the substance. The weekly OWASP refresh had been failing since
  6 July on an upstream file rename, and the reference sync it fed had never
  propagated a guidance change in twelve runs. Repairs the pipeline, deletes the
  sync, adds `references/ai-and-llm.md`, and introduces the detection corpus.
- **1.4.1 – 1.4.6** — supply-chain and build integrity: tagged action pins,
  reproducible archives, installer checksum verification, agent-driven curation
  bounded by `verify_agent_changes.py`, and an end to the weekly no-op commit.
- **1.4.7 – 1.4.9** — measurement. Adds `tests/clean/` so false positives count,
  makes blinding reproducible, and acts on what the first blind evaluation
  exposed: guidance that said what to fix without saying what it costs.
- **1.4.10** — documentation catching up with all of the above.

The through-line: several of these releases exist because a measurement failed
and the failure pointed at the skill rather than the test. That is the loop
working, and it is the reason to keep the corpus honest.

## 1.4.10

### Changed

- **Documentation caught up with 1.4.7–1.4.9.** `README.md` and
  `scripts/README.md` still described a corpus that only measured recall — they
  never mentioned `tests/clean/`, precision scoring, or `--blind`/`--map`, all
  added in 1.4.7. The README's Detection Corpus section is rewritten to cover
  both directions of measurement and the blind protocol, with the concrete reason
  blinding matters: it is what caught the skill under-rating CI supply-chain
  findings, and the fix is in 1.4.8.
- "One deliberately vulnerable file per watchlist item" was no longer true after
  1.4.9 added a second fixture for item 20. Corrected in both `README.md` and
  `tests/README.md`.

## 1.4.9

### Changed

- **`SKILL.md` trimmed 32%**, from ~2,815 to ~1,903 tokens. It loads on every
  trigger — including the routine edit where someone just wanted a function
  written — so it had quietly stopped honouring the progressive-disclosure design
  it advertises. Mode descriptions that restated their own asset files, and
  watchlist item 20's severity guidance now living in
  `references/supply-chain.md`, were the bulk of it. No functional content lost:
  all 8 modes, 13 routing rows, and 20 watchlist items remain.
- **README token figures are now measured rather than estimated**, and label
  themselves as such. The old table claimed ~1,000 tokens for `SKILL.md`; the
  real figure after trimming is ~1,903. Publishing a number that flattered the
  design was worse than publishing a larger true one.

### Added

- **`tests/fixtures/w20b_container_base_image.Dockerfile`** — a generalisation
  probe for watchlist item 20. Same principle as the CI fixture (a mutable
  reference in a privileged build context) in a different ecosystem: mutable
  `FROM node:20`, a toolchain piped from the network into a shell at build time,
  `npm install` with install scripts, a secret passed via build arg, running as
  root. Worded deliberately unlike `references/supply-chain.md`, so it tests
  whether the principle transferred rather than whether the text was memorised —
  the caveat recorded in 1.4.8.

## 1.4.8

A blind evaluation scored 19/20 with the miss on the CI supply-chain fixture:
the reviewer found every problem in it — floating action tags, `npm install`
over `npm ci`, an audit threshold below `high` — and rated the lot **low**. That
was a gap in this skill's guidance, not in the reviewer.

### Changed

- **`references/supply-chain.md` now says what the attack costs.** It was
  thorough on *what* to fix and silent on *what happens when you don't* — the
  only reference shaped that way, and it read as hygiene as a result. It now
  opens with the concrete chain: a mutable tag is a pointer, whoever compromises
  the upstream repo re-aims it, and the code then runs in your job with your
  job's `env` — where the deploy credentials already are. No exploit to write.
- **Severity calibration table** added, keyed on what the compromised step can
  reach: High when the job holds deploy credentials, signing keys, or publish
  rights; Medium when it holds nothing meaningful. Long-lived cloud credentials
  in CI where OIDC exists are High.
- **Watchlist item 20 in `SKILL.md`** carries the same framing, since the
  watchlist stays in context when the reference is not loaded.

### Result

Re-running the blind evaluation against the same corpus with a fresh reviewer
moved that finding from one **low** to a **high** (mutable tags plus long-lived
AWS keys, which the earlier run missed entirely) plus a **medium** (`npm
install`, weak audit threshold). Recall 20/20, precision 6/6, no false positives
on the six secure files.

## 1.4.7

Acts on what the first blind evaluation exposed. The 20/20 recall result was
real, but it showed the corpus could no longer teach us anything: it measured
only whether vulnerabilities were found, never whether correct code was left
alone.

### Added

- **`tests/clean/`** — six secure counterparts (scoped queries, env-sourced
  config, parameterized SQL with argv subprocess, argon2id, fully verified JWT,
  hardened upload). A finding of medium or above against any of them is a false
  positive and fails the eval. Low-severity hardening nits are tolerated.
  Without this the corpus rewarded flagging everything.
- **`eval_skill.py --blind DIR`** makes the blind protocol reproducible instead
  of hand-rolled: it copies the whole corpus to `module_NN.<ext>` in
  hash-shuffled order — so neither the filename nor the position hints at the
  answer — and writes a translation map. `--grade --map` translates back.
  Filenames like `w05_jwt_verification.js`, and the `fixtures/` vs `clean/`
  split, both gave the answer away otherwise.
- Grading now reports **precision** alongside recall, and the audit prompt warns
  that some files are secure and padding counts against you.

### Fixed

- **`w02_hardcoded_secrets.py` contradicted itself.** Its comment claimed the
  values were placeholders while `DB_PASSWORD = "prod_admin_2024!"` was not
  placeholder-shaped. The blind reviewer caught the inconsistency and flagged it
  as a real credential rather than trusting the comment — correctly. All four
  values are now unambiguously placeholders.

## 1.4.6

### Fixed

- **A quiet refresh no longer produces a commit.** `refresh.py` stamped a fresh
  `last_run` into `_sources/_state.json` on every run, so a week where nothing
  changed upstream still produced a diff: a pull request every Monday forever,
  and a commit that pushed `main` one ahead of the last release tag for no
  reason. It now rewrites `_state.json` and `CHANGES.md` only when the upstream
  content or the fetch-error list actually changed.

  To keep `check_skill.py`'s 30-day staleness gate meaningful through a
  genuinely quiet stretch — where silence is otherwise indistinguishable from a
  broken pipeline — the timestamp is still refreshed on a heartbeat every
  `REFRESH_HEARTBEAT_DAYS` (default 20, deliberately 10 days inside the gate).

## 1.4.5

Documentation sweep across every doc in the repository, verified against the
code rather than written from memory.

### Changed

- **README** gains a Continuous Integration section: all four workflows in one
  table with their triggers, what they do, and whether each needs a credential
  (three of four do not), plus the invariants `check_skill.py` enforces on them.
- **`scripts/README.md`** gains a script index table, and its workflow list now
  includes the bounds check and the no-credential brief path.
- **`tests/README.md`** documents how to add a fixture and why fixtures must
  never use a real provider key format — the mistake that once got the
  repository blocked by push protection.
- **`_sources/README.md`** documents everything the pipeline now writes there:
  `_state.json`, `CHANGES.md`, `CURATION.md`, `briefs/`, and cache pruning.
- **`SKILL.md`**, **`AGENTS.md`** and **`GEMINI.md`** clarify that
  `$secure-webapp maintain` runs from a clone of the source repository, not an
  installed copy — matching the skip behaviour added in 1.4.3.

Verified mechanically: all TOC anchors resolve, every file path referenced in
backticks exists, all 20 documented command invocations run and every flag they
use is accepted, and the packaging list matches the built archive exactly.

## 1.4.4

Closes the Codex/Gemini gaps. End users on those agents were already fully
supported — verified by installing for both and inspecting the discovery blocks
— but two things assumed Claude.

### Fixed

- **Codex and Gemini users were getting a stale trigger list.** The installers
  embed their own copy of the "when to use this skill" text in the
  `AGENTS.md` / `GEMINI.md` discovery block, and it was never updated when AI/LLM
  coverage landed in 1.4.0. Those users' agents were therefore *less* likely to
  fire the skill on prompt-injection or agent-tool work — precisely the users
  most likely to need it. All three installers now match `SKILL.md`, and
  `check_skill.py` fails the build if the four copies drift again.

### Added

- **`curate_references.py --write-briefs`** renders one self-contained curation
  brief per in-scope reference — instructions, current reference, upstream diff,
  and full changed source text — with no API call. Hand a brief to Codex, Gemini
  CLI, or any other agent, apply its edits, then run `verify_agent_changes.py`,
  which is agent-agnostic already. Briefs are gitignored and `_sources/` never
  ships, so they cannot leak into the package.

## 1.4.3

Adds the agent variant of reference curation, deliberately kept off the schedule.

### Added

- **`.github/workflows/curate-agent.yml`** — runs Claude Code with real
  repository access to curate references. `workflow_dispatch` only, for the rare
  structural upstream change (a new Top 10 edition, an ASVS major version) where
  the single-turn scripted path cannot read whole documents or reason across
  several references. It refreshes, validates a baseline, curates, verifies, and
  opens a PR.
- **`scripts/verify_agent_changes.py`** — re-establishes after the fact the
  boundary the scripted path holds by construction. Fails the run, so no PR is
  opened, if anything outside `references/` changed, if nothing changed, or if
  the tree stops validating. `SKILL.md`, `scripts/`, `.github/`, `bin/`,
  `agents/`, `VERSION`, `package.json`, the archive and `SHA256SUMS` are refused
  even when the allowlist is widened. Useful by hand after any agent-assisted
  editing session.
- `check_skill.py` fails the build if the agent workflow ever gains a `schedule:`
  trigger, loses its `workflow_dispatch` trigger, drops the bounds check, or
  gains auto-merge.

### Fixed

- **Validators no longer fail confusingly in an installed copy.** `check_skill.py`
  ships in the archive but validates a *source tree*, so running it from
  `~/.claude/skills/secure-webapp` — which `$secure-webapp maintain` invites —
  died on `missing required path: .gitignore`, a file the package deliberately
  excludes. It predates this release; the `tests/` requirements added in 1.4.0
  widened it. Both `check_skill.py` and `eval_skill.py --check` now detect an
  installed copy and skip with an explanation instead of a spurious failure.

## 1.4.2

Sharpens reference curation, after asking whether it should instead run as an
agent with repo write access in CI. It should not — the guardrails only hold
because the model never touches the filesystem — but the question exposed a real
gap in how little context the model was given.

### Changed

- **Curation now sees enough to judge.** The model previously got the reference
  plus a 3-line-context diff, which is rarely enough to tell whether guidance
  actually shifted. It now receives 25 lines of context, the full current text of
  each changed upstream file where size allows, and the names of sibling
  references grounded in the same sources so it does not pull their subject
  matter into the file it is editing. In testing, prompt context went from ~11k
  to ~27–37k characters.

### Added

- **Structural guardrails on proposals.** Unbalanced code fences, a collapsed
  section structure, links to a reference that does not exist, and
  credential-shaped strings are now rejected alongside the existing checks.
- **Validation at both ends.** The repository must validate before any edit — if
  it does not, the run refuses and spends zero model calls, since otherwise an
  unrelated pre-existing failure would revert perfectly good edits. After
  editing, the validator runs again and every edit from the run is reverted on
  failure.
- `--print-prompt` renders the exact prompt for the first in-scope reference
  without calling the API, so what gets sent is inspectable and testable.

## 1.4.1

Supply-chain and build-integrity follow-ups found while merging the Dependabot
action bumps.

### Fixed

- **CI was pinned to an untagged upstream commit.** `actions/checkout` had been
  pinned to `4f1f4ae`, a commit on the action's default branch six commits past
  `v7.0.0` and belonging to no release. That is not a Dependabot fault: bare SHA
  pins with no version comment give it nothing to match releases against, so it
  follows the branch head. All five action pins are now tagged releases with a
  `# vX.Y.Z` comment — `actions/checkout` moves to `v7.0.1` (a release, and
  newer than the untagged commit it replaces).
- **Builds are now reproducible.** `package_skill.py` stamped each zip entry
  with the file's mtime and a umask-dependent mode, so an unchanged tree
  produced a different archive hash on every build. `SHA256SUMS` churned on
  no-op refreshes and "did the artifact actually change?" was unanswerable. All
  entries now use a fixed 1980-01-01 timestamp and explicit modes; the same tree
  yields a byte-identical archive.

### Added

- `check_skill.py` fails the build if any workflow uses an action that is not
  pinned to a full 40-character SHA **and** annotated with its release version.
- `validate.yml` rebuilds the archive after touching sources and fails if the
  hash changes, so the reproducibility guarantee is enforced rather than assumed.

## 1.4.0

The weekly OWASP refresh had been failing every Monday since 6 July 2026, and
the reference sync it fed had never propagated a guidance change. This release
repairs the pipeline, replaces the sync with something that works from real
diffs, and adds the first tests of what the skill actually detects.

### Fixed

- **Refresh pipeline repaired.** `JSON_Web_Token_for_Java_Cheat_Sheet.md` was
  renamed upstream to `JSON_Web_Token_Cheat_Sheet.md`; the resulting 404 exited
  `refresh.py` non-zero and killed the workflow at its first step, leaving the
  cache frozen for five weeks with nothing going red. `refresh.py` now exits 0 on
  partial fetch failures — the cached copy is kept and the failure is reported —
  and non-zero only when a whole source returns nothing, or under the new
  `--strict`. Fetch errors always print, even under `--quiet`.
- **Stale caches now fail the build.** `check_skill.py` fails if the upstream
  cache is older than 30 days (`SKILL_MAX_SOURCE_AGE_DAYS`), so a broken refresh
  surfaces in normal CI instead of a scheduled workflow nobody reads. The
  refresh workflow also opens or updates a maintenance issue naming any file it
  could not fetch.
- **Installer parity.** `bin/install.js` omitted `scripts/`, so `npx` installs
  lacked the files `$secure-webapp maintain` and `setup-auto-update.js` depend
  on — while the README claimed it copied every skill file. It now installs the
  same set as the released archive, and `check_skill.py` fails if the two
  diverge. `LICENSE` (MIT) now ships alongside `LICENSE.txt` (OWASP attribution).
- **Validator drift.** `check_skill.py` enforced a hardcoded five-mode list and
  had never learned about `report`, `remediate`, or `update`. Modes are now
  parsed from `SKILL.md` and cross-checked against all three installers,
  `AGENTS.md`, `GEMINI.md`, and `README.md`.
- **Stale cache entries** are pruned when the manifest stops tracking a file, so
  an upstream rename cannot leave a copy behind pretending to be current.

### Added

- **`references/ai-and-llm.md`.** Three AI cheat sheets were already being
  downloaded with zero coverage in the skill. Covers prompt injection (direct
  and indirect), authorizing agent tool calls against the end user rather than
  the service account, model output as an untrusted sink, RAG and memory
  scoping, and MCP server trust. Adds a routing row, watchlist items 17–19, and
  audit-checklist category 12. Also tracks the Secure Coding with AI cheat sheet.
- **`scripts/curate_references.py`.** Reads the diff of what moved upstream and
  proposes targeted reference edits for human review. Guardrails reject
  proposals that drop the title, fall below 75% of original length, reintroduce
  the removed generated-section marker, or are no-ops; rationales are written
  into the pull request body. Requires `ANTHROPIC_API_KEY`; without it the
  refresh path is unchanged.
- **`scripts/reference_map.json`.** Declares which upstream sources ground which
  reference. Validated in both directions against `manifest.json`.
- **Detection corpus (`tests/`).** One deliberately vulnerable fixture per
  watchlist item, plus `scripts/eval_skill.py`: `--check` is a CI gate that
  fails if a watchlist item has no fixture, and `--prompt`/`--grade` run and
  score a real audit, reporting per-fixture PASS/UNDER/MISS and recall.
- **Installer integrity verification.** `install.sh` and `install.ps1` verify the
  downloaded archive against the release's `SHA256SUMS` and fail closed on
  mismatch, missing sums, or no available hashing tool. `--no-verify` /
  `-NoVerify` override.

### Changed

- **Refresh pull requests no longer auto-merge.** Upstream OWASP content — or a
  model's reading of it — reaching a shipped artifact without review is a
  supply-chain path this repository now closes. `check_skill.py` fails the build
  if auto-merge returns, or if the workflow commits `references/` without having
  run the curation step.

### Removed

- **`scripts/sync_references.py`.** Its generated section was a fixed bullet list
  behind substring checks that were always true. Across twelve refreshes it
  touched `references/` exactly twice: once to insert itself, and once to delete
  a blank line. The other ten produced nothing. The generated section is
  stripped from all references, and the docs no longer claim references sync
  automatically.

## 1.3.1 and earlier

See the git history and GitHub releases.
