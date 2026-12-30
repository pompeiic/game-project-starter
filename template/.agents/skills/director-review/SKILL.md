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

## While you wait

Say in the chat in one sentence what you sent and what you do meanwhile. Work on something that doesn't depend on it. Never ask the same thing in both places, and never decide it yourself because no answer came.

When the answer arrives, it counts for what was shown and nothing else. Record a decision in docs/decisions.md, a wish with director-requests, and turn criticism into a rule with feedback-to-rules. Then show the next version beside the one they rejected.

## Field exercise for a decision

Example request: I made three versions of the explosion. Get the director's choice.

Field check: Cover the text. Can someone who doesn't know the project tell what they are choosing between and what differs?

If they can't, the clips differ in the wrong thing or start at different moments. Cut them to the same second and try again.
