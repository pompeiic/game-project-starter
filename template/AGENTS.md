# Project working agreement

Record the build, focused test, full test and local run commands here on first use. Verify them in a clean checkout before calling them supported.

Read docs/intent.md for the target and docs/status.md for current behaviour. Check docs/decisions.md before revisiting a constraint. Identify the owner of shared files and coordinate parallel writers. Preserve local changes.

Keep secrets, private evidence and generated output out of source control. Isolate external calls behind a testable boundary. Validate external data on read. Give persistent data a version and a migration test. Make retries safe.

Before integration run the smallest checks that exercise the failure. Report the exact revision, command, positive test count, remaining risk and rollback. Update current behaviour with the change. Record consequential decisions separately.
