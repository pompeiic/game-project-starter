---
name: character-modeling
description: Build an original character or creature for a game from references to a rigged, game-ready mesh. Covers blockout, high-poly sculpt, retopology, baking, UVs, skinning and deformation tests with an agent working in Blender. Use for people, animals, monsters and other organic shapes. Use asset-pipeline for props and buildings.
---

# Character modeling

Example request: Build our lizard merchant from these three drawings. He walks, sits and points, and the camera stays ten metres away.

Field check: Raise an arm fully, bend a knee to the chest and turn the head to the side. Does any part collapse, tear or lose its volume?

An agent that starts with a finished low-poly body gets stiff, doll-like shapes, and every later fix breaks something else. Studios sculpt first, because form is easy to change while nobody cares about polygons. Go through the stages in this order and get a yes on the form before you go on.

## Choose the route first

| You need | Start with |
|---|---|
| A normal human with a special face, hair and clothes | A character editor such as [Humanoit](https://github.com/azakhary/humanoit) or MetaHuman, then change what makes this one special |
| A creature, a stylized body, anything no editor offers | The sculpting route below |
| A crowd figure seen from far away | An owned or generated mesh with a new outfit and silhouette |
| A quick stand-in | A grey capsule. Don't sculpt before the game needs it |

Check the terms of base bodies, garments and generated meshes separately from the tool's own licence. A likeness of a real person needs their permission. Use such a test only to judge the tool.

## 1. References and one sentence

Collect front, side and three-quarter views, one detail board and the character's height next to the player. Write one sentence on what must be readable from the game camera. Name the poses the game needs, because they decide where the mesh has to bend.

## 2. Sculpt the form

Block out the big masses at real size in a neutral A-pose. Then remesh to an even, dense surface and sculpt: silhouette first, then landmarks such as brow, ribcage, pelvis and knees, then secondary forms. Leave pores and scales for last.

Render the same four views after each round, next to the references. Judge the silhouette in plain black first. Show the director this stage. Changing the nose now takes minutes, after rigging it takes a day.

## 3. Rebuild it for the game

Retopologize onto a clean, low mesh that follows the sculpt. Say at this point that the mesh **will be rigged and animated**, or the edge flow ends up only good for a statue:

- mostly quads of similar size where it bends
- at least three edge loops across elbows, knees, knuckles, neck and mouth corners, more at the shoulder
- loops around eyes and mouth, no poles in a fold
- closed surfaces, no hidden shells, separate parts where clothing moves by itself

Set the polygon budget from the camera distance and the number of figures on screen. Then lay out UVs, bake normals, occlusion and curvature from the sculpt, and compare both versions side by side in the game's light. Look for skewed details, seams and wavy edges.

## 4. Skin it and try to break it

Use the project's skeleton and exact bone names. Limit influences to what the engine supports, normalize weights and keep rigid parts on one bone. Then run an extreme pose test: arms up, crossed and behind, deep squat, high knee, full twist, head turned, fist, open mouth. For each pose check volume, tears, clothing that goes through the body and weights that reach across to the other side. Fix, render again and keep the sheet.

A pose sheet is a good job for an agent: it can go through hundreds of seams and bends without getting tired. It still has to look at the pictures, because a script doesn't see an ugly shoulder.

## 5. Bring it into the game

Import with the asset-pipeline skill. Check scale, facing, foot height, material count, detail levels and shadows. Play an idle, a run and the most extreme attack on the new body and look from the player camera. Animations made for another body can put hands inside a wider chest. Fix that on the retarget, not by thinning the character.

Keep sculpt, low mesh, bakes and rig as separate versions, so a change of form goes back to the right stage.

Show each stage with the director-review skill: references beside silhouette, sculpt beside low mesh, then the pose sheet.

Source: [Barney's walkthrough of a creature from sculpt to rig](https://x.com/Southclaws/status/2137628757951209720). It is one person's report. The stages are common practice, the times will differ.
