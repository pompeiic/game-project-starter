# Studio Desk

Run **Start Studio Desk.cmd** from the starter folder. The workspace runs on loopback. Only use trusted project files and trusted tools on this single-user PC.

## First start

Studio Desk works together with T3 Code and opens it by itself. If something is missing, the start page shows it with a button: install T3 Code, install Claude Code or Codex, sign in. The sign-ins are the official ones from Anthropic and OpenAI and open in your browser. Studio Desk never sees a password or key. **Settings → AI accounts** shows the state later and lets you sign in again.

**Updates:** Today tells you when there is a new version and what changed. **Update now** closes Studio Desk for about a minute and opens it again. If the new version doesn't start, the previous one comes back. Your projects and answers are in a different folder and stay as they are. A copy with changed files isn't updated.

**Settings** at the bottom left holds the AI models and accounts, the phone, the desktop app and the Unreal setup.

**Desktop app:** the first start puts an icon on the desktop and in the Start menu. It opens Studio Desk in its own window, using Chrome or Edge. Closing the window keeps Studio Desk running for your phone and notifications. **Settings → Desktop app** starts it with Windows or really quits it. If it doesn't start, `%LOCALAPPDATA%\StudioDesk\desk.log` says why.

**On your phone or another computer:** open **Settings → Phone and other computers**. One click sets up a private address through Tailscale. Then scan two codes: the first gets the Tailscale app, the second Studio Desk, which you install like an app. Only your own Tailscale account can open it.

## Your everyday pages

You talk to one agent, the coordinator, here or in T3. It is the same conversation in both places. Studio Desk is where you play, look and decide.

- **Today** starts with what needs you, with pictures. Below it you see what each agent is doing right now, the newest picture of its work and how far the milestone is. Next to it: the Play button for the newest version, what changed since you last played, and your newest playtest notes. Write what should happen next in your own words. The small buttons write common messages for you, and nothing is sent until you press Send.
- **Your list** on Today shows every wish from your chats that isn't finished, from docs/requests.md in the project. Agents keep it with the director-requests skill. What you can try comes first, then what you asked twice, then what waits longest.
- **Missed messages:** Today warns you when a message you wrote more than an hour ago is newer than the list. It reads the chats on this PC. Messages you send to an agent on another computer aren't seen, so the lead there has to pass them on.
- **Reviews** shows one thing at a time: what it is, the pictures or how to play it, and one row of buttons for your answer. Videos wait until you press Play and run in step. Drag the bar to any moment, go frame by frame, choose half or quarter speed, or open the comparison in full screen. Keys: Space plays, comma and period step one frame, R starts again, F is full screen. **Draw** marks the spot you mean on a picture or a stopped video, and the agent gets that picture with your note. On the phone, A and B switch in the same place at the same moment. Your answer goes to the agent that asked, or to your coordinator. It is kept under **Your answers**, and if T3 couldn't be reached you can send it again from there. **Technical details** holds everything for developers.
- **Results of tasks** are in the same queue: yes, or no and what should change. With more than five, results nobody decided on for three days fold under **Older results**. **Close all** clears them. That sends, merges and deletes nothing, and Undo brings them back. **Already settled** does the same for one result.
- **Stages:** a milestone is divided into three to six steps with something to play or see at each. Today shows the path and where you are. Your coordinator proposes the stages once. After your yes it goes through them without asking at each one. The board shows only the next stage.
- **AI models** (**Settings**, or below the message box) sets which model does which work on this project: planning and design, code, everyday work and small jobs. Every list marks the recommended, the best, the cheapest and the fastest one. **Recommended**, **Only the best** and **Low cost** fill in all four at once. A model normally moves to its newest version by itself. Under **Stay on one version** you pick an exact one. Your coordinator gets the choice as a message.
- **Messages and answers** reach a working agent right away. It reads them between two steps, so you don't wait until it is finished. If a computer your agents used in the last week is offline, Today says so.
- **Automatic mode** (Today, **Start…**) lets your coordinator go through one milestone on its own, for at most the time you choose. It pauses when a question holds up the work and goes on after your answer. It stops when the milestone is done, when the coordinator hits an error or a usage limit, after two rounds without progress, or when you press Stop. It uses your AI account the whole time and gives agents no new rights: spending, publishing and changes to approved designs still need your yes. The PC has to stay awake with Studio Desk and T3 open.
- **Notifications:** Windows tells you when an agent asks or shows something and when automatic mode pauses or stops. A click opens it. Turn them off with `"notify": false` in sources.json. The phone gets them too, once you tap **Turn on** there. They are encrypted on your PC and go through the push service of the phone's browser.
- **Task board** shows the whole plan. Your coordinator keeps it current. Work that belongs to a bigger result is a step: it stays inside the main card and never asks you for a yes or no.
- **Playtest notes** lists what you and your testers wrote in the game, with screenshots.
- **Library** has the design, the story of the project and pictures.

