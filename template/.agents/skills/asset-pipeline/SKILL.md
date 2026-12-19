---
name: asset-pipeline
description: Generate, review, import or update game or creative assets while preserving source provenance and existing approved versions.
---

# Asset Pipeline

Write the intended use, source rights, dimensions, orientation, pivot, rig, budget, destination and approval state beside the source. Separate private inputs, reproducible generation scripts, review exports and runtime imports.

1. Inspect the active importer and its current schema. Dry-run with a local fixture before any paid generation. Check which inputs may leave the machine.
2. Keep an original source and version the candidate. Correct transforms locally. Include source hash, processing version and relevant settings in the cache key.
3. Reopen the exported file in a clean scene. Check bounds, origin, normals, textures, material count and clips. Inspect silhouettes at real viewing distance and transitions in motion.
4. Show review images from the actual asset. Record rejected iterations and reasons. A review-only request ends here.
5. After approval, import into an owned path, check save results, reload and verify packaged references. Reimport twice to check idempotence. Change one setting to prove cache invalidation. Retain the previous version for rollback.

For modular buildings and characters, prefer the local Blender MCP when configured. Find trusted parts under ArtSource, assemble them in a fresh scene, then inspect the returned preview. Verify bone names, scale, facing, contact and material export. A separate imported animation rig still needs binding and retargeting. Keep personal library catalogues private.

## Code-built models (Three.js)

For buildings, props and other hard-surface models with a consistent style, consider generating them from code: a Three.js script per model (a "recipe") builds the shapes, vertex colours and moving parts, Blender exports FBX in background mode, and the engine importer brings them in. It costs no generation credits, rebuilds the whole set the same way every time, and a style change reaches every model at once. Keep the recipes and build scripts in the repo under Tools, intermediates under Saved, and change a model by editing its recipe and rebuilding, never by editing the imported mesh. Seed any randomness from the model name so a single rebuild matches a full one. Keep objects in metres, the entrance facing the default camera and the pivot at the bottom centre. Review each model in the actual game camera against a written checklist for readability (silhouette, entrance, scale beside units) and realism (construction, materials, ground contact), and keep the old style switchable while you compare.

## Motion capture from video

Use motion capture as the starting point for character animation. Define the gameplay action, contact poses and timing first. Capture a clear full-body take with permission, or use approved generated reference footage. Keep the original video and raw capture alongside the editable clip.

1. Extract motion with [RGBMocap](https://github.com/toyxyz/toyxyz_RGBMocap) or the project's existing capture tool. Try one short representative clip before processing a set.
2. Clean up jitter, foot sliding, hand contacts and root motion before retargeting. Use the existing animation editor or [Cascadeur](https://cascadeur.com/) when manual correction is needed. Compare the result against the source footage.
3. Retarget to the game rig and check scale, facing, contact timing and transitions in the engine. Keep locomotion on the base layer and use bone masks for upper-body actions such as aiming or carrying. For Unreal teams evaluating this pattern, [GASPALS](https://github.com/PolygonHive/GASPALS) is a reference implementation.
4. Review the clip at gameplay speed from the player camera. Check that layered movement preserves foot planting and prop alignment. Save a short in-engine clip for review.

Source: [Ben Werner's motion capture workflow](https://x.com/benwerner/status/2133045441348440513).

Example request: Audit this character import for scale, pivots, grip and licensing before it replaces an approved version.

Field check: Does the imported model match its reference next to a player at gameplay distance?
