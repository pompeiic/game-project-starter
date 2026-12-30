---
name: asset-pipeline
description: Generate, review, import or update game or creative assets while preserving source provenance and approved versions. Organize Unreal assets by ownership and feature.
---

# Asset Pipeline

Write the intended use, source rights, dimensions, orientation, pivot, rig, budget, destination and approval state beside the source. Separate private inputs, reproducible generation scripts, review exports and runtime imports.

1. Inspect the active importer and its current schema. Dry-run with a local fixture before any paid generation. Check which inputs may leave the machine.
2. Keep an original source and version the candidate. Correct transforms locally. Include source hash, processing version and relevant settings in the cache key.
3. Reopen the exported file in a clean scene. Check bounds, origin, normals, textures, material count and clips. Inspect silhouettes at real viewing distance and transitions in motion.
4. Show review images from the actual asset. Record rejected iterations and reasons. A review-only request ends here.
5. After approval, import into an owned path, check save results, reload and verify packaged references. Reimport twice to check idempotence. Change one setting to prove cache invalidation. Retain the previous version for rollback.

For modular buildings and characters, prefer the local Blender MCP when configured. Find trusted parts under ArtSource, assemble them in a fresh scene, then inspect the returned preview. Verify bone names, scale, facing, contact and material export. A separate imported animation rig still needs binding and retargeting. Keep personal library catalogues private.

## Unreal content folders

Choose the destination before import. Use [asset-organization](../asset-organization/SKILL.md) for naming and before-and-after import checks. Keep one stable short name for the project. Studio Desk uses the Unreal module name.

- **Vendor packs** go in `Content/ThirdParty/<Pack>/`. Preserve the pack's internal folders and treat imported originals as read-only. Keep raw downloads outside Content.
- **Project assets** go in `Content/<Project>/<Feature>/`. Group by the feature that uses them. Reserve `Shared/` under the project for assets reused across features.
- **Example.** Keep a purchased chair in `Content/ThirdParty/OfficePack/Meshes/`. Save the game's lobby Blueprint and custom material instance in `Content/Orchard/Lobby/`. Check licence and source-control rules for dependencies before sharing.
- **Exceptions.** Leave plugin content in its plugin. If a pack requires a fixed mount path, preserve it and record the reason and restore instructions in the project notes.

### Existing projects

Inventory current roots first. Keep working paths until you can test the move. Back up ignored packs as well as tracked assets. Inspect dependencies in [Reference Viewer](https://dev.epicgames.com/documentation/en-us/unreal-engine/reference-viewer-in-unreal-engine) and search code, configuration and import scripts for literal paths.

Move one small group in the Unreal Content Browser. Never move live `.uasset` or `.umap` files in the file manager. Update path strings and restore scripts, fix [redirectors](https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-redirectors-in-unreal-engine) and resave affected packages. Restart the editor, load the dependent map and check a cooked build. Restore from the backup if a reference breaks. Repeat on the next group only after the check passes.

## Search before you build

Look in the project, then in owned packs, then in free libraries before an agent models a prop. For vehicle parts, tools, medical and factory equipment, crates and household things try [NVIDIA SimReady Assets](https://huggingface.co/datasets/nvidia/simready-assets): 3,285 models in USD under CC BY 4.0. The whole set is 506 GB, so download single folders. Commercial use is allowed with credit, so write the source into the game's credits the day you import. The models are made for simulation: check polygon count, texture size, scale and pivot, and make detail levels before a scene full of them.

Characters and creatures follow the [character-modeling](../character-modeling/SKILL.md) skill, because they have to bend.

## Code-built models (Three.js)

For buildings, props and other hard-surface models with a consistent style, consider generating them from code: a Three.js script per model (a "recipe") builds the shapes, vertex colours and moving parts, Blender exports FBX in background mode, and the engine importer brings them in. It costs no generation credits, rebuilds the whole set the same way every time, and a style change reaches every model at once. Keep the recipes and build scripts in the repo under Tools, intermediates under Saved, and change a model by editing its recipe and rebuilding, never by editing the imported mesh. Seed any randomness from the model name so a single rebuild matches a full one. Keep objects in metres, the entrance facing the default camera and the pivot at the bottom centre. Review each model in the actual game camera against a written checklist for readability (silhouette, entrance, scale beside units) and realism (construction, materials, ground contact), and keep the old style switchable while you compare.

## Motion capture from video

Use motion capture as the starting point for character animation. Define the gameplay action, contact poses and timing first. Capture a clear full-body take with permission, or use approved generated reference footage. Keep the original video and raw capture alongside the editable clip.

1. Extract motion with [RGBMocap](https://github.com/toyxyz/toyxyz_RGBMocap) or the project's existing capture tool. Try one short representative clip before processing a set.
2. Clean up jitter, foot sliding, hand contacts and root motion before retargeting. Use the existing animation editor when manual correction is needed. Compare the result against the source footage.
3. Retarget to the game rig and check scale, facing, contact timing and transitions in the engine. Keep locomotion on the base layer and use bone masks for upper-body actions such as aiming or carrying. For Unreal teams evaluating this pattern, [GASPALS](https://github.com/PolygonHive/GASPALS) is a reference implementation.
4. Review the clip at gameplay speed from the player camera. Check that layered movement preserves foot planting and prop alignment. Save a short in-engine clip for review.

Source: [Ben Werner's motion capture workflow](https://x.com/benwerner/status/2133045441348440513).

Example request: Audit this character import for scale, pivots, grip and licensing before it replaces an approved version.

Field check: Does the imported model match its reference next to a player at gameplay distance?