Everything else is under **More**: design documents, agents, playtest data and the pages for developers.

**The Play button** starts files named `Play*.cmd` in the top folder of the project, like a double click. `Play.cmd` comes first, then the newest. Ask your coordinator for one if it is missing.

**Yellow notes on Today** warn about work that exists only on this PC, project rules that are too long for Codex to read completely (32 KB) and a drive with less than 25 GB free.

## For agents: show the director something

`POST /api/agents/show` puts a question, a result or a picture of running work on the review page. The [director-review skill](https://pompeiic.github.io/game-project-starter/#director-review) explains when to use which kind and brings a script. The fields are described at the top of `showcase.py`. Files must be png, jpg, webp, gif, mp4 or webm inside the project or its T3 workspace on this PC. Desk copies them to `shows` in its data folder, keeps answered ones for 14 days and uses at most about 1 GB. Without a submission, a busy agent's card shows the newest picture named in its messages.

## First review

1. Choose Add project. Connect a folder or outline a new game. For an existing folder put the design in docs/gdd.md and restart the file scan with Refresh.
2. Select Show me around on Today. Create a milestone with an observable win condition, then add a task with the initial state, steps and expected outcome.
3. Attach a screenshot or open Playtest notes. Desk reads report.json and an optional screenshot.png or screenshot.jpg in Saved/Playtest/Feedback/*.zip. A report needs a UUID id, created_utc, category and message. Only selected fields appear in the board. In new Unreal projects these zips come from the PlaytestFeedback plugin in the template.
4. Open Reviews. Record the version and your verdict. Keep engineering checks and human acceptance separate. Review local evidence before explicitly sharing anything via the [private team portal](../TEAM.md).

## Optional adapters

The board and documents stay readable while T3 is closed. Missing services can show Offline. Live playtest data (reports, sessions, performance) shows on Studio Desk's own pages when the project has a "playtest" block in %LOCALAPPDATA%\StudioDesk\sources.json under its absolute path: the backend url, its publishable key, the adminCheck function and optionally a crashes link and replayHint. setup.ps1 with -Project and -DashboardRepo writes it from a compatible dashboard checkout. Sign in once under Playtesting; Studio Desk keeps only an encrypted refresh token. Never put a secret or service key there. Set repository to the owner/repo for PR links. Keep integrations disabled for untrusted projects.

Use register_preview.py --help for a compiled Unreal preview with a matching editor module. Project-specific test scripts, packaged executable checks and automation filters require compatible build contracts. A configured build directory uses the executable setting for the game filename. The starter does not include any game content, test credentials or hosted backend.

## Optional private phone companion

Use a trusted PC. Keep the desktop server on loopback. Install Tailscale on the PC and phone and sign in as the same owner. With the project already registered, run the following from the Desk folder and restart Desk.

~~~powershell
uv run python phone_setup.py "D:\Games\MyProject" "D:\Games\SecondProject"
~~~

The setup uses the Tailscale CLI, records the owner and selected projects in the local phone.json file and adds tailnet HTTPS port 8443 for Desk. Keep this file private. Use a personal untagged machine, restrictive tailnet access rules and no Funnel. Do not put an alternative proxy in front of these listeners. They trust Tailscale identity headers from loopback. Other local processes on this single-user PC are trusted. These routes persist across reboots. Reserve the loopback port 45833 for Desk.

Open the printed HTTPS address on the phone with Tailscale active. Use Safari → Share → Add to Home Screen or Chrome → Install app. Then tap **Turn on** under notifications. On an iPhone this works only from the home screen icon. Keep the PC awake. Live playtest data appears once you are signed in on the PC. The companion may edit the selected board, record verdicts, write to the coordinator with files, answer agents, send feedback, ask for approved work to be added to the game, and start or stop automatic mode. These use your AI account, so keep your devices locked. Builds, starting programs, starting an agent for a single task, choosing models, settings, publishing, project creation and task deletion are desktop actions. The T3 shortcut assumes you already operate authenticated T3 at the same host on HTTPS port 443. This setup leaves that service alone.

To disable, check `tailscale serve status` and turn off only the ports still pointing to this installation with `tailscale serve --https=8443 off` and, if configured, `tailscale serve --https=8444 off`. Rename phone.json in the Desk data folder and restart Desk. Other services need no changes.

Design references include [Epic’s UnrealGameSync workflow](https://dev.epicgames.com/documentation/en-us/unreal-engine/horde-unrealgamesync-tutorial-for-unreal-engine), [Capcom’s production tracking](https://blogs.autodesk.com/media-and-entertainment/2026/04/23/the-production-infrastructure-behind-capcoms-monster-hunter-wilds/), [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) and [web app installation](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable).
