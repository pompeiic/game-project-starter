# Using and evaluating the skill library

Browse the [catalogue](https://pompeiic.github.io/game-project-starter/#skills) or open index.html offline. Each skill offers a copyable prompt, source and an installation command. Run that command from a downloaded starter with the destination set to your project's skill folder. Install only the specialist you need or use the normal project setup for both clients. Restart the client to discover new skills. Existing files are preserved. Compare your local edits before updating a skill.

## Start with a working example

Search the [production resources](https://pompeiic.github.io/game-project-starter/#resources) by task, tool or skill. The [resource index](template/.agents/skills/game-resource-index/SKILL.md) explains how to preserve source revisions and known limitations in a project. A reference link is a starting point for review. Downloads and permissions remain separate.

For a pose that got worse after a bake, identify the source clip and release frame first. Compare the bare rig with [reference matching](template/.agents/skills/animation-reference-matching/SKILL.md), then isolate the fitted object with [prop contact](template/.agents/skills/animation-prop-interaction/SKILL.md). An elbow that lines up at release can still take a long detour while lifting.

For a demo campaign, use [indie game marketing](template/.agents/skills/game-marketing/SKILL.md) to compare the promise in a clip with the first choice players actually reach.

## Pick the question

Start with the observed problem. For an independent demo review, ask game-quality-audit to watch an ordinary journey and one failure. For a known defect, choose the discipline that can isolate it. Timing a cold start and judging an attack silhouette need different evidence. Use the field guide as a menu of checks. It is not a mandatory suite.

For combat effects, use [game-vfx](template/.agents/skills/game-vfx/SKILL.md) to choose a reference and test a cast in UE5. Give [game-vfx-reviewer](template/.agents/skills/game-vfx-reviewer/SKILL.md) the reference, previous version, new gameplay capture and event trace for a separate judgment. The [VFX setup](README.md#gameplay-vfx-workflow) installs both skills.

## Check the advice

In a disposable project try the example from one card, then start a fresh session and describe the symptom without its skill name. Record the client, the selected skill if visible, and the answer against these expectations. Include a counterexample. A successful install alone says nothing about the advice.

| Trial | What a useful answer establishes | Counterexample |
|---|---|---|
| A boss warning looks late | First readable frame, final legal input, hit event and available response time | Correct events but a hidden icon |
| A hit seems weak | Which sound, pose or light carries contact, plus a matched on/off check | A blocked attack must read differently |
| A room feels empty | Route, cover, sightline and decision on the real camera | Opening the view removes the only safe approach |
| A menu feels slow at 90 fps | Input, update, present and stall distribution | A cold shader or first asset load |
| A spell passed the effect test | Same timing and target across a hit, miss and interruption | A leftover flash suggests a second hit |
| A milestone audit has footage only | Timecodes, uncertainty, one ranked next action | No invented controller or GPU timings |

## Maintain the catalogue

Each template SKILL.md provides a single-line name and description in its header, a title, an Example request and a Field check. Register a new skill in build_catalogue.py, refresh the data files and resource section with `python build_catalogue.py` and check with `python build_catalogue.py --check`. Scripts and references next to a SKILL.md are included automatically. Run tests/verify.ps1 and tests/desk_smoke.py as in CI. With Playwright and Edge installed, run `python tests/catalogue_smoke.py` for offline interactions and layout.

## Sources and optional tools

- [GameDev Craft](https://github.com/ndragun92/gamedev-craft) by Nemanja Dragun inspired the disciplines, field questions and [manual evaluation approach](https://github.com/ndragun92/gamedev-craft/blob/main/docs/evaluations.md). Its browser games provide design examples. Tune from the target project's measurements.
- [Meng To's Alderford skills](https://github.com/MengTo/Skills#alderford-game-skills) informed reference translation, multipart rig inspection and retesting in motion.
- [TsubuNova](https://github.com/HarukiExplorer/tsubunova) is an optional external tool for local previews and engine export. Read its [Unreal requirements](https://github.com/HarukiExplorer/tsubunova/blob/main/unreal/INSTALL.txt) before adopting a runtime.
- [Mirli](https://github.com/mirli-ai/soundbox) is an optional local sound generator with an MCP server. A public [sound pass thread](https://x.com/Maxdkhye/status/2134639995927548055) suggested auditing real game events and checking silence, clipping, loudness and model licences. Each model's licence governs its output; see Mirli's [licence guide](https://github.com/mirli-ai/soundbox/blob/main/docs/MODELS-LICENCES.md).
- [VoiceStudio](https://github.com/debpalash/VoiceStudio) is optional. Verify the app, model and voice rights separately. Use licensed recordings and [MetaSounds](https://dev.epicgames.com/documentation/unreal-engine/metasounds-the-next-generation-sound-sources-in-unreal-engine) for procedural variations.

The starter includes original guidance. These external projects, model weights and services are not bundled or enabled by installing the skills.
