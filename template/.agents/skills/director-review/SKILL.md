---
name: director-review
description: Put a question, a result or a picture of running work in front of the director in Studio Desk, with images and videos next to each other. Use whenever you need a decision, offer variants, have something visible to judge, or work longer than half an hour on something that can be seen.
---

# Show it, then ask

A director decides in seconds when they can see it. A question buried in a chat, a file path or a text about an effect costs them minutes, and often gets no answer. Studio Desk has one page for this: pictures and videos side by side and in step, slow motion, single frames, and one click to choose. The answer comes back to you as a message.

## Three kinds

| Kind | When | What the director does |
|---|---|---|
| question | You need a decision, or you made variants | Chooses one, or writes what fits better |
| result | Something is finished and can be judged by looking | Says yes, or no with a reason |
| progress | Work is running and there is something to see | Nothing. It shows on Today and never interrupts |

A result that has to be played belongs to the playtest-handoff skill. Send a clip of it here as well, so they know what to look for.

## Prepare it

1. **Ask one thing.** "Which impact fits the slam?" and not "Feedback?". Two decisions are two submissions.
2. **Make it comparable.** Same camera, same length, same moment, same light. Put the current version or the approved reference next to the new one. For a movement or an effect send video, never only a still.
3. **Two to four choices** that differ in something the director cares about. Name them by what one sees: "Heavy dust", not "V3b". Recommend one.
4. **Look at it yourself at full size first.** Name the weakest spot in `weak`. They will find it anyway, and hearing it from you saves a round.
5. **Use files a browser can play:** H.264 mp4 without exotic pixel formats (`ffmpeg -i in.mov -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4`), png, jpg or webp. Labels are short: Before, After, Front, Side.

## Send it

Write a JSON file and run `python scripts/show.py question.json` from this skill's folder.

```json
{
  "project": "D:/Games/Harbour",
  "kind": "question",
  "title": "Impact of the slam",
  "question": "Which impact fits the slam?",
  "say": "Same hit, same camera. Watch the ground right after the contact.",
  "weak": "The dust in A stays a little too long.",
  "blocking": false,
  "link": "t3-thread://v2/<environment>/<your thread>",
  "task": "M2.3",
  "options": [
    {"name": "Heavy dust", "text": "Slow and massive.", "pick": true, "media": [{"path": "D:/Games/Harbour/Saved/slam_a.mp4", "label": "Game camera"}]},
    {"name": "Sparks", "text": "Fast and bright.", "media": [{"path": "D:/Games/Harbour/Saved/slam_b.mp4", "label": "Game camera"}]}
  ]
}
```

A result has `media` instead of `options`. Progress needs a title and a picture, a video or one sentence:
`python scripts/show.py progress --project D:/Games/Harbour --title "Slam" --say "First dust ring, still too even" --link <your thread> Saved/slam.mp4`

- `link` is your own T3 thread. The answer goes there. Without it, or from another computer, it goes to the coordinator.
- `blocking` is true only when nothing else can go on without the answer. It pauses automatic mode and marks the question as urgent.
- Studio Desk runs on the director's PC. A lead on another computer copies the files to that PC or hands them to the coordinator, who sends them.
- Paths must be absolute and inside the project or its T3 workspace. Desk copies the files, so you can clean up.
- A newer version replaces the old one: add `"replaces": "<id>"`. If the question settled itself, run `python scripts/show.py withdraw <id> --project <folder>`.

If Studio Desk isn't running, the script says so. Then ask in the chat with the pictures embedded, and send it again later.

- **At most five results wait at a time.** Studio Desk refuses a sixth and names the open ones. Withdraw what they settled in the chat, replace what has a newer version, and put small changes together: "Eight fixes from the evening playtest" is one result with eight short clips. More than that and nobody looks any more.
- **Give them the link the script prints.** An address with 127.0.0.1 only works on the PC that runs Studio Desk. In a chat also embed the picture or clip itself. Open your link once before you send it.

## Explain every card on the review page

A card in Your review shows its title and an explanation for the director. Write it when the card gets there, also for work without pictures:

`python scripts/show.py card CITY35 --project D:/Games/Harbour --say "Patrols outside are longer, with more enemies." --play "Start the game, choose Sky Deck, then Deploy." --look "Do you see the extra enemies early enough?" --look "Can you reach every fight outside?"`

- `say`: what is new for the player, in one or two sentences.
- `play`: how they get there from the start of the game. The page puts a Play button next to it, so the newest version has to contain the work.
- `look`: up to five questions they can answer by playing. No checks you can do yourself.
- Commit ids, file names, counts and test results stay in the card's notes. The page shows those under Technical details.

## Divide a big milestone

A grey box, first playable or vertical slice is too much for one card. Divide it before anyone builds. Write a plan and run `python scripts/show.py plan stages.json`. The stages become cards in this order, and Today shows them as a path.

```json
{
  "project": "D:/Games/Harbour",
  "milestone": "M3 · Vertical slice",
  "stages": [
    {"title": "One wave breaks the pier", "result": "Play the moment the storm hits, with plain shapes", "done": ["The pier breaks at the marked spot", "It runs at 60 fps on the target PC"]},
    {"title": "Repair it in the storm", "result": "Play one full night", "done": ["A night can be won and lost"]}
  ]
}
```

- Three to six stages, and only for work that is too big for one go. Smaller steps stay in your own notes and never become cards. Each one ends with something the director can see or play. "Set up the systems" isn't a stage.
- The biggest risk comes first, so a wrong idea costs one stage and not the milestone.
- Then ask once with a blocking question whether this is the right way. After the yes go through the stages without asking again at each one. Show a finished stage as progress. Ask only when a choice would change what follows, and send a result when the milestone can be played.
- When something learned changes the way, send the plan again with `"replace": true`. Finished stages stay.

## While you wait

Say in the chat in one sentence what you sent and what you do meanwhile. Work on something that doesn't depend on it. Never ask the same thing in both places, and never decide it yourself because no answer came.

An answer can come with marked pictures: the message lists their files. Open every one before you change anything. The drawing shows the spot, and your next version answers exactly that spot.

When the answer arrives, it counts for what was shown and nothing else. Record a decision in docs/decisions.md, a wish with director-requests, and turn criticism into a rule with feedback-to-rules. Then show the next version beside the one they rejected.

## Field exercise for a decision

Example request: I made three versions of the explosion. Get the director's choice.

Field check: Cover the text. Can someone who doesn't know the project tell what they are choosing between and what differs?

If they can't, the clips differ in the wrong thing or start at different moments. Cut them to the same second and try again.
