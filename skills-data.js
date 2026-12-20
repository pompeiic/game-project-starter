window.starterSkills = [
  {
    "name": "game-quality-audit",
    "title": "Game quality audit",
    "category": "Direction",
    "description": "Independently assess the player experience for a milestone, demo or current build. Use for a read-only quality review across features or a prioritized polish assessment.",
    "prompt": "Audit the demo from the title screen through the first defeat and retry. Rank the biggest risks to a new player.",
    "check": "Starting from the default menu, can a player reach a meaningful decision, see what went wrong and try another approach?"
  },
  {
    "name": "vertical-slice",
    "title": "Concept and vertical slice",
    "category": "Direction",
    "description": "Turn a new game idea or milestone into a focused playable proof. Use for concept direction, a short prototype plan, scope cuts and deciding whether to expand a feature.",
    "prompt": "We have a weekend to prove that swapping combat styles is fun. Define a playable slice and the decision it should settle.",
    "check": "If the most expensive art and progression rewards disappear, what observable choice still makes this prototype worth another attempt?"
  },
  {
    "name": "game-coordinator",
    "title": "Game coordinator",
    "category": "Direction",
    "description": "Coordinate game production work from ordinary director requests in Studio Desk or chat. Automatically route ready work to leads across eligible machines, queue conflicts, track progress and report back. Use for multi-goal requests, scheduling, integration and status.",
    "prompt": "The enemy windup passed its timing check, but players still miss the dodge. Coordinate a focused review.",
    "check": "Can the reviewer name the first readable warning frame and the last accepted input on the same recorded attack?"
  },
  {
    "name": "research-before-implementation",
    "title": "Research before implementation",
    "category": "Direction",
    "description": "Research best practices before implementing game features, fixes, refactors or tooling. Verify project constraints and engine support, compare approaches and define a test. Use especially for Unreal Engine architecture, performance and repeated playtest issues.",
    "prompt": "Compare native root motion with motion warping for a dodge with fixed reach. Check what the build uses first.",
    "check": "Which measured result would change the recommendation?"
  },
  {
    "name": "game-controls",
    "title": "Game controls",
    "category": "Play",
    "description": "Trace lost, repeated or sticky actions through bindings, input buffering, focus, remapping and device changes. Use when an action behaves differently by device, menu state or timing.",
    "prompt": "Holding heavy while opening Pause sometimes fires a second shot on resume. Trace the extra activation.",
    "check": "Hold a bound action, open a menu, release inside it and return. Does gameplay resume in the intended state without an extra activation?"
  },
  {
    "name": "game-feel",
    "title": "Game feel",
    "category": "Play",
    "description": "Diagnose weak, delayed or misleading moment-to-moment feedback in attacks, movement, blocks, pickups and other interactions. Use for the timing and interaction of pose, camera, sound and effects.",
    "prompt": "The heavy attack feels no stronger than a jab. Find the missing beat without changing damage or recovery.",
    "check": "Can you tell a clean hit, a blocked hit and a miss apart at normal speed with camera shake off?"
  },
  {
    "name": "encounter-design",
    "title": "Encounter design",
    "category": "Play",
    "description": "Design or diagnose enemy composition, attack pressure, boss phases, target choices and counterplay. Use when otherwise functional enemies create unfair bursts or long idle periods.",
    "prompt": "Two melee enemies and a sniper hit together as I leave cover. Check whether there is a readable escape.",
    "check": "When the first warning becomes visible, which legal movement or defense still avoids the overlapping attacks?"
  },
  {
    "name": "level-design",
    "title": "Level design",
    "category": "Play",
    "description": "Plan or review playable spaces, traversal routes, collision, cover, landmarks and camera clearance. Use for greyboxes, combat arenas and final environment passes.",
    "prompt": "Review the training room for misleading cover and places where the chase camera loses the player.",
    "check": "Can you take the same route in both directions without an invisible snag, camera cut or unexpected exposed flank?"
  },
  {
    "name": "onboarding",
    "title": "Onboarding",
    "category": "Play",
    "description": "Design or audit first-use teaching, contextual hints and player recovery from confusion. Use for tutorials, unfamiliar abilities, repeated failed attempts or prompts that linger.",
    "prompt": "New players keep seeing “Need a clear path” but cannot work out how to trigger the attack. Improve that first lesson.",
    "check": "After the hint disappears, can a first-time player perform the action in a different location without another prompt?"
  },
  {
    "name": "loading-recovery",
    "title": "Loading and recovery",
    "category": "Play",
    "description": "Diagnose slow startup, stalled transitions, checkpoint errors, retries and stale state after reload. Use for time to control and reliable recovery from failure.",
    "prompt": "After retry the HUD appears immediately but movement is blocked for several seconds. Find the wait and check for duplicate state.",
    "check": "From Retry, when does the first legal movement change the player position, and is the restored inventory correct exactly once?"
  },
  {
    "name": "visual-readability",
    "title": "Visual readability",
    "category": "Presentation",
    "description": "Review whether players can identify threats, allies, objectives or action outcomes through overlapping world art, effects and HUD. Use when important cues disappear or point to the wrong subject.",
    "prompt": "Check whether players can still identify the ranged attacker when a melee enemy crosses the reticle.",
    "check": "Pause just before commitment. Can you identify the source, danger area and required response without relying on colour alone?"
  },
  {
    "name": "game-ui-ux",
    "title": "Game UI from the first pass",
    "category": "Presentation",
    "description": "Design, implement and review a game’s first playable UI. Use from the first UI brief or v1 request through menu, settings, HUD, controller navigation, mockup and style guide work.",
    "prompt": "Check why closing the inventory on a controller sometimes fires the equipped action.",
    "check": "Hold confirm as a modal closes, then release and press again. Which action receives each edge?"
  },
  {
    "name": "game-animation",
    "title": "Game animation",
    "category": "Presentation",
    "description": "Author or diagnose character movement, attack timing, retargets, foot sliding, action blends and traversal transitions. Use when an animated pose, contact or direction disagrees with player input, AI or movement.",
    "prompt": "The roll lands before the character stops moving. Find the first frame where they disagree and test a fix against a wall.",
    "check": "Track the planted foot against one mark on the floor from contact through the return to steering. Does it stay on the mark while the body turns?"
  },
  {
    "name": "game-vfx",
    "title": "Game VFX",
    "category": "Presentation",
    "description": "Design, prototype, implement and profile gameplay effects, trails, particles, surfaces and impact cues. Covers original stills and motion studies, optional Nano Banana and Muse references, surface impacts, UE5 playback and Niagara checks.",
    "prompt": "Use the approved ice volley as a reference. Make each shard readable from the gameplay camera and give armour, stone and water distinct impacts without changing the hit count.",
    "check": "Cast at a moving enemy, a wall and bare ground. Does the burst touch the visible surface on the right frame? Can you see the next attack through the debris?"
  },
  {
    "name": "game-vfx-reviewer",
    "title": "Independent VFX review",
    "category": "Presentation",
    "description": "Independently review an effect against the chosen reference, prior treatment and rendered gameplay. Use for visual sign-off requests, disputed timing, readability and follow-up comparison. Review only.",
    "prompt": "Compare the approved ice volley with a real cast at a moving target. Find the first frame where the visible contact or threat area disagrees with gameplay.",
    "check": "Watch a hit, an empty patch and a cancellation with the HUD on. Which enemy was affected, where did the burst start and when was it safe to move?"
  },
  {
    "name": "game-audio",
    "title": "Game audio",
    "category": "Presentation",
    "description": "Design or diagnose gameplay sound, spatial cues, mix priorities, sample libraries, MetaSounds, scratch dialogue, repeating voices and transitions. Use when a sound is missing, masks a warning, doubles or survives an action.",
    "prompt": "The warning is audible in a duel but disappears during a crowd fight. Find out whether it was dropped or masked.",
    "check": "When the loudest ability overlaps a warning, can you hear its onset and identify the correct direction without losing the attack sound?"
  },
  {
    "name": "frame-pacing",
    "title": "Frame pacing",
    "category": "Testing",
    "description": "Investigate uneven motion, hitches and input stalls despite a good average frame rate. Use for frame timing, CPU and GPU bottlenecks, presentation cadence and performance comparisons.",
    "prompt": "Strafing while casting looks jerky at 120 Hz. Decide whether the renderer stalls or the pose skips.",
    "check": "At the first visible hitch, did frame delivery pause or did a transform repeat while frames continued to arrive?"
  },
  {
    "name": "playtest-triage",
    "title": "Playtest Triage",
    "category": "Testing",
    "description": "Investigate a player report, intermittent bug, performance complaint or discrepancy between a capture and telemetry.",
    "prompt": "Players seem to leave after the tutorial bridge. Check whether they actually failed the jump.",
    "check": "Of the players observed reaching the bridge on this build, how many completed it, took another route, retried or have an unknown outcome?"
  },
  {
    "name": "change-review",
    "title": "Change Review",
    "category": "Testing",
    "description": "Review a proposed change, patch or branch for regressions and missing evidence before integration.",
    "prompt": "Review the latest patch for one normal path and one failure path. Keep the tree unchanged.",
    "check": "If the action fails halfway through, what did the player lose or keep?"
  },
  {
    "name": "verification-planner",
    "title": "Verification Planner",
    "category": "Testing",
    "description": "Choose and run proportional verification after a change, audit test coverage or diagnose a misleading green result.",
    "prompt": "Choose the cheapest check that would catch a duplicate reward on retry.",
    "check": "Would the same check fail if the reward were granted twice?"
  },
  {
    "name": "unreal-regression",
    "title": "Fast Unreal regression checks",
    "category": "Testing",
    "description": "Select, run and verify fast Unreal Engine regression checks after changes to code, gameplay, tools or content. Use for local iteration and overnight coverage. Keep release qualification separate.",
    "prompt": "Plan the smallest regression check for this animation change. Show the selected jobs before building.",
    "check": "Did the intended path actually run and return a positive count on this revision?"
  },
  {
    "name": "asset-pipeline",
    "title": "Asset Pipeline",
    "category": "Production",
    "description": "Generate, review, import or update game or creative assets while preserving source provenance and existing approved versions.",
    "prompt": "Audit this character import for scale, pivots, grip and licensing before it replaces an approved version.",
    "check": "Does the imported model match its reference next to a player at gameplay distance?"
  },
  {
    "name": "dev-journal",
    "title": "Development journal",
    "category": "Production",
    "description": "Document the game's development from first idea to release as an illustrated journal in docs/journal - milestones, features, decisions, playtests, art passes, setbacks and releases, with before/after images. Use after a merge that changes what players see, when a milestone, playtest round or release finishes, after a big decision or change of direction, when starting the journal in an existing project (backfill from history), and when asked for a devlog, making-of, postmortem or development story.",
    "prompt": "Summarize this week's playtest changes using one before and after comparison.",
    "check": "Can a reader see the effect of the change and identify the tested build?"
  },
  {
    "name": "disk-cleanup",
    "title": "Disk cleanup",
    "category": "Production",
    "description": "Free disk space on every machine that works on this project - old agent workspaces (git worktrees), autosaves, staged builds, old release builds, screenshots, logs and crash dumps - with a daily scheduled run. Use when a disk is filling up, a worktree can't be created, when setting up a new machine for the project, or when asked to clean up workspaces or old files.",
    "prompt": "List the largest rebuildable outputs. Give me a dry run and protect the only copy of each recording.",
    "check": "Could this folder contain an original, a linked asset or the last evidence of a reported issue?"
  },
  {
    "name": "release-readiness",
    "title": "Release Readiness",
    "category": "Production",
    "description": "Prepare or audit a package, smoke test, upload or publication and verify exactly which artifact would be delivered.",
    "prompt": "Verify that players returning from the last public build can load progress and recover if the upgrade fails.",
    "check": "Can the candidate load a disposable copy of a supported old save twice and can the documented restore path recover the original state?"
  }
];
