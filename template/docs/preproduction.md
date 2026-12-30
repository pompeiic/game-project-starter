# M0 · Pre-production

## 1. Audit tools and existing prototypes

Record engine, editor and build tools in docs/status.md. Identify reusable projects, missing sources and ownership before modifying them.

## 2. Verify project folder, Git and LFS

Confirm the root, Git status and git lfs env. If private GitHub setup was selected, check origin, visibility and the remote main commit. Review ignores and binary tracking before committing assets. Keep credentials and private evidence local.

## 3. Establish the coordinator workflow

Read AGENTS.md and use the game-coordinator skill to route requested work automatically and report results here. Agree who approves scope, who maintains the board and what evidence closes a card. Record the handoff in docs/status.md.

## 4. Consolidate design references

List sources and lessons in docs/references.md. Flag inaccessible material and distinguish proposals from decisions.

## 5. Draft GDD v0.1 with the creative director

Interview one topic at a time. Capture the fantasy, core loop, pillars, systems, exclusions and open questions in docs/gdd.md. Review the draft with the director.

## 6. Research how games like this are built

Use the game-foundation skill for the three to five core mechanics in docs/gdd.md. Learn how good games solve them, then look for built-in engine systems, official samples and very well-known frameworks that already do it. Try the best candidate small and separate from the game. Fill docs/foundation.md and show the director one question: what we use, what we build ourselves and why. No gameplay code before that.

## 7. Choose architecture and prototype scope

Build on docs/foundation.md. For Unreal, decide modules and feature folders with the unreal-code-structure skill and the Content folders with asset-organization. Record engine, target, constraints, alternatives and rationale in docs/decisions.md. Name the biggest risk to the fun, the smallest grey box that tests it and what stays out.

## 8. Break M1 into testable tasks

Write the player actions, expected results and failure criteria in docs/verification.md. Split M1 into ordered cards with owners and evidence. Review scope before implementation.
