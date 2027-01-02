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
    "name": "game-foundation",
    "title": "Game foundation",
    "category": "Direction",
    "description": "Research how comparable games solve the core mechanics and which built-in engine systems, official samples and well-known frameworks already do it, before a grey box, first playable, new genre or big new mechanic is built. Use for \"make a racing game\", \"add vehicles\", \"we need an inventory\" and any request that would start a system from nothing.",
    "prompt": "We want to make an arcade racing game with drifting. What should we build on?",
    "check": "For every core mechanic, can you name what already exists, why you use it or not, and the trial that would have proved you wrong?"
  },
  {
    "name": "vertical-slice",
    "title": "Concept and vertical slice",
    "category": "Direction",
    "description": "Turn a new game idea or milestone into a focused playable proof. Use for concept direction, a grey-box prototype in Three.js or the game engine, a short prototype plan, scope cuts and deciding whether to expand a feature.",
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
    "name": "agent-briefs",
    "title": "Assignments that fit the model",
    "category": "Direction",
    "description": "Write the assignment for another agent so it fits the model that will do the work - goal, limits, proof, and a few lines for that model's known habits - and choose how hard it should think. Use before starting or messaging any agent, when an agent over-tests, stops too early or asks too much, and when a new model version arrives.",
    "prompt": "Our agents test everything five times and then stop to ask me. Fix their assignments.",
    "check": "Give the same small job twice, once with the lines and once without. Does it still pass the hidden check, and what did it stop doing?"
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
    "name": "project-rules",
    "title": "Project rules that get read",
    "category": "Direction",
    "description": "Keep a project's agent instructions (AGENTS.md, CLAUDE.md) short enough to be read and followed. Use when agents forget agreed rules, when the file grows past 20 KB, after a milestone, or before adding another section to it.",
    "prompt": "Our agents keep ignoring things we agreed on. Clean up AGENTS.md without losing anything.",
    "check": "Start a new session and ask for the three rules that matter most for a change in one area. Does it name them without searching?"
  },
  {
    "name": "director-requests",
    "title": "The director's list",
    "category": "Direction",
    "description": "Keep every wish, complaint and decision from the director in one list until it is done or dropped, so nothing gets lost in a chat. Use on every message with a request, before every final report, when a chat is long, restarted or handed over, and when the director asks what is still open.",
    "prompt": "What did I ask for that never got done?",
    "check": "Pick a message with four wishes from last week. Can you find all four in the list, each with a state that is true today?"
  },
  {
    "name": "feedback-to-rules",
    "title": "Say it once",
    "category": "Direction",
    "description": "Turn the director's feedback into a rule for all similar work, with a measurement or a comparison picture that catches the fault before they see it again. Use when they reject or correct something, when a complaint comes back, before you show new work of the same kind, and to clean up the rules.",
    "prompt": "I keep telling you the feet slide. Make sure I never have to say it again.",
    "check": "First verify the rule privately on rejected and approved work. Before sharing it, try two invented examples without private context. Does the same check fail one and pass the other?"
  },
  {
    "name": "director-review",
    "title": "Show it, then ask",
    "category": "Direction",
    "description": "Put a question, a result or a picture of running work in front of the director in Studio Desk, with images and videos next to each other. Use whenever you need a decision, offer variants, have something visible to judge, or work longer than half an hour on something that can be seen.",
    "prompt": "I made three versions of the explosion. Get the director's choice.",
    "check": "Cover the text. Can someone who doesn't know the project tell what they are choosing between and what differs?"
  },
  {
    "name": "animation-key-poses",
    "title": "Animation from key poses",
    "category": "Motion",
    "description": "Create a new character clip or move set from key poses when no suitable clip exists, with an agent posing the rig in Blender or a script. Use for signature attacks, weapon moves, climbing, gestures and full-body actions with exact contacts. Use character-motion-capture for footage and game-animation for faults in the running game.",
    "prompt": "Our hammer hero needs an overhead slam of his own. No pack has one that fits. Make it and show me the poses first.",
    "check": "Without sound or effects, can someone who hasn't read the brief name the move and point at the frame of the blow?"
  },
  {
    "name": "character-motion-capture",
    "title": "Character motion capture",
    "category": "Motion",
    "description": "Plan or process original character motion from videos, compare pose estimates, retarget performances to project skeletons, and diagnose elbow, prop or foot contact problems before Unreal integration. Use for motion capture and clip authoring. Use game-animation for runtime movement and graph debugging.",
    "prompt": "Plan a two-view capture of a heavy lift. Check that the clips agree before fitting the rig.",
    "check": "Do the two views agree on which foot plants first, the instant of contact and the length of the prop?"
  },
  {
    "name": "animation-reference-matching",
    "title": "Match animation to reference",
    "category": "Motion",
    "description": "Align a performance with video and measure or correct pose, silhouette, phase and trajectory differences. Use for closer reference matching after capture or manual animation.",
    "prompt": "The new aim looks right in profile but wrong from behind. Trace which source was baked and compare it with the original.",
    "check": "At identical event times, which joint improved in one view and got worse in another?"
  },
  {
    "name": "animation-biomechanics",
    "title": "Joint stability and load",
    "category": "Motion",
    "description": "Diagnose implausible limb bends, axial twists, stance, weight transfer and load-bearing poses in character animation. Use when joint paths or balance look wrong even if the endpoints are correct.",
    "prompt": "A two-handed carry hits the sockets but the elbow snaps outward. Isolate pole, reach and skinning errors.",
    "check": "Does the bend stay on the same side of the limb axis through extension, including between keys?"
  },
  {
    "name": "animation-prop-interaction",
    "title": "Hands and prop contact",
    "category": "Motion",
    "description": "Fit a rigid prop to one or two hands, refine finger and shoulder contact, and diagnose grip drift, sliding, mesh intersections or misplaced release timing.",
    "prompt": "Compare the old two-handed grip with the new one. Test whether the handle or the wrist is causing the gap.",
    "check": "When the tool is scaled to its equipped size, can thumb and fingers oppose each other without collapsing the wrist?"
  },
  {
    "name": "animation-curve-polish",
    "title": "Animation curve polish",
    "category": "Motion",
    "description": "Remove jitter, abrupt changes and loop seams while retaining intentional impact, weight, cadence and motion range in animation curves.",
    "prompt": "Smooth a stuttering run while preserving its push-off, speed and time in the air.",
    "check": "Does the filtered correction keep the original planted interval and peak lift on both sides of the seam?"
  },
  {
    "name": "animation-secondary-motion",
    "title": "Cloth and equipment motion",
    "category": "Motion",
    "description": "Author and check follow-through for cloth panels, straps, pouches and carried equipment after the primary body motion is established. Use when attachments look rigid, float, clip or jitter.",
    "prompt": "The pouch swings through the belt when the character stops. Check the attachment before adding damping.",
    "check": "When the body stops, does the mount stay fixed while only the loose end settles?"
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
    "description": "Design loading screens and verify time to control. Use for Unreal map travel, same-world transitions, slow startup, retry, checkpoint errors and stale state after defeat.",
    "prompt": "Add a loading screen to map travel and room changes. Verify that returning after defeat restores movement and keeps earned rewards.",
    "check": "Did the screen appear before work blocked, and when did the first legal movement actually move the player after defeat?"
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
    "check": "Cast at a moving enemy, a wall and bare ground. Does the burst land on the right surface and frame? Does a tether stay with its target past a bystander and clear on cancel? Can you see the next attack? Toggle one layer on the same frame. Does only the marked detail disappear?"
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
    "description": "Design or diagnose gameplay sound, spatial cues, mix priorities, sample libraries, local generated sound passes, MetaSounds, scratch dialogue, repeating voices and transitions. Use when a sound is missing, masks a warning, doubles or survives an action.",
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
    "name": "worst-first",
    "title": "Fix the worst first",
    "category": "Testing",
    "description": "Play through a finished piece like a player, take a picture at fixed distances or times, rank what looks fake or cheap or feels dull, and fix the worst few. Use before a look, level, effect, menu or mechanic goes to the director, when something works but looks amateur, and when nobody knows what to improve next.",
    "prompt": "The new street works, but it looks amateur. Make it better before you show it to me.",
    "check": "Hide the text and show someone old and new. Do they point at the same spot you fixed?"
  },
  {
    "name": "playtest-handoff",
    "title": "Playtest handoff",
    "category": "Testing",
    "description": "Hand a finished change to the game's director so they can try it in minutes. Use whenever work is ready to test, when they ask what is new, what they can test or whether it is done, and before any build or video goes to them.",
    "prompt": "The new weather is done. Get it to me so I can try it.",
    "check": "Could someone who has never opened the project start this version and find the change without asking you anything?"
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
    "name": "unreal-code-structure",
    "title": "Unreal code structure",
    "category": "Testing",
    "description": "Decide where Unreal code belongs before the first class of a feature - modules, folders, plugins, engine base classes, data assets and dependencies - and check it with a script. Use when a project starts, a feature or system is added, files or build times grow, two features depend on each other, or someone asks for a refactor.",
    "prompt": "Add a garage where players tune their cars. Where should the code and the data go?",
    "check": "Can someone new find the code, the assets and the tuning numbers of one feature within a minute, and remove the feature without breaking another?"
  },
  {
    "name": "game-resource-index",
    "title": "Game resource index",
    "category": "Production",
    "description": "Find game assets, reusable motions, tools and references by production task. Create or refresh a small project resource index with provenance, compatibility and a working example.",
    "prompt": "Find a working two-handed interaction, check the project rig and index the best local and external examples.",
    "check": "Can a teammate reproduce the selected result from the indexed revision and tell a reference from an approved runtime asset?"
  },
  {
    "name": "asset-pipeline",
    "title": "Asset Pipeline",
    "category": "Production",
    "description": "Generate, review, import or update game or creative assets while preserving source provenance and approved versions. Organize Unreal assets by ownership and feature.",
    "prompt": "Audit this character import for scale, pivots, grip and licensing before it replaces an approved version.",
    "check": "Does the imported model match its reference next to a player at gameplay distance?"
  },
  {
    "name": "character-modeling",
    "title": "Character modeling",
    "category": "Production",
    "description": "Build an original character or creature for a game from references to a rigged, game-ready mesh. Covers blockout, high-poly sculpt, retopology, baking, UVs, skinning and deformation tests with an agent working in Blender. Use for people, animals, monsters and other organic shapes. Use asset-pipeline for props and buildings.",
    "prompt": "Build our lizard merchant from these three drawings. He walks, sits and points, and the camera stays ten metres away.",
    "check": "Raise an arm fully, bend a knee to the chest and turn the head to the side. Does any part collapse, tear or lose its volume?"
  },
  {
    "name": "asset-organization",
    "title": "Unreal asset organization",
    "category": "Production",
    "description": "Choose Unreal Content paths and names before importing or creating assets, check an import for stray files, and plan safe moves of existing packages.",
    "prompt": "Check a vendor chair import and choose a folder and name for our custom finish.",
    "check": "Does a new package in an old root fail the import check while the original vendor files remain intact?"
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
  },
  {
    "name": "game-marketing",
    "title": "Indie game marketing",
    "category": "Production",
    "description": "Plan a Steam demo, Next Fest campaign, YouTube Shorts and other vertical clips, gameplay teasers or creator outreach. Diagnose whether players lose interest before the store visit, wishlist or first meaningful choice.",
    "prompt": "Our boss clip got views but few wishlists. Plan two cuts and a demo playtest before Next Fest.",
    "check": "Show the opening muted on a phone. What does the viewer expect to do, and how soon can they do it in the demo?"
  }
];
