---
name: asset-organization
description: Choose Unreal Content paths and names before importing or creating assets, check an import for stray files, and plan safe moves of existing packages.
---

# Unreal asset organization

Choose ownership before opening the importer. Use the same feature names as the code ([unreal-code-structure](../unreal-code-structure/SKILL.md)). Keep one stable project short name, such as the Unreal module created by Studio Desk.

- Put vendor originals in `Content/ThirdParty/<Pack>/`. Preserve supplier names and internal folders. Keep raw downloads, licences and backups outside Content. Leave plugins in their own mounts.
- Save your own assets, retargets, overrides and material instances in `Content/<Project>/<Feature>/`. A studio-authored FBX stays studio work when imported. Group by feature first. Use optional subfolders like `Meshes`, `Materials`, `Textures`, `Animation`, `Effects`, `Audio` or `UI` as a feature grows. Use `Shared` only for reuse across features.
- Keep a vendor chair at `ThirdParty/OfficePack/Meshes/Chair`. Create its green finish at `Orchard/Lobby/Materials/MI_Chair_Green`. Feature and folder names use PascalCase.
- For new studio assets follow [Epic's naming pattern](https://dev.epicgames.com/documentation/unreal-engine/recommended-asset-naming-conventions-in-unreal-engine-projects). Use `Prefix_Name` with optional descriptor and variant, for example `SM_Chair_Wood_02`. Common prefixes include `SM` for static meshes, `SK` for skeletal meshes, `M` and `MI` for materials and instances, `T` for textures, `BP` for Blueprints, `NS` for Niagara systems and `DA` for data assets. Use `L` for maps unless your project already has a convention. Preserve established generator contracts.

## Check a batch

From the project root, choose **one** start command and stop on any command error. Use the script in the installed skill directory if your host differs. Avoid unrelated edits during the import.

```powershell
$guard = '.agents/skills/asset-organization/scripts/check_import.py'
$id = py -3 -B $guard --vendor OfficePack
# Alternatively, for your own material
# $id = py -3 -B $guard --project Orchard --feature Lobby
```

Check the proposed path before saving. For a pack with multiple roots list them together after `--vendor`. After the import run the following command and resolve every violation before handoff.

```powershell
py -3 -B $guard --check $id
```

The check compares file sizes, timestamps and paths with a private snapshot under `Saved/ContentImports`. It flags stray writes, deletions, changed originals, new links and malformed new studio package names. It cannot verify asset type, detect changes inside links or prove that an import succeeded. Verify the expected files and reload the asset. A failure leaves files intact.

## Existing projects

Inventory roots and record fixed mounts, reasons and restore steps before reorganizing. If a pack requires a specific path, stage it separately and review dependencies before installation. Back up ignored packages and all referencers. Inspect Reference Viewer, scripts, config and literal paths. Move one verified batch through Unreal's Content Browser or Asset Tools. Never move live packages in Explorer. Retain [redirectors](https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-redirectors-in-unreal-engine), update path strings and restore recipes, resave affected packages and check dependent maps, saves, a fresh restore and a cook before retiring redirects. Restore the entire batch and referencers on failure.

Example request: Check a vendor chair import and choose a folder and name for our custom finish.

Field check: Does a new package in an old root fail the import check while the original vendor files remain intact?
