---
name: animation-key-poses
description: Create a new character clip or move set from key poses when no suitable clip exists, with an agent posing the rig in Cascadeur, Blender or a script. Use for signature attacks, weapon moves, climbing, gestures and full-body actions with exact contacts. Use character-motion-capture for footage and game-animation for faults in the running game.
---

# Animation from key poses

Example request: Our hammer hero needs an overhead slam of his own. No pack has one that fits. Make it and show me the poses first.

Field check: Without sound or effects, can someone who hasn't read the brief name the move and point at the frame of the blow?

## Choose the cheapest route that can work

| Situation | Start with |
|---|---|
| A clip you own already has the right weight and intent | That clip. Keep its motion, correct locally and compare with the original. |
| Loose rhythm without exact contacts: dance, idle chatter, a rough block-out | Generated or captured motion, then a cleanup pass for feet and hands |
| A blow, throw or signature move, and real footage or a similar clip exists | That performance as the source, with key poses only for the parts that differ |
| Exact holds, ledges, tools or a move nobody has recorded | Key poses in a posing tool with balance and physics help |

Say which route you chose and why. Generated motion tends to fail at weapons, fingers and contacts, so don't spend a day repairing it there.

Don't type joint angles into a script and call it a move set. A director rejected 28 clips made that way, although every one passed the joint, foot and timing checks. They had no weight shift, no small overlaps and no intent, because nobody had performed them. "Completely new" from a director means a new look, not "without a source performance". Ask before you give up the source.

Make one clip first and get a yes before the second. Let the director choose between two or three source takes when you can.

## Block the performance

1. Write one line: who moves, how heavy it feels, where the force comes from and what the player must read from the game camera.
2. Set three to six poses: start stance, wind-up, contact, follow-through, recovery. The set shares one stance, and every clip starts and ends in it.
3. Pose hips and feet first, then chest, hands and head. In a hard blow the hips lead and the hand arrives last.
4. Show the poses as stills from the game camera and the side before you fill in the motion. Changing a pose now takes minutes. When the director is available, let them pick here.
5. For a leap or a hop, make the launch and the landing first and bridge them. A generated still pair can suggest both poses. Match it on the rig and check reach, because an image doesn't know limb lengths.

Then time it. The accent lands on one key, and effects, sound and damage belong to that key. Heavy things answer late and settle long.

## Keep the body believable

- Rebuild a limb from its root, target and one bend direction. Don't bend it until it reaches. If the target is too far, move the hips or the target.
- Carry the bend direction through time and keep a little bend in arms and legs. A fully straight limb has no bend direction and flips.
- Knees point over the toes or slightly outside them. Turn a foot with its hip and pivot it on the ball.
- Calm swinging hips before you correct a knee. The leg chases them.
- Step in order: shift the weight, lift the heel, travel on an arc, land, settle.
- For a held object, solve one transform for both hands. If a rifle or haft passes through the head, move the head and keep the object in its anchor.
- Add breath, delay and recoil as a separate layer with a strength and an off switch.

A physics or auto-posing pass comes after the poses. Compare the contact key before and after it, since it can move a hand off its target.

## Review in rounds

Check every frame by script first: foot slide, bend direction, limb length, joint speed, hands against the object, and first and last pose against the stance. Take limits from good clips on the same skeleton. A new limit needs a reason.

Then watch the clip at full speed from front, side and game camera. Stills and measurements can't show whether it flows, so if you can't watch motion, say so and don't grade it. Put it next to the source take: if it isn't clearly better, keep the source. Otherwise give it one grade:

- **Fail**: not recognizable
- **Needs work**: the idea is there
- **Pass**: solid, with work left before release
- **Ready**: goes into the game today

Write down the worst frame and its cause, fix that and look again. A small fix twice without a better grade means the poses are wrong. Start that clip over from the blocking.

Zero slide isn't the goal. A guard or idle with feet glued to the floor looks dead, so let the weight shift and the heels breathe.

## Ask for a blind opinion

The agent that made a clip grades it too kindly. Give clips without names, notes or your grades to a reviewer on a different model, mixed with one good clip from the game and one known bad one. Ask what the move is, where the blow lands and what looks wrong. If the reviewer passes the bad clip, its praise is worth nothing. The director still decides on style.

## Put it into the game

Export at the project's rate on the exact skeleton. Decide once who moves the character: the clip through root motion, or the game through an in-place clip. In Unreal check Enable Root Motion on the imported sequence, because an FBX import leaves it off. Keep the previous set playable and switch whole sets, never a mix.

A good clip can still fail in play. Test start, cancel, hit in mid-move, turning and the link to the next move with the game-animation skill. For tuning, offer speed as a live slider and save the chosen value to the project.

## Cascadeur as a posing tool

[Cascadeur](https://cascadeur.com/help/category/327) fills in the body from a few control points and has a local MCP server (Scripts, MCP), so an agent can pose, run the physics tools and look at the result. Before you suggest it:

- The free plan has no FBX export and no commercial use. The Indie plan has a revenue limit. Check the [current plans](https://cascadeur.com/plans) and let the director buy.
- Work on a copy of the scene. Start Cascadeur with the environment variable CASCADEUR_MCP_AUTOSTART=1 to have the server ready, read its built-in guide first, and stop the server afterwards, because it can run scripts on this PC.
- Build every version from the untouched rig, since corrections such as closing a fist add up on a posed one. Don't close scene tabs from a script. In 2026.3.2 the app crashed when a script did that and went on editing.
- Don't repose the arms of a real take when they carry the action. In a throw or a blow the hips, chest and arms move as one, so new arms on the old body look detached. A director called such a repair much worse than the untouched take, although elbow speed, hand speed and chest turn all measured fine. Choose another performance with the right action instead, and keep local fixes to small things such as a hand contact or a finger pose.
- In 2026.3.2 frames imported from FBX accept a script's pose once and then ignore it without an error. Pose the changed part on a clean rig, one frame per command, and blend its bone rotations into the take. After every write compare a hand with its target.
- Check that the left shoulder is still on the left and compare the chest's turn against the hips with the original. A small picture hides both faults, so look at the chest full size.
- Lock hips, neck, gaze, hands and feet at each key and let the tool solve the rest. Then measure arm and leg extension, and how far each planted foot moves between keys.
- Export the joints and the model as separate FBX files and compare a few bones with the scene. In Blender the skin may need the armature's rotation before it fits.
- Try one difficult clip first and compare it with your current route: grade, rounds and time. Keep the tool only if it wins.

[JAKL Studios' 150 clip test](https://www.youtube.com/watch?v=yJ5iAbx1S-g) shows what to expect. By their own grading 114 clips passed the first round and all passed after repairs and a few full rebuilds. None of the dances reached their top grade. Single clips were tested there, not transitions in a fight.
