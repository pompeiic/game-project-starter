---
name: release-readiness
description: Prepare or audit a package, smoke test, upload or publication and verify exactly which artifact would be delivered.
---

# Release Readiness

Identify the requested stage and destination. Treat packaging, smoke testing, upload and public promotion separately. Read the execution order of hooks, symbol uploads and telemetry before assuming a skip flag is offline.

- Record commit, configuration, target, toolchain, content fingerprint and checksums from the artifact manifest. If the checkout moved, report both revisions. Reject missing or inconsistent identity.
- Inspect executable, required content, crash support and symbol archive. Check for development configuration, local credentials and store test files.
- Launch the packaged executable. Exercise startup, a representative session and persistence. Check logs and one visual sentinel that previously failed in packaging. Require fresh evidence from this build.
- For offline verification, disable all external hooks and test with stub uploaders that fail on invocation.
- Only perform authorized distribution steps. Verify destination, uploaded ID and branch visibility. Record rollback artifact and smoke results before promotion. Report the last completed stage and any pending action.

## Field exercise for an update

Example request: Verify that players returning from the last public build can load progress and recover if the upgrade fails.

Field check: Can the candidate load a disposable copy of a supported old save twice and can the documented restore path recover the original state?

For persistence changes, preserve an untouched backup. Exercise migration, a safe simulated interruption and recovery on disposable copies. Verify the actual packaged build ignores development-only shortcuts or test grants. Check one unaffected route and record save compatibility separately from binary rollback. In the handoff, describe the player-visible change, known limits and any recovery steps in plain language. Keep publication a separate authorized action.
