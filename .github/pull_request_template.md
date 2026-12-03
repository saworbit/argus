## Summary

<!-- What this change does and why, in a sentence or two. Link the issue it closes. -->

## Type of change

- [ ] **Bot AI or logic** (GOAP goal scorer, combat, aim model, perception)
- [ ] **Movement or physics** (hazard avoidance, jump mechanics, lift and train handling)
- [ ] **Navigation or maps** (navgen, graph links, sidecar probe data)
- [ ] **Lab and tooling** (Rust MCP server, Python telemetry, visualisation)
- [ ] **CI or build** (fteqcc compile, GitHub Actions, packaging)
- [ ] **Documentation** (README, guides, comments)

## Project constraints

- [ ] **Vanilla QuakeC**: Code runs in standard NetQuake protocol 15, stays within 600 edicts, and uses no engine extensions or file I/O.
- [ ] **Generated nav integrity**: Generated map files (`src/argus_nav_<map>.qc`) are **not** hand-edited (generated via `tools/argus_navgen.py` or MCP `nav_generate`).
- [ ] **Frametime calibration**: Any time-based physics or drag is expressed per second against `frametime`, not per frame, and holds at the lab rate (`+sys_ticrate 0.0139`, about 70 fps) as well as at a deliberate 100 ms arm.
- [ ] **Refuted rules**: If this change shows a documented rule is wrong, the rule is added to `tools/refuted_claims.json` (see CONTRIBUTING.md) so `argus_ci.py refuted` stops it coming back, and the PR title names the rule it refutes.
- [ ] **Compilation**: Compiles cleanly with `fteqcc` (id format finish line verified).
- [ ] **Lab tests**: `cargo test --manifest-path tools/argus_mcp/Cargo.toml --locked --tests` passes, as CI runs it.
- [ ] **Invariants**: `python tools/argus_ci.py all` passes locally.
- [ ] **Directed reach**: `python tools/argus_reach.py <map>` verified if navigation changed.
- [ ] **Changelog**: A file in `changelog.d/` names its category and describes the observable result, or the pull request is labelled `no-changelog`.
- [ ] **Pull request text**: `python tools/argus_pr.py --title "..." --body-file pr.md` passes. `Fixes #n` names each issue this closes, and "Decisions" records each choice made without asking.
- [ ] **Licensing**: QC code in `src/` complies with GPLv2; tooling in `tools/` complies with MIT.

## Verification

<!-- How you verified this change: headless match, telemetry comparison, a fixture, or live client observation. Say which, and what it does not establish. -->
