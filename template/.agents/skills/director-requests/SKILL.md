---
name: director-requests
description: Keep every wish, complaint and decision from the director in one list until it is done or dropped, so nothing gets lost in a chat. Use on every message with a request, before every final report, when a chat is long, restarted or handed over, and when the director asks what is still open.
---

# The director's list

Chats get long, summarised and restarted. A wish that only exists in a chat will be forgotten. `docs/requests.md` is the memory. The board shows who works on what. This list shows what the director asked for.

## Write it down first

Do this before you start working on a message:

1. Split the message into single wishes. "Fix the cape, and later we need a map" is two lines. Side remarks, "also", "later", "would be cool" and playtest notes count.
2. Add each one in the director's own words, shortened but not reinterpreted. If it repeats an older line, add "asked again" with the date there and move it up. It counts as urgent now, and a fault that came back also needs a rule with a check (feedback-to-rules skill).
3. A question is not a wish. A decision goes to docs/decisions.md.
4. In your first reply, name what you noted in one sentence, so a misunderstanding shows right away.

Set "Chats read up to" to the time of the last message you worked through, in the PC's local time. Never set it ahead: Studio Desk compares it with the director's messages and names the ones that are missing. It can't see chats on other computers.

The list says what was asked, the board says who does it. When work starts, name the card in "Where it stands", and close both together.

A lead who gets a wish directly from the director adds it too, or sends it to the coordinator in the same turn. If several branches change the list, only the coordinator writes it.

```text
Chats read up to: 2026-01-31 18:00

| No | Asked | Wish | State | Where it stands |
|---|---|---|---|---|
| 12 | 2026-01-30 | Boats should turn earlier | Try it | Play.cmd, first harbor |
| 11 | 2026-01-29 | Later: a storm on the second map | Open | after the harbor, not started |
```

| State | Meaning |
|---|---|
| Open | Nobody works on it. Say what it waits for. |
| Working | Someone is on it now. Name the card or lead. |
| Try it | It is in the version the director starts. Say where to look. |
| Done | The director said yes, or it can't be judged by playing and has proof. |
| Dropped | The director dropped it. Give the date. You never drop a wish yourself. |

"Later" is a normal state for a wish. Forgetting it isn't. Move Done and Dropped lines older than two weeks to docs/requests-archive.md.

## Use it

- **Before a final report**, go through the message you are answering line by line. Every wish in it is done, in the list or answered. Say which ones you did not do.
- **When something merges**, check that it is switched on in the version the director starts. Finished work behind a switch that is off is still Working.
- **After a chat reset or handover**, read this list before anything else.
- **Once a week**, or when the director asks what is open, show at most five lines: what waits longest, what was asked twice, and what you suggest dropping. Let them decide.

Check the file with `python scripts/requests.py docs/requests.md` from this skill's folder. It fails on unknown states, missing dates and lines without a status, and lists what has been open for more than a week. Studio Desk shows the same list on its Today page.

## Start in a running project

Read the director's own messages from the last two weeks in every chat they use, oldest first. Collect the wishes, then check each against the game, not against an agent's report. Mark what you couldn't verify as Open. Show the result as a short list and let the director strike what no longer matters.

## Field exercise for a forgotten wish

Example request: What did I ask for that never got done?

Field check: Pick a message with four wishes from last week. Can you find all four in the list, each with a state that is true today?

If one is missing, look at how it was written. It is usually the last sentence of a long message, or a wish that came in while other work was running.
