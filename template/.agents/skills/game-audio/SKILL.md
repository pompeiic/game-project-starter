---
name: game-audio
description: Design or diagnose gameplay sound, spatial cues, mix priorities, sample libraries, local generated sound passes, MetaSounds, scratch dialogue, repeating voices and transitions. Use when a sound is missing, masks a warning, doubles or survives an action.
---

# Game audio

Identify the information each sound conveys, its event owner, intended listener, position, lifespan and priority. Preserve licensed sources and track provenance for new material. Match loudness before judging candidate recordings.

## Build a reusable palette

- Search the licensed sample library before sourcing anything new. Index each take by stable ID, original path or URL, creator, pack, proof of licence, allowed uses, credits and derived file IDs. Tag the event, material, perspective, intensity, duration and loop points. Keep purchased sources and receipts private.
- Audition a short list at matched loudness in the gameplay mix. Record which take carries the transient, body or tail, which event uses it, and why another take failed. For example, tag a short buckler strike with metal, deflect, close and light. Mark a long ringing alternative as masking the next cue.
- In Unreal MetaSounds, trigger a short wave selection once per impact, avoid immediate repeats and use bounded pitch or filter variation. Drive weight from the resolved hit. Keep the timing of the identifying transient stable. For procedural tails, test rapid repeats and route completion after the last audible layer. Compare with a fixed seed or logged selection.

## Generate a local sound pass

Local open-weight generators such as [Mirli](https://github.com/mirli-ai/soundbox) can draft a cohesive set, through MCP or a local API. Treat them as a source tier, never as a replacement for the event design.

- Inventory the events the game actually fires before generating anything. For each cue, record its owner (ability, animation notify, resolved hit, UI event), family, kind (impact, swell, loop, UI tone), variations, the sound playing today and its rights. Search content for sound notifies too, so nothing is missed. Report routes with no sound (music, ambience, footsteps) as gaps for a design decision, not as generation work.
- Read each model's licence before downloading it, and let the owner accept any conditional terms. Some SFX models allow commercial use only below a revenue threshold or after registration; Apache or MIT alternatives may trade fidelity, for example 16 kHz mono. Record the model, licence, seed, prompt, tool version and digest for every take. Keep a rebuild that excludes a licence, so a later change of terms is one command. Do not generate voices or clone anyone without consent for that exact use.
- Describe the material, action and space, never the emotion. Generate three or four takes per cue, and run takes one at a time on a shared GPU. Reject and regenerate silent, clipped (including flat tops), DC-offset and truncated takes automatically. Change the prompt, not only the seed, when one model keeps failing a family: in one pass, a model rendered every "lightning crack" dark, while another produced the bright zap the family needed.
- Master against what plays today, as the game plays it. Trim impacts to their principal transient so the onset lands on the beat. Cut loops at their steadiest region with an equal-power seam. Match maximum momentary loudness (BS.1770, 400 ms, mono for located cues) under a peak ceiling, with at most about 8 dB of limiting. Matching only the loudest 50 ms aligned the transients but left one game mix 3.5 LU quiet. Bounce a busy reel of cues that stack (a kill accent over a hit) and keep its headroom.
- Keep each family's identity measurable against the originals, for example the share of energy above 2.5 kHz for electric cues, near-Gaussian texture for wind and a darker tonal guard. UI tones must keep their pitch direction. Accept fewer variations, or keep the original, rather than ship a take that fails these checks.
- Integrate a switchable source with instant A/B and rollback. Keep originals untouched, change only where the waveform comes from, keep every existing trigger, gate and voice budget, and fall back per cue when a take is missing. Publish a private A/B page with loudness-matched pairs.
- Prove output in an offline engine render. Cross-correlate the exact take, at the logged pitch, with the mix at its game-clock beat. Require isolated beats to match and check the median onset lag. Compare overall loudness with a control run on the original source. Report beats heard only under other voices as masked, not proven. An envelope match is not proof: random control times scored as well as real beats. Listening on the target speakers stays a separate step.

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
