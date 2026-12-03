# Contributing to Argus

Welcome, and thank you for your interest in contributing to **Argus**! 

Argus is an advanced deathmatch bot and telemetry laboratory for Quake 1, built in pure vanilla QuakeC. The project unites the heritage of classic bot innovations (such as the *Reaper Bot* and *Omicron Bot*) with modern empirical analysis, machine learning assisted navigation, and automated verification.

Whether you are improving bot combat AI, adding navigation support for new community deathmatch maps, tuning physics models, or refining lab tooling, we are excited to collaborate with you.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Design Philosophy & Hard Constraints](#design-philosophy--hard-constraints)
- [Development Setup](#development-setup)
  - [Prerequisites](#prerequisites)
  - [Compiling QuakeC](#compiling-quakec)
  - [Running the Rust Lab Suite](#running-the-rust-lab-suite)
  - [Running a Headless Smoke Match](#running-a-headless-smoke-match)
- [Working with Navigation Graphs](#working-with-navigation-graphs)
- [Core Engineering Rules & Gotchas](#core-engineering-rules--gotchas)
- [Submitting Pull Requests](#submitting-pull-requests)
  - [What CI checks](#what-ci-checks)
- [Cutting a release](#cutting-a-release)
- [License Information](#license-information)

---

## Code of Conduct

All contributors and participants are expected to adhere to the [Code of Conduct](CODE_OF_CONDUCT.md). Please help keep our community welcoming, collaborative, and respectful.

---

## Design Philosophy & Hard Constraints

Every subsystem in Argus is designed to run across any standard Quake engine without requiring special engine forks or proprietary extensions.

1. **Pure Vanilla QuakeC**:
   - Runs on standard NetQuake protocol 15.
   - Max 600 edicts ceiling.
   - Zero engine extensions, zero file I/O builtins.
2. **Empirical Telemetry Driven**:
   - Bot movement, aim curves, hazard avoidance, and combat decisions are validated through match telemetry (`ARGLOG` and `ARGEVT` streams) and A/B benchmark comparisons.
3. **Engine Compatibility**:
   - Must run identically on QuakeSpasm, Ironwail, vkQuake, FTEQW, DarkPlaces, and the official 2021 re-release (Kex engine).

---

## Development Setup

The root [AGENTS.md](AGENTS.md) is the tracked, portable agent brief. Submit
corrections to durable rules there so every checkout receives them.
`CLAUDE.md` remains an ignored, optional working handoff for local paths,
installs and session notes. A fresh clone uses this guide and the
[lab workflow](docs/lab-workflow.md) without that file.

### Prerequisites

- **Python 3.10+**: For telemetry parsers, reachability checkers, and navigation generation.
- **Modern `fteqcc`**: Required to compile the QuakeC source tree (must be a modern build from the FTEQW project; apt svn3400 is too old).
- **Rust 1.95 (optional, for lab tooling)**: The pinned toolchain includes
  Clippy and rustfmt; see [`rust-toolchain.toml`](rust-toolchain.toml). Required
  for building `tools/argus_mcp` (the MCP server and local web GUI).
- **Quake Engine or LibreQuake**: To run and test bot matches.

### Compiling QuakeC

The QuakeC source is located in `src/`. The build definition is configured in `src/progs.src`.

```bash
# From the repository root
cd src
fteqcc
```

`progs.src` compiles the source and outputs `lq1/progs.dat`.
To update the playable game mod package, copy `lq1/progs.dat` to `game/argus/progs.dat`.

That copy is an installation action, not a prerequisite for reviewing a
source change. Agent sessions use the [native lab workflow](docs/lab-workflow.md)
and preserve human sessions before launching an engine. In no-deployment work,
compile into an owned private tree with `install=false`, stage the candidate
only into private game assets, and verify installed-binary hashes remain
unchanged. Retained one-shot scripts that overwrite the installed lab copy
are historical workflows, not substitutes for these private verifiers. See
[focused checks without deployment](docs/lab-workflow.md#focused-checks-without-deployment)
for current Python test commands and the limits of one-shot session drivers.

### Running the Rust Lab Suite

The lab suite includes regression tests against committed match tapes, parsing tools, and MCP protocols:

```bash
cargo fmt --manifest-path tools/argus_mcp/Cargo.toml -- --check
cargo clippy --manifest-path tools/argus_mcp/Cargo.toml --locked --all-targets -- -D warnings
RUSTDOCFLAGS="-D warnings" cargo doc --manifest-path tools/argus_mcp/Cargo.toml --no-deps --locked
cargo build --manifest-path tools/argus_mcp/Cargo.toml --locked --bin argus-mcp
cargo test --manifest-path tools/argus_mcp/Cargo.toml --locked --tests
ARGUS_REQUIRE_SOURCE_MCP=1 python3 tools/test_tools_cli.py
```

These match the `lab test suite (rust)` CI job. `--locked` fails when `Cargo.toml` changed without its `Cargo.lock`, instead of resolving a new lock silently. Build the CLI before the tests: the Windows console-inject tests spawn it (#805). After a dependency change, `cargo deny check` from `tools/argus_mcp` applies the advisory, licence and source policy in [deny.toml](tools/argus_mcp/deny.toml).

The demo, BSP and ARGLOG parsers are also fuzzed weekly on nightly ([fuzz](.github/workflows/fuzz.yml), or locally per [the lab guide](tools/argus_mcp/README.md#tests)); commit any crashing input it finds as a stable regression test before its fix.

### Running a Headless Smoke Match

For the maintained plan, entry, combat, button and door contracts, use the engine-free checks:

```text
python tools/test_plan_progress.py
python tools/test_offset_entry.py
python tools/test_muzzle_combat.py
python tools/test_button_physical.py
python tools/test_door_actuator.py
python tools/test_private_fixtures.py
```

These also run in fast CI. Native physical fixtures require configured local
assets and a fresh private output directory; see the
[focused runbook](docs/lab-workflow.md#focused-checks-without-deployment).
The plan, entry, button and door changes remain development source. Native
fixtures verify the supported e1m2 route and distinguish deadline renewal from
premature door release. These controlled cases do not establish general
gameplay safety or resolve the step 1b dm4 warning, and do not update supplied binaries.
The compile workflow builds production QuakeC and all 21 maintained private
fixture variants across `muzzle`, `combat`, `health`, `button`, `door`, `plan`,
`offset`, `freeze`, `mover`, `attention` and `water`, using the pinned FTEQCC revision. It retains per-variant compile
logs and hash receipts, then passes the production `progs` artifact to the
LibreQuake smoke job. Private-fixture compilation needs no engine or game
assets and never installs a binary; it proves compilation, not physical
fixture outcomes. See the [compile-only runbook](docs/lab-workflow.md#focused-checks-without-deployment)
for fresh-output commands and the distinction from native trials.

The broader-map and receipt suites below also run as blocking steps in the
fast workflow. They need no engine, BSPs or historical backups. Fixture
compilation and native physical outcomes remain separate checks.

```text
python tools/test_nav_budget.py
python tools/test_map_intelligence_report.py
python tools/test_study_comparison.py
python tools/test_freeze_recovery.py
python tools/test_mover_transfer.py
```

The developer CLI suite also runs `test_nav_preview.py`: skipped or failed
optional plotting must preserve graph generation while withholding stale images.

The [cross-map runbook](docs/lab-workflow.md#cross-map-routing-evaluation)
separates normal matches, controlled physical tasks and experimental graphs.
It records source identities, measured cadence and unchanged installed binaries.

The target-decision receipt/privacy suite, `python tools/test_target_attention.py`,
already runs in fast CI. Its native controls and `attention` compile family
are described in the [combat decision runbook](docs/lab-workflow.md#combat-decision-checks).

You can run automated headless bot matches on Linux or Windows to verify stability:

```bash
# Example with QuakeSpasm dedicated server
quakespasm -dedicated 8 -condebug -game argus +developer 1 +sys_ticrate 0.0139 +deathmatch 1 +map lqdm2
```

Inspect `qconsole.log` (generated with `-condebug`) to ensure telemetry is flowing and no `Host_Error` or runaway loops occurred.

This manual dedicated smoke is not a real-time player comparison. Measure
cadence and keep tick classes separate. Agents use the native lab loop above.

---

## Working with Navigation Graphs

Argus includes built-in navigation graphs for `dm2`, `dm3`, `dm4`, `dm6`, and `lqdm2`.

> [!IMPORTANT]
> **Never hand-edit `src/argus_nav_<map>.qc` directly.**
> Navigation files are generated by `tools/argus_navgen.py` or through the `argus-mcp` GUI wizard (`argus-mcp gui`).

For a repair to a shipped graph, use the [targeted splice and played
checks](docs/lab-workflow.md#verify-a-targeted-navigation-splice). The steps
below cover first registration of a new map.

### Adding Navigation for a New Map

1. Extract the `.bsp` file (e.g. `mymap.bsp`).
2. Run the navigation generator:
   ```bash
   python tools/argus_navgen.py mymap.bsp mymap src/argus_nav_mymap.qc nav_mymap.png --no-dispatcher
   ```
   * Check the final `edict budget` verdict. It includes the graph, live BSP
     entities, engine slots, four bots, and dynamic-entity reserve. An
     `over-budget` graph exits before registration; `tight` has fewer than 20
     edicts beyond the measured reserve.
3. Verify reachability:
   ```bash
   python tools/argus_reach.py mymap
   ```
4. Run short engine passes over ordinary links and generated jumps:
   ```bash
   argus-mcp probelinks mymap 30 0
   argus-mcp probelinks mymap 30 0 --jumps
   ```
   The jump pass is only required when the generated JSON contains `jlinks`.
   For a community map in `maps_local/`, the mill stages the BSP into the game
   directory for the pass and removes that temporary copy afterwards.
5. Generate again and request registration:
   ```bash
   python tools/argus_navgen.py mymap.bsp mymap src/argus_nav_mymap.qc nav_mymap.png --no-dispatcher --register
   ```
   First registration changes `src/progs.src` and
   `src/argus_nav_dispatch.qc` only when the verdict is `playable`. A refused
   link changes the graph, so repeat reach and the short mill passes against
   that new graph until its digest matches and the verdict is playable.
6. Recompile with `fteqcc`.

---

## Core Engineering Rules & Gotchas

- **Lab tick rate**: The lab runs at about 70 frames a second, not 10. The `frametime 0.1` figure in older notes was `ftos` printing a 0.05 s frame to one decimal, and the engine default had been recording every tape at about 19 Hz against the 71 Hz of every played session. Every lab match now runs `+sys_ticrate 0.0139`, which is the rate a listen server plays at, and `sys_ticrate` does gate the dedicated main loop. Any time-dependent physics (drag, acceleration, timers) must be expressed per second against `frametime` rather than per frame, and the rate must be measured rather than assumed. Some studies also run a deliberate 100 ms arm (`sys_ticrate 0.1`) as a slow profile - that is a chosen second cadence, not the lab default, and a comparison across two tick classes is refused.
- **Refuted rules**: [`tools/refuted_claims.json`](tools/refuted_claims.json) lists rules this project once taught and then measured to be wrong, and `python tools/argus_ci.py refuted` (part of `all`) fails when tracked text restates one as current. The frametime 0.1 rule stayed in three guides and three source comments for weeks after it was refuted (#669, #762), because a correction in one place does not reach the copies. When you refute a rule, add an entry with an `id`, a regex `pattern`, the `claim`, the `correction`, the `refuted` date, its `evidence` and an `example` the pattern must match. To keep a historical mention, say "refuted" in the same paragraph or comment block.
- **Claims ledger**: [`tools/lab_claims.json`](tools/lab_claims.json) holds the lab's open defects, fixed cells, graveyard and supported rules. When a change fixes a claim, set `status` to `fixed`, give `fixed_on` and a measured `regression` allowance, and say what it was measured on; when it refutes one, say so in the claim. `python tools/argus_ci.py lab` validates the file, and [the lab spine](docs/lab-spine.md#adding-a-claim) describes the fields.
- **New test suites**: a `tools/test_*.py` file must run in CI. Name it in `.github/workflows/fast.yml`, match it with a `discover -p` pattern there, or call it from `tools/test_tools_cli.py` with `run_tool`. `python tools/argus_ci.py suites` (part of `all`) fails otherwise; a suite that truly needs local assets goes in `LOCAL_ONLY_SUITES` in that script with its reason. Four suites were missed by hand before the check existed (#525, #627, #670, #787).
- **Refutation titles**: Name the rule being refuted in the title of the commit or PR that refutes it, for example "Refute the 10 Hz lab rate: the lab runs at about 70 Hz". Anything that searches history, `git log --grep` included, matches on the claim. The change that refuted the 10 Hz rule was titled "Make the lab an instrument that can see what Shane sees (phase 0)" ([#336](https://github.com/saworbit/argus/pull/336)) and never mentions the old rule, so `git log --grep '10 Hz'` finds the commit that taught the rule and not the one that disproved it. For the same reason, open any written rule with the current position: previews and hooks often show only the first sentence, and the old tick-rate rule kept its correction in the third.
- **Client Channel Builtins**: Bots use `classname = "player"` to satisfy standard game logic, but cannot receive client network packets. Builtins like `stuffcmd`, `sprint`, and `centerprint` are shimmed in `src/defs.qc` (`if (client.ar_isbot) return;`).
- **Telemetry Formatting**: `bprint` is silent on empty dedicated servers. Use `dprint` for telemetry output and always run with `+developer 1`.
- **Traces in Geometry**: In QuakeC, a `traceline` that starts inside solid geometry and never leaves it returns `trace_fraction == 1` (`trace_allsolid`). Safe floor probing routines must check `trace_allsolid` explicitly to avoid mistaking interior solids for bottomless voids. A trace that starts in solid, leaves it and enters solid again reports that second impact, so a probe buried in a thin slab finds whatever lies under the slab: on probes that start in solid with air below, that rule predicted 1250 of 1365 known guard outcomes (`runs/dm4-reentry-guard.results.json`).
- **Build identity stamp**: every match prints `ARGUS build <id>`, the hash of the QC source that `src/argus_build.qc` holds, and the lab spine credits each tape to the build it names (#823). After editing anything `src/progs.src` lists, run `python tools/argus_build_stamp.py --write` and commit the stamp with the change; `python tools/argus_ci.py stamp` (part of `all`) fails while it is stale. The lab's compile and `ship` steps refresh it themselves. Comments and layout do not count, so a comment-only change keeps both the stamp and the compiled bytes.
- **Fixed-clock tapes**: tapes from `argus-mcp seeds` or `argus-mcp match --seed` run the lab's fixed clock, which repeats exactly for one seed and build and runs about six times faster than real time. It is not a stand-in for played tapes everywhere: [the fixed lab clock](docs/fixed-clock.md) says on which maps and for which metrics it agrees with the wall clock. Never put two tapes of one seed and build in one arm; the skeptic voids that, because they are the same match.
- **Production source manifest**: `tools/test_perception_health.py` pins the whole text of `src/argus.qc`, so any edit there fails it until the manifest is updated. That includes a comment-only edit, which keeps the build stamp but not this hash. Run `python tools/health_inventory_parked.py --amend <name> --base main --scope "<what the patch reverses>"` after the edit, where `--base` names the revision whose text the manifest pins now. It writes `tools/fixtures/<name>-reverse.patch` (the new file back to the old one), adds it to the front of `production_amendments` in `tools/fixtures/health-inventory-step1b.json`, extends `amendment_scope`, re-pins `active_text_sha256` and any changed `Argus_Combat`, `Argus_Hunch` or `Argus_Perceive` hash in `active_functions`, and replays the chain to the frozen text before writing. It refuses a base that does not match the current pin, and says whether the edit changed only comments and layout. `--dry-run` checks without writing.

---

## Submitting Pull Requests

Run `python tools/argus_ci.py step1b` for the fast production source manifest
check. It also runs in `argus_ci.py all` and replays the reverse patches
without writing to the source or to the frozen inputs.

> [!TIP]
> **Brainstorming a new feature or tactic?** Before writing code, feel free to open a thread in [GitHub Discussions (Ideas)](https://github.com/saworbit/argus/discussions/categories/ideas) to discuss the approach and telemetry implications with the community.

1. **Fork and Branch**: Create a feature branch from `main` (e.g. `feature/stair-climbing` or `fix/dm3-lift-wait`).
2. **Compile & Test**:
   - Ensure QuakeC compiles cleanly with `fteqcc` (producing an id-format output).
   - Run `cargo test --manifest-path tools/argus_mcp/Cargo.toml --locked --tests`, as CI does.
   - Run `python tools/argus_ci.py all` for the repository invariants.
   - Run a short match to verify that telemetry records cleanly without engine warnings.
3. **Open a PR**: Fill out the provided [Pull Request Template](.github/pull_request_template.md). Explain what changed, the rationale, and any telemetry observations. When the change has an observable result, add a file such as `changelog.d/909-changelog-entries.md`. Use one category on the first line (**Added**, **Changed**, **Fixed**, **Removed**, **Maintenance** or **Security**) and one plain Markdown sentence on the next line with the issue number, if there is one. Use full URLs for links so they work after the entry is folded. Run `python tools/argus_ci.py changelog`. A change to tests, fixtures or test data alone needs no entry; if no one can notice a change, label the pull request `no-changelog` instead. Then run `python tools/argus_pr.py --title "..." --body-file pr.md`: it checks that the change has an entry and that the title, body and commit messages have no en or em dash, no co-author or generated-by line, and no tool or model name.

### What CI checks

`main` accepts changes only through a pull request, and a pull request merges only once these checks pass on a branch that is up to date with `main`:

| Check | Workflow | What it gates |
|---|---|---|
| `repo invariants` | [fast](.github/workflows/fast.yml) | `argus_ci.py all`: shipped binary pair, line endings, protected tapes, ignored machine-local study tapes, nav integrity, links, dashes, refuted rules, lab claims, suite wiring, build stamp, hashed Python installs, changelog fragments |
| `lab test suite (rust)` | [fast](.github/workflows/fast.yml) | rustfmt, strict Clippy, rustdoc, the Rust suite and the Python suites |
| `workflow lint` | [lint](.github/workflows/lint.yml) | actionlint and the zizmor workflow security audit |
| `config schemas` | [lint](.github/workflows/lint.yml) | Dependabot, issue form, discussion form and `CITATION.cff` schemas |
| `python critical lint` | [lint](.github/workflows/lint.yml) | Ruff's syntax-error rules and the full pyflakes set over `tools/` |
| `shell lint` | [lint](.github/workflows/lint.yml) | ShellCheck over tracked shell scripts |
| `dependency review` | [dependencies](.github/workflows/dependencies.yml) | new dependencies with moderate or worse advisories |
| `changelog entry` | [pull requests](.github/workflows/pull-requests.yml) | `argus_pr.py`: a change outside the tests adds a `changelog.d/` fragment or edits `CHANGELOG.md`, unless the pull request is labelled `no-changelog` |
| `pull request text` | [pull requests](.github/workflows/pull-requests.yml) | `argus_pr.py`: the title, body and commit messages have no en or em dash, co-author or generated-by line, or tool or model name |

These also run, without blocking a merge: the QuakeC compile, private fixture compiles and the LibreQuake botmatch smoke ([compile](.github/workflows/compile.yml), when sources change), CodeQL ([codeql](.github/workflows/codeql.yml)), `cargo deny` ([dependencies](.github/workflows/dependencies.yml)), strict Clippy on Windows ([windows](.github/workflows/windows.yml), when the lab changes) and path labels ([labeler](.github/workflows/labeler.yml)). The two `pull requests` checks run again when the title, body or labels change, so an edit or the `no-changelog` label clears a failure without a push.

The [keep open](.github/workflows/keep-open.yml) workflow reopens an issue that is closed while it has the `keep-open` label. [AGENTS.md](AGENTS.md#issues-and-labels) says how an issue closes and what each label means.

**Changing a workflow**: pin every action to a full commit SHA with its version as a comment, set `persist-credentials: false` on checkout, pass `${{ }}` values to scripts through `env:`, give every job `timeout-minutes`, and run Linux jobs on `ubuntu-24.04` (`test_tools_cli.py` rejects a `*-latest` label). Install Python packages only with `pip install --require-hashes` from a lock file in `.github/requirements/` (`argus_ci.py pins` fails otherwise). Before pushing, run `actionlint` and `zizmor --persona pedantic .github`. Audits deliberately disabled are recorded, with the reason, in [.github/zizmor.yml](.github/zizmor.yml).

---

## Cutting a release

The [release workflow](.github/workflows/release.yml) builds the release package; nothing is uploaded by hand.

1. On an up-to-date `main`, tag the commit and push the tag: `git tag v4.22` then `git push origin v4.22`. Tags matching `v*` are protected from deletion and moving once pushed.
2. The workflow builds `progs.dat` from that tag with the pinned fteqcc, packages `argus/progs.dat`, `autoexec.cfg`, `README.txt` and `LICENSE` as `argus-<tag>.zip`, attests its build provenance, and opens a **draft** release with the zip, its `.sha256` and its `.sigstore.json` attestation attached.
3. Replace the generated notes with the release's story, then publish the draft.

To check the packaging without releasing, run the workflow by hand (`gh workflow run release.yml --ref main`): it builds the same zip as an artifact and creates no release. The tag-only steps (attestation, bundle and draft release) have not yet run for real; check them against [#848](https://github.com/saworbit/argus/issues/848) on the first release.

---

## License Information

- QuakeC Game Mod (`src/`, `game/`): [GNU General Public License v2](LICENSE)
- Tooling, Python scripts, Documentation, and Rust MCP Server: [MIT License](LICENSE-MIT)
