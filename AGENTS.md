# Agent protocol

Argus has a lab MCP server. Use it. Do not invent a shell pipeline
from a local handoff.

This file contains tracked, portable rules. Correct durable rules here so
every checkout receives the fix. Keep machine paths, credentials, session
notes and current handoffs in ignored local files. `CLAUDE.md`, when
present, is an optional working handoff; it is not required by a fresh clone.

## First call, every session

```
see what=project
```

Same data: open `argus://project`. Then `see what=help` if you need
the vocabulary. Do not grep the tree for "how do I compile".

Then `python tools/argus_lab.py state` for what the evidence says now:
the installed build, sessions against the objective, stale artefacts,
which instruments are trusted where, and open claims
([the lab spine](docs/lab-spine.md)). [The improvement loop](docs/improvement-loop.md)
says which instrument answers which question.

- Fast, repeatable ladders: `argus-mcp seeds <map> <n> <stem>` (the fixed
  clock; trusted only where `tools/lab_instruments.json` says, and never
  for that map's listed limits). Replay one tape exactly with
  `argus-mcp match <map> <secs> <run> --seed N`.
- On dm4, use the calibrated stand-in (`argus-mcp standin`) to judge the
  direction of threat changes by kills per minute in sight (#842). Keep an
  interval that spans zero inconclusive. Use actual player tapes when the
  claim is about the measured rate against a person.
- After a session: `argus_lab.py review <stem>` lists the player's marks;
  `argus_gallery.py build <stem>` cuts them for a ruling.
- After editing `src/`, `python tools/argus_build_stamp.py --write`
  (the lab's compile does it for you; `argus_ci.py stamp` checks).

## The loop

| You want | Call |
|----------|------|
| Map brief (items, reach, recipe) | `see what=map name=dm4` |
| Route between items or nodes | `see what=path name=dm4:quad->lg` |
| One control item | `see what=item name=dm4:mega` |
| QC function + callers | `see what=fn name=Argus_HazardSteer` |
| Grep Argus QC | `see what=search name=CONTENT_LAVA` |
| After a QC edit | `experiment map=dm4 duration_sec=30 skill=2` |
| Several maps, one compile | `matrix_experiment` |
| Full-length A/B | `compare_runs log_b=latest` |
| Enforce an ordinary match ladder | `python tools/report_map_intelligence.py <control> <candidate> --native-gates <new-dir> --require-green` |
| Live skill / fraglimit | `tune command="skill 3"` (Windows console injection is supported) |
| Live log without spam | `see what=status` then `since_line=<next_line>` |
| Harvest a human session | `python tools/harvest_session.py --tag vNNN` (FIRST, before any new engine launch - launches truncate qconsole.log) |
| Read the session's demo | `see what=demo name=<stem>` (full-rate named tracks; PVS-culled to the recorder's view) |
| Find saved experiment receipts | `see what=receipts name=failed` or `see what=receipts name=dm2:inconclusive` |
| Directed reach of shipped graphs | `python tools/argus_reach.py [map]` |
| Isolate one behaviour on a generated micro-map | `lab_request request={...}` ([lab scenarios](docs/lab-scenarios.md); the result is isolation-tier until a stock map repeats it) |
| Can this comparison be believed | `python tools/argus_lab.py skeptic <control runs> --vs <candidate runs>` (voids, confounds, each metric against its detection limit) |
| Whose trouble is in this tape | `python tools/argus_lab.py triage <tape>` (names the claim behind each cluster; a fixed cell past its measured allowance reads `regression?`) |
| Which artefacts went stale | `python tools/argus_lab.py stale` (19 Hz or old-graph baselines, stale benchmark pins, refused links still shipping) |
| How human does a tape's movement look | `python tools/argus_humanness.py runs/<tape>.log --profile` (map-matched distance plus SIGNED per-feature gaps; the bare distance says a feature is wrong, never which way) |
| Was that stationary window a chosen pause | `python tools/argus_gait.py runs/<tape>.log` (attributes freezes to this bot's own `hesitate` marker, or to its own open `lift` or `train` hop as a mover wait with how the hop ended (a mover overrun when it outlives the hop); exits 1 on an attributable hesitation failure, and a window with neither is the pre-existing wedge class) |
| Which guard branch deflected a routed bot (wall, lava, void, run-off) | `python tools/argus_guard_replica.py dm4 runs/<tape>.log ...` (offline replay of the physics brink guard over hull 0 on a `scratch1 697` tape; it reports its own recall and false vetoes) |
| What is under a vetoed void, how tight is a seat | `python tools/argus_voidprobe.py dm4 dm2 [--clearance]` (offline hull-0 read of the SHIPPED graph; needs maps_local/<map>.bsp - two gait changes were built on guesses this answers) |
| Which walk links hold a bot for the early switch | `python tools/argus_floorlinks.py dm4 dm2 [--json]` (offline hull-0 replay of `Argus_WalkLineFloored` from each level walk link's own seat; a listed link is a corner that wants an elbow seat, because skipping the test there raised dm4 lava, #905) |
| Is a bot dithering frame to frame | `python tools/argus_wishflips.py runs/<tape>.log` (runs of per-frame wish flips on a `scratch1 697` tape, which the reversal measure misses, #754) |
| Why did it pick that goal | `tune command="scratch1 1"` then grep ARGDBG (scratch1 0 to silence) |
| Walk a link in the REAL engine | `argus-mcp probelinks <map> [limit<=80] [skip]` (`verdicts` names every walked link; refusals persist by endpoint in ARGUS_SRC's argus_nav_<map>.probe.json; teleport_failures need AABB triage on tele maps) |
| Puppet a live match | `argus-mcp client observe|walk|walkrel|impulse <n>` (impulse 101 = 4th bot, 100 = menu, headless 4-player) |
| Full-rotation sweep | chunk probelinks in a detached driver; stop file runs/soak.stop, position in runs/probe_soak_state.json; monitor the STATE FILE, never tail -f a PS-written log |
| Unattended match shift (only when Shane asks) | `argus-mcp soak --maps dm2 --matches N [--parallel 2]` / `argus-mcp cycle <map>` (hard caps; stop via runs/soak.stop) |
| Human attach / deploy | `argus-mcp gui` (you do not drive the browser) |
| Verify spectator-camera code | start a match, then `argus-mcp client impulse 210` - the puppet's ARGLOG stops at the impulse (FrameAll's `cam_active` skip), which proves the camera took the client without a human watching |
| Verify anything `bprint` (chat) | drive the puppet: `argus-mcp client observe <secs>` returns `last_prints`. `bprint` is invisible in a dedicated log, so this is the only headless way to see chat |

To isolate one behaviour, request a purpose-built micro-map instead of
hunting for it in a stock map: `lab_request` (MCP) or `argus-mcp lab-request
<request.json>` takes a structured request (regions, entities by region name,
budgets, `claim_tier: isolation`), compiles it with the pinned ericw-tools and
sends it through navgen, the mill and the registration gate like any stock
map ([lab scenarios](docs/lab-scenarios.md)); registration also needs a
waypoint on every standable floor, because a pocket off the graph skews any
motion measured there. A lab-map result supports an
isolation-tier claim only: a claim that names a stock map must also cite tapes
recorded on that stock geometry, and `argus_ci.py lab` fails one that does not.

Trust `next_steps` on experiment / compare. Do not re-parse ARGLOG.
Lava deaths are hull-0 contents (z < -300 is the no-BSP fallback only).
`learn_hotspots` writes `src/argus_nav_<map>.costs.json`; the next
`nav_generate` inflates those cells. Do not hand-edit generated nav.

Read events for what they ARE. `ARGEVT "<bot> goal <class>"` is
emitted at goal SELECTION, not on pickup - "quad goalled 8 times"
can mean zero touches (on dm4 its quad sits on a rocket-jump ledge:
a 150 s probe recorded three selections and, when instrumented,
*no* artifact pickups at all). The brief's `gl`/goals total counts
goal arrivals and goals invalidated nearby. The per-class map records
selections. `verified_goal_pickups_v1` counts a bot's successful touches
of its own goal on a tape that declares the v1 instrumentation.

Brief fields to trust before reconstructing by hand: hotspot `cause`
(door / plat_column / lava_edge) and `reach_pct` (a routefail
cluster in a directed sink implicates the tested graph only with
build-attributed coverage), `nav_coverage` (provenance and dormant
typed-link families), `item_control` (per-prize clock
tightness), `totals.human` (human tracks are review data, never in
bot bands or gates), and the `WRONG MAP` flag. A refused spawn or a mismatch
between the requested and recorded maps invalidates the comparison. Keep the
raw tape for launch diagnosis.

## Hard rules

- Vanilla QuakeC only. No engine extensions, no file I/O, protocol 15,
  max_edicts 600. The engine is a harness.
- Never hand-edit `src/argus_nav_<map>.qc`. Regen with
  `nav_generate` / `cartograph generate_nav=true` (registers by default).
  Exception class: a SCRIPTED splice of engine-proven links (json and
  QC in lockstep, ladder after) when a fresh regen measurably
  regresses the accumulated graph - the v3.96 islet entry precedent.
  `argus_navgen.py ... --seat-links src/argus_nav_<map>.seats.json` is
  that splice for seats and walks: coordinates in, beeline_ok enforced,
  indices and slots kept, regions and tactics rebaked. Mind the 48u
  early waypoint switch on void-edged corners (dm3, docs/navmesh-experiment.md);
  `tools/argus_floorlinks.py <map>` lists links whose own line fails the floor test.
  Use `python tools/argus_turnsim.py audit <map> --fwd A ELBOW B` to check how a bot
  turns, and `search <map> --fwd A XELBOW B` to rank replacement seats. Verify
  the chosen legs in navgen and in the engine. See the
  [turn simulator guide](tools/README.md#25-argus_turnsimpy).
  The proper path is still the sidecar files (probe.json convictions,
  proven.json entries, seats.json seats, walks and cuts) consumed at the
  next real regen.
- One compiler at a time. Record the tree state on every A/B log.
- The lab runs at the played rate: every normal match passes
  `+sys_ticrate 0.0139`, about 70 frames a second. Express rates per
  second against `frametime`, sub-step stiff calculations, and measure
  cadence rather than assuming it. `sys_ticrate` gates the dedicated
  main loop. The old default recorded about 19 Hz, unlike played
  sessions at about 71 Hz. A guard like `if (frametime < 0.09)` fires
  on every normal lab frame. Deliberate slow studies set
  `sys_ticrate 0.1` as a separate arm. Never compare two tick classes.
- Refuted rules are registered in `tools/refuted_claims.json`, and
  `python tools/argus_ci.py refuted` fails when tracked text, or the
  local CLAUDE.md when present, restates one as current. When a change shows a recorded rule is wrong, add an
  entry in the same change, and keep any historical mention by saying
  "refuted" in its paragraph. Restoring text from history is how a
  corrected rule comes back.
- ONE TAPE SETTLES NOTHING on a movement question. A control tape of
  byte-identical shipped code ran dm2 stalls 31 and then 63, with one
  grate-room cell swinging 12 to 35; dm4 lava ranged 4 to 11 across a
  single session. Judge on two maps or against a control, and be
  aware that a change can survive its own single-tape bisect and
  still be convicted by the aggregate (that is exactly how #54 and
  #91 were caught).
- Base files have a scope rule: touch them when
  the BOT path needs it, or when the code contradicts its own intent
  and the fix is safe. Stock id behaviour that merely differs from a
  preference is out of scope - every baseline was measured under it.
- Metric boundaries are real: do not compare goal, engagement, raw
  death-event, distance or speed counts across incompatible counters
  or tape eras. Use the lab's gates and the tracked changelog history
  to establish compatibility. Human tracks are review data, never
  bot bands or gates.
- Use Australian English and sentence case headings. Do not introduce
  em dashes or en dashes in prose, comments, output or commits;
  `argus_ci.py dashes` checks prose, code, workflows and config.
- Frozen study inputs stay frozen. A file whose SHA-256 a registered
  protocol records is evidence, not a dependency: never bump it, and
  never merge a bot pull request that does.
  `tools/requirements-perception-cohort.txt` is one (both perception
  cohort protocols assert it), so Dependabot ignores it. CI installs a
  hash-locked copy, `.github/requirements/perception.txt`, and
  `argus_ci.py pins` fails if the two ever name different versions.
- Workflows follow the rules in CONTRIBUTING.md's
  [what CI checks](CONTRIBUTING.md#what-ci-checks): SHA-pinned actions,
  no persisted checkout credentials, expressions passed through `env:`,
  job timeouts, pinned runner images. Run `actionlint` and
  `zizmor --persona pedantic .github` before pushing a workflow
  change; the `lint` workflow gates on both. `main` takes changes only
  through pull requests that pass the required checks.

## Pull requests and the changelog

- A change adds a fragment under `changelog.d/`, as CONTRIBUTING.md
  says, and names its issue. A change to tests, fixtures or test data
  alone needs no entry. If no one can notice a change, label the pull
  request `no-changelog` instead.
- Write the title, the body and every commit message as the maintainer:
  first person, short sentences, everyday words. No em or en dash, no
  co-author or generated-by line, and no tool or model name. The squash
  merge takes the title and the commit messages, so they land on `main`.
- Put `Fixes #n` in the body for each issue the change closes. Record
  each choice you made yourself under "Decisions" in the body, with the
  reason.
- Before you push, run `python tools/argus_pr.py`. Add
  `--title "..." --body-file pr.md` to check the pull request text too.
  The `pull requests` workflow runs the same two checks, `changelog entry`
  and `pull request text`, on every pull request, and again when its text
  or labels change.

## Issues and labels

An issue closes in one of two ways only:

1. `Fixes #n` in a pull request closes it when the pull request merges.
2. The owner adds `close-ok` to an issue that carries a close proposal.
   Triage then closes it.

Never close or reopen an issue on your own judgement, even when it looks
done, duplicated or obsolete. Comment the reason and a draft close
comment, starting with "Close proposal.", and leave the issue open.

| Label | Meaning |
|-------|---------|
| `keep-open` | The owner decided that the issue stays open. Never propose a close. The `keep open` workflow reopens it if it is closed; the owner removes the label first. |
| `close-ok` | The owner approved the close proposal on the issue. |
| `needs-owner` | Waits on a decision that only the owner can make. |
| `agent-ready` | Triaged, and clear enough to build without questions. |
| `no-changelog` | On a pull request: no one can notice the change. |

## Working without a person watching

- Several agents work in this repository at once. Work on a branch in a
  worktree of your own. Never commit on `main`, never switch the branch
  of a checkout you share, and check the branch in the same command as
  `git commit`.
- Do not stop to ask about something you can decide. Take the choice
  that is easiest to undo, do it, and record it with the reason under
  "Decisions" in the pull request body.
- Only the owner decides these: installing a gameplay binary
  (`game/argus/progs.dat`, `engine/argus/progs.dat` or the installed lab
  copy), an unattended match shift, a release tag, taking up a parked
  plan, a repository setting, spend, a close and a deletion. Put the
  decision on the issue as one question with your recommendation, add
  `needs-owner`, and go on with other work. A pull request that waits on
  such a decision carries `needs-owner` and has auto-merge off.
- Before you finish, leave no uncommitted work, no stray worktree and no
  unpushed commits.

## Human wizard

```
argus-mcp gui
```

Localhost (`127.0.0.1:7420`) for attach / generate / compile /
install / restore. Shows the nav PNG and the cartograph brief.
Compile writes `backups/<stamp>/` first. Agents still use `see`
and `experiment`, not the browser.

## If the MCP server is not connected

Say so in the first reply. Use the tracked
[lab setup and workflow](docs/lab-workflow.md), not a guessed engine
command. A local handoff may add installation details. On Windows, qconsole.log lands
in the process working directory; launch needs `-condebug` and
`+developer 1` or the tape is empty.

## Where the rest lives

- CONTRIBUTING.md: portable engineering constraints and focused checks
- CLAUDE.md: optional ignored local handoff; CLAUDE-history.md holds the older handoffs
- tools/argus_mcp/README.md: operator guide for every tool, with
  the lab-loop and mill flow charts
- README.md: the public face: features, quick start, map table,
  telemetry grammar
- CHANGELOG.md: current changes and links to tracked historical notes
