---
name: playtest-handoff
description: Hand a finished change to the game's director so they can try it in minutes. Use whenever work is ready to test, when they ask what is new, what they can test or whether it is done, and before any build or video goes to them.
---

# Playtest handoff

The director judges the game by playing it. They should never have to ask how to start it, whether the new work is in it or what they are looking at.

## Prove it is really there

Do this before you write "ready":

1. Start the game the way the director will: the launcher in the project folder, the same map, the same settings, no developer flags. An editor preview or an automated test doesn't count.
2. See the new work with your own eyes in that run and take one screenshot or short clip. If it sits behind a switch, check that the switch is on by default. If old content was replaced, check that the old version is gone.
3. For a packaged build, start the packaged build. Work that shows in the editor can be missing there.
4. If other finished work isn't in this version, find out now. It belongs in the message.

Keep one launcher named `Play.cmd` in the top folder of the project. It always starts the newest version with a double click, builds first when that is needed and says in plain words what failed. Studio Desk shows it as the Play button. Extra launchers for a single test are named `Play Something.cmd` and get deleted when that test is over.

## Write the message

Keep it to one screen. Leave out branch names, file names and test counts unless they change what the director should do.

```text
**Ready to try: <the change in one sentence>**

Start it: <launcher link, then the one choice to make>
Look at:
1. <what to do> → <what should happen>
2. ...
3. ...
Not in yet: <what they might expect and won't find>
I'm not sure about: <the weak spot you saw yourself>
Your call: <one decision, with your recommendation>
```

- At most three things to look at. If there are more, say which matters most.
- Name the weak spot first. The director will find it within a minute, and hearing it from you saves a round.
- For looks, sound and movement, add a before and after from the camera the player uses. When the director is away from the PC, send a short video.
- One decision at a time. Give your pick and what happens if they don't answer.
- Say how long the next step takes when you can base it on something. Otherwise say what has to happen first.

When Studio Desk runs on the director's PC, send the before and after there with the director-review skill. The chat message then only says how to start it.

## Afterwards

Notes written in the game are the answer. Read all of them with their screenshots, group them, and say in a short list what you will change before you start. Come back with the same list and what happened to each point, including the ones you didn't do. Keep every point in docs/requests.md until then (director-requests skill).

When the director says the same thing a second time, the last fix missed. Stop, say in one sentence what you now think they mean, show the current state next to what they asked for, and only then change it.

When they approve or move on in the chat, close the card on the board. Only results that can be seen or played belong in their review.

## Field exercise for a missing feature

Example request: The new weather is done. Get it to me so I can try it.

Field check: Could someone who has never opened the project start this version and find the change without asking you anything?

Give the message to a fresh agent that knows nothing about the work. Let it start the game from the message alone and describe what it sees. If it asks a question or finds the old version, fix the handoff first.
