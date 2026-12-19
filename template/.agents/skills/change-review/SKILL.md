---
name: change-review
description: Review a proposed change, patch or branch for regressions and missing evidence before integration.
---

# Change Review

Start from the merge base. Read the intended outcome, current contract, relevant decisions and changed files. List shared writers and local edits to preserve. Trace one normal path and one failure path across boundaries from input through persistence to display.

1. For state changes, ask who writes, when a retry repeats the action, what is serialized and how earlier records load. Compare two clients with reversed insertion order and identical input if ordering affects decisions.
2. For data or configuration, load one minimal valid and one malformed record through the actual reader. Check that defaults preserve existing behaviour.
3. For presentation, test selection, empty state, overlap, focus loss and resizing on a real surface. Verify that hidden content cannot consume input.
4. Rank reproducible findings by consequence. Give file and line, precondition, observed outcome, expected outcome and smallest regression test. Mark hypotheses as such. Avoid restating the diff.
5. Recheck fixes at the final revision. Report what passed, what remains untested and any merge conflicts. Never infer approval from a clean build.

Example request: Review the latest patch for one normal path and one failure path. Keep the tree unchanged.

Field check: If the action fails halfway through, what did the player lose or keep?
