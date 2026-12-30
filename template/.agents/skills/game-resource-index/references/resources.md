# Production resources

Use these links for discovery. Verify the source, current terms and engine compatibility for the specific asset before use. The starter includes guidance only.

| Task | Skill | Source | First check |
| --- | --- | --- | --- |
| Character and hands | animation-prop-interaction | [Handcraft](https://github.com/kevintngo/handcraft) | Use a finger track or its contact timing. Check thumb opposition and keep wrist IK under one owner. |
| Character and hands | character-modeling | [Humanoit](https://github.com/azakhary/humanoit) | Fit body, clothing and hair in the browser, then export a GLB. Check terms for each downloaded body or rig separately from the editor code. |
| Character and hands | character-modeling | [Avetis - a male face in Humanoit](https://x.com/azakhary/status/2137626363641110778) | Compare the likeness from the side as well as the front. Use an original face in your game. |
| Character and hands | character-modeling | [Barney - sculpt, retopology, rig](https://x.com/Southclaws/status/2137628757951209720) | Bend elbow and knee fully after skinning. Count the edge loops across each joint. |
| Character and hands | animation-biomechanics | [Mesh2Motion](https://mesh2motion.org/) | Test a quick rig on a proxy and check joint axes, twist and root scale before weighting final art. |
| Character and hands | animation-biomechanics | [SkinTokens](https://github.com/VAST-AI-Research/SkinTokens) | Compare a predicted rig against a known deformation test. Record model and input terms before running. |
| Art and materials | asset-pipeline | [Poly Haven](https://polyhaven.com/) | Use one neutral HDRI to compare roughness across variants. Keep exposure and camera fixed. |
| Art and materials | asset-pipeline | [NVIDIA SimReady Assets](https://huggingface.co/datasets/nvidia/simready-assets) | Import one USD model. Check scale, polygon count and pivot, and write its credit line before you add more. |
| Art and materials | asset-pipeline | [ambientCG](https://ambientcg.com/) | Compare measured surface scale and normal orientation under grazing light. Pack masks for the target shader. |
| Art and materials | asset-pipeline | [Material Maker](https://www.materialmaker.org/) | Keep the graph and seed with exported maps. Check tiling at camera distance. |
| Art and materials | vertical-slice | [Kenney](https://kenney.nl/assets) | Block out a readable prototype with a single pack. Track placeholder replacements. |
| Art and materials | asset-pipeline | [Open Source 3D Assets](https://github.com/ToxSam/open-source-3D-assets) | Search the registry for proxy props. Confirm the original collection and terms for each chosen model. |
| Runtime and tools | asset-pipeline | [glTF Transform](https://gltf-transform.dev/cli) | Inspect a GLB before conversion. Compare skin weights, material slots, clip count and bounds after optimization. |
| Runtime and tools | frame-pacing | [RenderDoc](https://github.com/baldurk/renderdoc) | Capture a frame in a supported debug build. Locate expensive passes and verify the cost with the engine profiler. |
| Runtime and tools | level-design | [Red Blob Games](https://www.redblobgames.com/pathfinding/tower-defense/) | Compare a shared flow field with per-agent paths for many units moving to one goal. Test congestion separately. |
| Player experience | level-design | [The Level Design Book](https://book.leveldesignbook.com/) | Check cover and sightlines in a blockout before dressing the scene. |
| Player experience | game-ui-ux | [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/) | Test text size and redundant cues at the smallest supported resolution. |
| Player experience | game-vfx | [JangaFX VDB samples](https://jangafx.com/software/embergen/download/free-vdb-animations) | Prototype a smoke volume. Compare memory and readability with a flipbook at gameplay distance. |
| Player experience | game-vfx | [BigdreamVFX - generated clip to Niagara flipbook](https://x.com/BigdreamVFX/status/2137533278014066696) | Orbit the effect. Find the angle where the flat card shows and rebuild that part as geometry. |
| Player experience | game-feel | [Shawn Tenam - study your own fights](https://shawnos.ai/blog/ai-game-building-playbook) | Measure one exchange at 60 fps and compare distance, contact and recovery with your game. |
| Player experience | game-audio | [Sonniss GameAudioGDC](https://sonniss.com/gameaudiogdc/) | Audition short effects in a busy mix. Save the selected archive terms and check permitted uses before processing. |
| Player experience | game-audio | [Mirli](https://github.com/mirli-ai/soundbox) | Generate local takes through MCP or the local API. Each model has its own licence; record model, licence and seed per take and verify output in the game mix. |
| Player experience | game-audio | [SFX Kit](https://github.com/wyzowl/sfx-kit) | 320 synthesised CC0 sounds for interface, foley and extra impact layers. Start each one at the moment minus its sync point from sounds.json. |
| Player experience | game-feel | [20 combat feel tricks](https://x.com/Jessica74087045/status/2138085409858994182) | Compare one attack with the list. Change one item, then check that control doesn't get slower. |
| Runtime and tools | asset-pipeline | [A fast 3D loop for agents](https://x.com/_isaacadams/status/2138094158631813461) | Keep the tool open, return measurements before pictures and test both ends of every joining part. |
| Loading screens | loading-recovery | [Lyra Sample Game](https://dev.epicgames.com/documentation/en-us/unreal-engine/lyra-sample-game-in-unreal-engine) | Check the CommonLoadingScreen plugin for the installed engine version. Exercise a return after defeat. |
| Loading screens | loading-recovery | [MoviePlayer loading attributes](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MoviePlayer/FLoadingScreenAttributes) | Verify the startup widget and the handoff to the viewport in a standalone game. |
| Character and hands | game-animation | [Animation test grid on Spawn](https://x.com/BRedman75213/status/2136281558575435904) | Replay a reversal on a marked floor and measure foot drift through the blend. |
| Character and hands | game-animation | [Meng To - combat animation](https://github.com/MengTo/Skills/tree/main/agent-skills/game-combat/game-dev-combat-animation) | Compare grip and blade direction on the skinned mesh from the gameplay camera. |
| Player experience | game-ui-ux | [OpenGame Game UI](https://opengame.io/gui) | Compare two clips of the same menu action. Trace focus through entry, cancel and return. |
| Player experience | game-ui-ux | [Meng To - interruptible animation](https://x.com/MengTo/status/1142539362875392001) | Reverse a panel halfway through opening and check for a jump or lost focus. |
| Player experience | game-ui-ux | [Meng To - 3D character selector](https://github.com/MengTo/Skills/tree/main/agent-skills/game-development/build-3d-character-selector) | Swap models during rotation. Check the selected name and silhouette at phone width. |
| Player experience | game-vfx | [Meng To - fire and smoke](https://github.com/MengTo/Skills/tree/main/agent-skills/game-combat/fire-smoke-skill-vfx) | Separate active fire from harmless smoke and test when players cross the boundary. |
| Runtime and tools | verification-planner | [Goan - reviewing agent instructions](https://x.com/goan999999/status/2135326709235015885) | Identify duplicate test runs and record which risk justifies each repeat. |
| Demo marketing | game-marketing | [Kirill - indie marketing experiments](https://x.com/KirillOresxma1/status/2135370129277948123) | Test two vertical cuts with the same destination before committing budget. |
| Demo marketing | game-marketing | [Steamworks UTM Analytics](https://partner.steamgames.com/doc/marketing/utm_analytics) | Compare tracked visits and attributed wishlists by creator and clip. |
| Demo marketing | game-marketing | [Steam Next Fest](https://partner.steamgames.com/doc/marketing/upcoming_events/nextfest) | Check event dates and plan a demo rehearsal with time for fixes. |
| Demo marketing | game-marketing | [Christian Wagner - Where Kingdoms Grow](https://www.youtube.com/@christianwagner1241) | Plan a YouTube Short, progression teaser and uncut session around one player decision. |
| Demo marketing | game-marketing | [Fishing hut before dark](https://www.youtube.com/shorts/SPucW0orP4w) | Give a routine task a deadline. Can a muted viewer tell whether the player made it? |
| Demo marketing | game-marketing | [From Campfire to Castle](https://www.youtube.com/watch?v=LSK0u3yR6Ys) | Compare the time-lapse with the playtest description. Label staged scenes and unavailable features. |
| Demo marketing | game-marketing | [Where Kingdoms Grow - uncut gameplay](https://www.youtube.com/watch?v=WdYIahjKQmg) | Point out one detail to follow in real time, such as villagers wearing paths through grass. |

Discovery credits include [Rishi](https://x.com/0xRishi/status/2135016470954271008) and [Meng To](https://x.com/MengTo). [Jack](https://x.com/Jackmudr/status/2136735296133734554) pointed to the SimReady set. Other credits include [Offsyntax](https://x.com/offsyntax/status/2134386081701228681), [Cory](https://x.com/cory_wasnt_here/status/2134390653530288380) and [Blendi](https://x.com/BlendiByl/status/2134358303241384348).
