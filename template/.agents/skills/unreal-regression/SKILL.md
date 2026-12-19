---
name: unreal-regression
description: Select, run and verify fast Unreal Engine regression checks after changes to code, gameplay, tools or content. Use for local iteration and overnight coverage. Keep release qualification separate.
---

# Fast Unreal regression checks

Start with the project's working agreement and existing launch scripts. Name the user-visible failure, the smallest check that can reproduce it and the exact revision under test. Choose the fastest check that still exercises the changed path.

## Select the work

1. Inspect the base revision, staged and unstaged diffs, renames and new files. Include consumers of shared headers, configuration and assets. Inspect the proposed plan before running it. Widen an ambiguous selection to a smoke test of the affected game loop.
2. Run pure rules in existing native fixtures first. Cache executables using compiler, flags and transitive headers. Run the assertions every time. For a report-reader change, replay one good recording and a corrupt control locally first.
3. Use the project's own runner. If the checkout documents a `Test.cmd` with `--plan`, inspect `.\Test.cmd --plan`, then use `.\Test.cmd` or `--only` with the listed job names. If it provides `Scripts/test.ps1 -Filter`, select real automation names from the repository and give each run a fresh report tag where supported. Verify a positive count for every intended group. Both examples require a project-provided runner.
4. Build once per target and revision. Reuse prepared content until the source, dependencies, engine, module or content changes. Run independent projects concurrently. Check for conflicts only when jobs share an editor session or write the same files. Leave unrelated processes alone. On separate machines partition the same frozen plan and reconcile results by revision, job and configuration.

## Share startup only when state can be reset

Group compatible checks in one unattended process. Use a fresh world and disposable player for each scenario. Verify the reset in the log. World travel can retain the game instance, console variables, static caches and loaded assets. Put transient mutations last and end the process. Separate incompatible plugin sets, frame rates, renderers, input modes, persistent state and crash tests. Compare the ordered check names and meaningful outcomes with fresh launches before adopting a batch.

Use headless execution for simulation when the project supports it. Keep required plugins and the real renderer for lighting, materials, animation presentation, HUD and capture. Start with named keyframes at onset, contact, recovery and cleanup. Capture a short continuous interval for timing, interpolation or flicker. Measure performance separately from image writes.

## Keep failures visible

Record revision, dirty inputs, build identity, test names, mode, evidence paths and counts. Check exit status, engine errors, a final completion marker, duplicates, missing tests and unchanged player files. A timeout, stale report or zero matches cannot pass. Preserve the first failure. Fix a stale fixture by exercising the current production contract, keeping the original assertion.

Measure build, setup and execution time separately. Compare identical workloads on the same machine and disclose the number of samples. Reserve the full matrix for agreed integration or overnight runs with disk and time limits. Continue independent checks after a study fails, retain a failing overall result and stop on unsafe setup. Report untested modes explicitly.

Example request: Plan the smallest regression check for this animation change. Show the selected jobs before building.

Field check: Did the intended path actually run and return a positive count on this revision?
