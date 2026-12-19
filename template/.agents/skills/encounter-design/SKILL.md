---
name: encounter-design
description: Design or diagnose enemy composition, attack pressure, boss phases, target choices and counterplay. Use when otherwise functional enemies create unfair bursts or long idle periods.
---

# Encounter design

Describe what the player knows, which choice matters and what punishes a wrong choice. Start with one seed, spawn layout, player kit and difficulty. Keep the same inputs for comparison where possible.

## Reconstruct the danger

- For each participant mark detection, approach, warning visible to the player, last tracking update, commitment, threatened area, hit and recovery. Include projectiles already in flight and hazards left by a previous phase.
- Draw the safe routes at commitment. Consider stamina, action lockout, camera, actual travel time and blocking geometry. A gap that requires a locked ability cannot teach the basic response.
- Distinguish an AI waiting for permission from one stuck on a path or playing the wrong pose. In Unreal inspect the selected pawn's controller focus, movement request, path, active decision and actual attack timeline. Use the Gameplay Debugger when available.

## Choose the smallest intervention

For synchronized damage, compare staggering starts with constraining concurrent commitments per target. If using reservations, return them on death, interruption and target loss. Account separately for lingering danger. For dead time, check whether survivors can reach the player before increasing spawn rate. Preserve intentionally different enemy roles.

Retest the original overlap and one plausible exploit, such as circling behind cover or forcing a phase change mid-attack. Report the first viable response, any unavoidable damage and any new period when all threats stall.

Example request: Two melee enemies and a sniper hit together as I leave cover. Check whether there is a readable escape.

Field check: When the first warning becomes visible, which legal movement or defense still avoids the overlapping attacks?
