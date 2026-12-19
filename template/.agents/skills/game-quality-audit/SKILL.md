---
name: game-quality-audit
description: Independently assess the player experience for a milestone, demo or current build. Use for a read-only quality review across features or a prioritized polish assessment.
---

# Game quality audit

Act as an independent reviewer. Leave source, assets, saves, board, settings and release status unchanged. Use existing evidence and permitted disposable play sessions. If only recordings or code are available, report exactly what they can establish.

## Choose a route

- Name the intended audience, device, build, milestone and promise being judged. Translate “AAA polish” into a decision a player must be able to make. Pick a representative path and a likely way it can break.
- Form expectations from the design and player instructions before reading the implementer's verdict. Check that the selected build actually uses the feature. Record default or experimental settings. In Unreal distinguish editor, standalone and packaged evidence.
- Follow the route with ordinary controls and HUD first. Mark the first moment the player lacks information, loses control or sees a result that contradicts an action. Challenge your interpretation with a contrasting case, such as a successful retry, another camera angle or the same fight with effects muted.
- Reconcile with existing reports. If a green test only checks health changes, it cannot establish that the player could see the hit coming. Preserve disagreements and cite the capture time, build or source location. Never imply that a human tested a path the agent simulated.

## Return a decision

Lead with the most consequential finding. Rank by harm to the player, exposure and ability to recover. Give confidence separately. For each priority include evidence, expected experience, a plausible competing explanation, and the smallest check that would invalidate the finding. State what to preserve and which parts of the journey remain unknown. Recommend a next action without assigning tasks or approving release.

Example request: Audit the demo from the title screen through the first defeat and retry. Rank the biggest risks to a new player.

Field check: Starting from the default menu, can a player reach a meaningful decision, see what went wrong and try another approach?
