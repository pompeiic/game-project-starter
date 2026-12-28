# Studio Desk

Run **Start Studio Desk.cmd** from the starter folder. The workspace runs on loopback. Keep the server console open. Only use trusted project files and trusted tools on this single-user PC.

## Your everyday pages

You talk to one agent, the coordinator, here or in T3. It is the same conversation in both places. Studio Desk is where you play, look and decide.

- **Today** starts the newest version of the game and lists what changed since you last played. It shows what needs you, what agents are doing and your newest playtest notes. Write what should happen next in your own words. The small buttons write common messages for you, and nothing is sent until you press Send.
- **Your list** on Today shows every wish from your chats that isn't finished, from docs/requests.md in the project. Agents keep it with the director-requests skill. What you can try comes first, then what you asked twice, then what waits longest.
- **Missed messages:** Today warns you when a message you wrote more than an hour ago is newer than the list. It reads the chats on this PC. Messages you send to an agent on another computer aren't seen, so the lead there has to pass them on.
- **Reviews** holds results you can see or play. Say yes, or say no and what should change. With more than five in the queue, results nobody decided on for three days fold under **Older results**, grouped by round. **Close all** clears them. That sends, merges and deletes nothing, and Undo brings them back. **Already settled** does the same for one result.
- **Task board** shows the whole plan. Your coordinator keeps it current. Work that belongs to a bigger result is a step: it stays inside the main card and never asks you for a yes or no.
- **Playtest notes** lists what you and your testers wrote in the game, with screenshots.
- **Library** has the design, the story of the project and pictures.

Everything else is under **More**: design documents, agents, playtest data and the pages for developers.

**The Play button** starts files named `Play*.cmd` in the top folder of the project, like a double click. `Play.cmd` comes first, then the newest. Ask your coordinator for one if it is missing.

**Yellow notes on Today** warn about work that exists only on this PC, project rules that are too long for Codex to read completely (32 KB) and a drive with less than 25 GB free.

## First review

1. Choose Add project. Connect a folder or outline a new game. For an existing folder put the design in docs/gdd.md and restart the file scan with Refresh.
2. Select Show me around on Today. Create a milestone with an observable win condition, then add a task with the initial state, steps and expected outcome.
3. Attach a screenshot or open Playtest notes. Desk reads report.json and an optional screenshot.png or screenshot.jpg in Saved/Playtest/Feedback/*.zip. A report needs a UUID id, created_utc, category and message. Only selected fields appear in the board. In new Unreal projects these zips come from the PlaytestFeedback plugin in the template.
4. Open Reviews. Record the version and your verdict. Keep engineering checks and human acceptance separate. Review local evidence before explicitly sharing anything via the [private team portal](../TEAM.md).

## Optional adapters

The local board, documents and screenshots work independently. Agents need an authenticated T3 CLI. Missing services can show Offline. Live playtest data (reports, sessions, performance) shows on Studio Desk's own pages when the project has a "playtest" block in %LOCALAPPDATA%\StudioDesk\sources.json under its absolute path: the backend url, its publishable key, the adminCheck function and optionally a crashes link and replayHint. setup.ps1 with -Project and -DashboardRepo writes it from a compatible dashboard checkout. Sign in once under Playtesting; Studio Desk keeps only an encrypted refresh token. Never put a secret or service key there. Set repository to the owner/repo for PR links. Keep integrations disabled for untrusted projects.

Use register_preview.py --help for a compiled Unreal preview with a matching editor module. Project-specific test scripts, packaged executable checks and automation filters require compatible build contracts. A configured build directory uses the executable setting for the game filename. The starter does not include any game content, test credentials or hosted backend.

## Optional private phone companion

Use a trusted PC. Keep the desktop server on loopback. Install Tailscale on the PC and phone and sign in as the same owner. With the project already registered, run the following from the Desk folder and restart Desk.

~~~powershell
uv run python phone_setup.py "D:\Games\MyProject"
~~~

The setup uses the Tailscale CLI, records the owner and selected project in the local phone.json file and adds tailnet HTTPS port 8443 for Desk. Keep this file private. Use a personal untagged machine, restrictive tailnet access rules and no Funnel. Do not put an alternative proxy in front of these listeners. They trust Tailscale identity headers from loopback. Other local processes on this single-user PC are trusted. These routes persist across reboots. Reserve the loopback port 45833 for Desk.

Open the printed HTTPS address on the phone with Tailscale active. Use Safari → Share → Add to Home Screen or Chrome → Install app. Keep the PC awake. Live playtest data appears once you are signed in on the PC. The companion may edit the selected board, record verdicts and read the coordinator chat. Build, launch, agent dispatch, publishing, project creation and task deletion are desktop actions. The T3 shortcut assumes you already operate authenticated T3 at the same host on HTTPS port 443. This setup leaves that service alone.

To disable, check `tailscale serve status` and turn off only the ports still pointing to this installation with `tailscale serve --https=8443 off` and, if configured, `tailscale serve --https=8444 off`. Rename phone.json in the Desk data folder and restart Desk. Other services need no changes.

Design references include [Epic’s UnrealGameSync workflow](https://dev.epicgames.com/documentation/en-us/unreal-engine/horde-unrealgamesync-tutorial-for-unreal-engine), [Capcom’s production tracking](https://blogs.autodesk.com/media-and-entertainment/2026/04/23/the-production-infrastructure-behind-capcoms-monster-hunter-wilds/), [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) and [web app installation](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable).
