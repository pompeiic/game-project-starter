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
