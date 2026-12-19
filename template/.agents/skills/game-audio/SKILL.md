---
name: game-audio
description: Design or diagnose gameplay sound, spatial cues, mix priorities, sample libraries, MetaSounds, scratch dialogue, repeating voices and transitions. Use when a sound is missing, masks a warning, doubles or survives an action.
---

# Game audio

Identify the information each sound conveys, its event owner, intended listener, position, lifespan and priority. Preserve licensed sources and track provenance for new material. Match loudness before judging candidate recordings.

## Build a reusable palette

- Search the licensed sample library before sourcing anything new. Index each take by stable ID, original path or URL, creator, pack, proof of licence, allowed uses, credits and derived file IDs. Tag the event, material, perspective, intensity, duration and loop points. Keep purchased sources and receipts private.
- Audition a short list at matched loudness in the gameplay mix. Record which take carries the transient, body or tail, which event uses it, and why another take failed. For example, tag a short buckler strike with metal, deflect, close and light. Mark a long ringing alternative as masking the next cue.
- In Unreal MetaSounds, trigger a short wave selection once per impact, avoid immediate repeats and use bounded pitch or filter variation. Drive weight from the resolved hit. Keep the timing of the identifying transient stable. For procedural tails, test rapid repeats and route completion after the last audible layer. Compare with a fixed seed or logged selection.

## Scratch dialogue

[VoiceStudio](https://github.com/debpalash/VoiceStudio) is optional. Before generating, verify consent for the exact voice and use, the application licence, model and tokenizer terms, recording rights and permitted use of the output. The default [OmniVoice weights](https://huggingface.co/k2-fsa/OmniVoice) are noncommercial under CC BY-NC. Even internal scratch work can serve a commercial project. If permission is unclear, use an authorized recording or text placeholder. Never upload private recordings without permission. Track the model revision and authorization with each temporary line. Keep scratch takes outside shipping content until separately cleared.

## Isolate the failure

- Align game events with audio playback for the same action in isolation and in the busy mix. Distinguish a missing trigger, refused or stolen voice, silent routing, heavy attenuation and audible masking. A logged trigger alone cannot prove output.
- In Unreal use Audio Insights when available to inspect the source and voice activity. Trace Sound Concurrency groups, attenuation, occlusion, listener transform, submix or sound class routing and volume settings. Check the actual listener when the camera orbits separately from the pawn.
- For duplicate sounds, compare animation, predicted action, confirmed impact and replicated playback. Use a single owner per intended beat. A sustained layer needs an exit on release, interruption and actor removal.
- For masking, isolate competing groups, then restore the mix. Try priority, spectral separation, a shorter tail or brief ducking before raising overall gain. Keep critical cues understandable through an alternate channel when audio is unavailable.

Replay the affected overlap with the original settings. Check that priority changes preserve nearby signals, that fades return to the correct level, and that retries leave no orphan loops. Identify the playback device tested and clearly label any conclusion based only on logs.

Example request: The warning is audible in a duel but disappears during a crowd fight. Find out whether it was dropped or masked.

Field check: When the loudest ability overlaps a warning, can you hear its onset and identify the correct direction without losing the attack sound?
