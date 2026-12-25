---
name: verification-planner
description: Choose and run proportional verification after a change, audit test coverage or diagnose a misleading green result.
---

# Verification Planner

Identify the changed contract and its highest-cost observable failure. Select the least expensive check that exercises that failure. Record revision, environment, seed or fixture, command, matched count, failed count and evidence path.

| Change | Minimum useful evidence |
|---|---|
| Documentation | Resolve relative links and compare claims against executable behaviour |
| Local code | Build the affected target and run focused tests with a positive match count |
| Shared state | Full affected suite, old record load, deterministic replay or repeated inputs |
| Network | Host plus client, late join or reconnect, matching committed state |
| Appearance | Real renderer, narrow and wide layouts, empty and crowded states, input check |
| Tuning | Fixed seed baseline, swapped sides, spread and outliers |
| Performance | Comparable hardware and workload, warm-up, sample count, tails, excluded frames |
| Release | Launch the packaged artifact in a clean environment |

Set a budget before you start. A visual or text change gets a look at the running game and the checks of that area, not the full suite. Shared simulation, saves and network code get the full suite once, at the end. When checking has taken longer than making the change, stop and say what is still unproven instead of running more. Tell the director when a check will hold up their next test, and let them play in the meantime.

A green test can't see an ugly result. For anything visible, open the capture and compare it with the request before you report the count.

Fail on zero matched tests, stale logs, unexpected skips or mismatched revisions. Distinguish an unavailable check from a pass. Report contamination by background work. Keep an explicit list of untested interactions.

Reuse a passing result when revision, inputs, environment and covered risk still match. Repeat for a changed dependency, suspected flake, required gate or a planned sample. State what another run can resolve. For visual disputes, compare matched frames and input traces. Reproduce a conflicting review claim independently before changing the verdict.

Example request: Choose the cheapest check that would catch a duplicate reward on retry.

Field check: Would the same check fail if the reward were granted twice?
