# Make your game with AI agents

You describe what you want and play the results. Agents write the code, build the art and test it. This kit sets up a Windows PC, gives the agents 44 game development skills and comes with Studio Desk, a local app where you play, look and decide.

The kit is free. Your agents run in the free app T3 Code and use your own Claude or ChatGPT subscription. The first start helps you set up both.

![Studio Desk: play the newest version, see what needs you, write what should happen next](docs/studio-desk-today.png)

## Start here

1. [Download the kit](https://github.com/pompeiic/game-project-starter/archive/refs/heads/main.zip), unzip it and open **Start Studio Desk.cmd**. Windows may ask you to confirm a file from the internet. The first start downloads what it needs, opens T3 Code and takes you to the sign-in for Claude or ChatGPT. After that you open Studio Desk with its icon.
2. Choose **Add project** and answer four questions about your game. Rough answers are fine.
3. Write what should happen first on **Today**. That starts your coordinator, the one agent you talk to. It leads all the others.

[T3 Code](https://github.com/pingdotgg/t3code) is the app the agents run in. One subscription is enough. With both, one can check the other's work. Studio Desk uses the official sign-ins and never sees your password. A finished Unreal game also needs Unreal Engine from Epic and the tools under [Full development setup](#full-development-setup).

**A normal day:** press Play. Write notes in the game when something bothers you. Tell the coordinator what comes next. Look at the results and say yes or no, or draw on the picture what should change. Scan a code to get Studio Desk on your phone. It can tell you when an agent needs you.

**Costs stay low:** the strong models plan, build and check. Small defined jobs go to the cheapest ones, and only when a test can prove the result. You choose per project which model does planning, code, everyday work and small jobs, with the recommended, best, cheapest and fastest one marked.

**From idea to release:** new projects start with these milestones on the board. Each ends with your decision to continue, change or stop. Agents divide a milestone into three to six stages first, the biggest risk at the start, and build them one by one after your yes.

| Milestone | Move on when |
|---|---|
| M0 Pre-production | One page names the fantasy, the core loop and the biggest risk. |
| M1 Grey box | You want another round without art, story or rewards. |
| M2 First playable | The whole loop runs in the game engine, including losing and trying again. |
| M3 Vertical slice | One short section has final quality, and you know what it cost. |
| M4 External playtest | People outside the team understand it and want to play again. |
| M5 Alpha | Every planned feature is in. |
| M6 Beta and release | Only fixes remain and the release candidate passed its checks. |

The grey box is a small playable version made of plain shapes. A Three.js page in the browser is enough to test rules, economy or strategy. Combat feel, camera and animation belong in the game engine. The [vertical-slice](template/.agents/skills/vertical-slice/SKILL.md) skill helps your agent choose.

**Nothing is built blindly.** Before the first prototype, agents look at how good games solve the same thing and what already exists: systems built into the engine, official samples and very well-known frameworks, not random store kits. For a racing game that means Unreal's own vehicle system and its template with laps and checkpoints. For movement it means Epic's Game Animation Sample. They try the best candidate, write one page and ask you once. The [game-foundation](template/.agents/skills/game-foundation/SKILL.md) skill describes it. [unreal-code-structure](template/.agents/skills/unreal-code-structure/SKILL.md) and [asset-organization](template/.agents/skills/asset-organization/SKILL.md) settle where code and assets belong, each with a check.

**You don't need to know the skills.** Say what you want in your own words. The project rules contain a table that leads from everyday wishes to the right ones.

Agents only know what you agreed on if it is written down and short. Five skills take care of what usually goes wrong: [director-requests](template/.agents/skills/director-requests/SKILL.md) keeps every wish in one list until it is done. [feedback-to-rules](template/.agents/skills/feedback-to-rules/SKILL.md) turns your criticism into rules and checks for all similar work, so you don't have to repeat it. [director-review](template/.agents/skills/director-review/SKILL.md) puts questions and results in front of you with pictures and videos to choose from. [playtest-handoff](template/.agents/skills/playtest-handoff/SKILL.md) makes agents tell you how to start a version, what to look at and what is missing. [project-rules](template/.agents/skills/project-rules/SKILL.md) keeps the project's instructions short enough to be read.

# For developers

[Explore all 44 skills](https://pompeiic.github.io/game-project-starter/#skills) | [Playtest field guide](https://pompeiic.github.io/game-project-starter/#field-guide) | [VFX workflow](#gameplay-vfx-workflow) | [Review examples and sources](SKILLS.md)

Select one skill in a downloaded copy of the starter. For Claude Code, change `.agents` to `.claude`. Existing files are preserved. Add `-WhatIf` to preview.

```powershell
.\start.ps1 -SkillsOnly -Skill game-quality-audit -Destination 'D:\Projects\Example\.agents\skills'
```

Clone this repository to use the starter and pull future updates. Choose **Use this template** on GitHub for an independent copy, or fork it to contribute changes upstream.

```powershell
git clone https://github.com/pompeiic/game-project-starter.git
cd game-project-starter
```

[Setup guide](https://pompeiic.github.io/game-project-starter/) · [Fab catalogue](https://pompeiic.github.io/game-project-starter/library.html)

## Motion and production resources

[Browse the production directory](https://pompeiic.github.io/game-project-starter/#resources) to find character, PBR, sound, VFX, accessibility and performance tools. Each link has a practical check and a related skill. The directory is available in the offline page too. External tools and content are separate downloads.

Create a missing move from [key poses](https://pompeiic.github.io/game-project-starter/#animation-key-poses). Start with [motion capture](https://pompeiic.github.io/game-project-starter/#character-motion-capture) for raw footage. Compare [reference poses](https://pompeiic.github.io/game-project-starter/#animation-reference-matching) before adjusting [joint motion](https://pompeiic.github.io/game-project-starter/#animation-biomechanics) or [hand contact](https://pompeiic.github.io/game-project-starter/#animation-prop-interaction). Use [curve polish](https://pompeiic.github.io/game-project-starter/#animation-curve-polish) for residual jumps and [secondary motion](https://pompeiic.github.io/game-project-starter/#animation-secondary-motion) for attachments.

Use the [resource index skill](template/.agents/skills/game-resource-index/SKILL.md) to record the exact revision and working example in your own project. Regenerate the catalogue with `python build_catalogue.py` after editing the skill cards or [source table](template/.agents/skills/game-resource-index/references/resources.md).

## Gameplay VFX workflow

Start with the [production skill](template/.agents/skills/game-vfx/SKILL.md) and finish with an [independent gameplay review](template/.agents/skills/game-vfx-reviewer/SKILL.md). For a new effect, choose a still and a short motion reference, then compare the playable version from the real camera with the HUD on. The guide includes an optional Nano Banana 3 and Muse Video 2 example. The offline route needs no service account.

For an existing effect, reuse the approved reference. Start with one change and one matched cast. Check where the effect hits, what the enemy does and when the player can safely act again.

Install both skills from the cloned starter. Existing files are preserved. Compare local edits before updating a previous installation.

```powershell
foreach ($skill in 'game-vfx','game-vfx-reviewer') {
    .\start.ps1 -SkillsOnly -Skill $skill -Destination 'D:\Projects\Example\.agents\skills'
}
```

[Browse VFX production](https://pompeiic.github.io/game-project-starter/#game-vfx) · [Try the review field check](https://pompeiic.github.io/game-project-starter/#field-guide/game-vfx-reviewer)

## Loading screens and recovery

Use [loading-recovery](template/.agents/skills/loading-recovery/SKILL.md) for startup, map travel and room changes in the same world. The Unreal guide covers Lyra CommonLoadingScreen, MoviePlayer, input handoff and a playable return after defeat. It includes a test for a character who stays down when the menu says the room is ready.

## Local sound pass workflow

Use the [game-audio skill](template/.agents/skills/game-audio/SKILL.md#generate-a-local-sound-pass) to replace or prototype a game's sounds with a local generator such as [Mirli](https://github.com/mirli-ai/soundbox). Its MCP server runs on the local machine and needs no account. Start from the events the game fires, then pick models whose licences fit the project and record each take's model, licence and seed. Keep generated files and receipts out of public repositories.

Install the generated takes as a switchable source with per-cue fallback, an A/B page and a one-step rollback. Each cue keeps its original trigger. Check loudness against what plays today and confirm in an offline engine render that each take is heard on its beat. Then listen on real speakers before approving the set.

```powershell
.\start.ps1 -SkillsOnly -Skill game-audio -Destination 'D:\Projects\Example\.agents\skills'
```

[Browse game audio](https://pompeiic.github.io/game-project-starter/#game-audio) · [Try the field check](https://pompeiic.github.io/game-project-starter/#field-guide/game-audio)

## Download and start Studio Desk

Studio Desk comes with this clone. Double-click **Start Studio Desk.cmd** in the top folder. You can also use PowerShell.

~~~powershell
& '.\Start Studio Desk.cmd'
~~~

The launcher offers to install uv if missing. The first run downloads Python and the locked dependencies. Leave the console open and go to [Studio Desk](http://127.0.0.1:45831/). No Unreal Engine, T3 account, private clone or API key is required for the local board. Choose **Add project** and connect a trusted folder or start with an idea. Select **Show me around** on Today.

For an app icon choose Install app in Edge or Chrome. This shortcut still uses the local server. Close the server before updating with `git pull --ff-only`. Your private data stays under %LOCALAPPDATA%\\StudioDesk. Keep project files, accounts and feedback out of the starter repository. See the [Desk guide](studio-desk/README.md) for live playtest data, optional integrations and mobile access.

## Pre-production

Create a game in Studio Desk or run `start.ps1 -Destination <new-folder>` and connect that folder in Desk. The installer uses the same starter when passed `-Install -Project`. Fresh folders get local Git and LFS when available. It also adds scripts/hooks/guard.ps1 with a Claude Code hook (.claude/settings.json) that blocks risky deletes through linked folders, merges or pushes to main from a lead worktree, and lead edits in the main checkout. Existing files are preserved. Select **Create a private GitHub repository and push main** in Studio Desk, or pass -PrivateGitHub to start.ps1 or setup.ps1 -Install -Project for a fresh folder. Sign in with gh auth login first and configure Git commit identity. This commits the generated files (including brief and references), creates a private repository under the active account using the module or sanitized folder name, checks privacy and verifies remote main. Existing repositories are never adopted. Open **Changes** in Studio Desk for the GitHub link. Leave the option off for local work. If publication fails, check the reported step and local Git status before retrying manually.

New projects use [research-before-implementation](template/.agents/skills/research-before-implementation/SKILL.md) before choosing a technical approach. Small edits start with the local implementation. Larger changes and recurring problems require current primary sources, a comparison and a practical test. The skill includes Unreal Engine examples. Existing projects keep their own AGENTS.md. To adopt the default there, copy the [research instruction](template/AGENTS.md#research-before-implementation) after installing the skill.

The game-ui-ux skill guides new games from three interactive design directions through the first playable UI. The Studio Desk concept and implementation cards call the skill. The first pass covers the game’s core interaction, live HUD, real settings, persistence, supported inputs and visual verification. Use docs/ui-style-guide.md to capture the selected direction. No external game assets or paid agent launch are included.

Start with M0 on the board. Audit tools, verify version control, agree on coordinator responsibilities, consolidate references, interview the director using the GDD prompts, choose the prototype foundation and break M1, the grey box, into testable cards. Interface concepts follow in M2, after the loop is proven. The coordinator is a role described in AGENTS.md. Board progress stays local. Connecting the same folder again preserves progress.

## Full development setup

Edit programs.json to change installed applications. Keep detection and installation switches in setup.ps1, provider prompts in accounts.ps1 and reusable files in template. Run `powershell -NoProfile -ExecutionPolicy Bypass -File tests/verify.ps1` in a clone before pushing changes. The starter can be used without the game repository.

In the starter folder, open PowerShell. A plain check makes no changes. Choose a project outside this starter. A fresh checkout should have Git and Git LFS active before pulling large binary assets.

```powershell
.\setup.ps1
.\setup.ps1 -Project 'D:\Projects\Example' -Install -BlenderMcp -WhatIf
.\setup.ps1 -Project 'D:\Projects\Example' -Install -BlenderMcp -SignIn -ConfigureKeys
```

If local scripts are disabled, review them first. For a single invocation use `powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1` with the same switches. Do not change the machine-wide execution policy.

## Hybrid workspace

[Connect a private team portal](TEAM.md) to share selected reviews from Studio Desk or the standalone publisher. Keep build and agent execution local and collect external playtests through your existing authenticated service.

~~~powershell
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo 'YOUR-ORG/example-reviews' -WhatIf
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo 'YOUR-ORG/example-reviews'
~~~

## Scope

- **Install** uses [WinGet](https://aka.ms/getwinget) to install missing entries from programs.json. Review vendor agreements and elevation prompts. Installs Git, LFS, GitHub CLI, uv, Python 3.12, FFmpeg, Blender 5.1.1, Visual Studio 2026 Community with game development C++ and Windows SDK, Epic Games Launcher, Steam, SteamCMD, Codex CLI, Claude Code and T3 Code. A compatible existing application may be reused. It does not upgrade existing software. Restart the shell after new tools change PATH and rerun the check. For existing Visual Studio installations use Modify for missing workloads. Verify your eligibility for Community or supply a licensed installation.
- **Unreal Engine** is a separate Epic download. Sign in, open Unreal Engine → Library, install 5.8 and refresh Fab Library. Supply -EnginePath for a custom engine location. Game assets, private repositories, Unreal plugins, local MCP endpoints and distribution credentials belong to the individual project. This starter never copies them.
- **Project** with -Install adds AGENTS.md, decision and verification templates, PR template, Git defaults and 44 skills including [unreal-regression](template/.agents/skills/unreal-regression/SKILL.md) for focused Unreal tests, game-coordinator for automatic lead assignment, game-ui-ux for concept reviews and style guides, dev-journal for the illustrated development story and disk-cleanup for a daily cleanup of old workspaces and builds on each machine under .agents/skills and .claude/skills. Existing files are preserved. For template-only use .\start.ps1 -Destination 'D:\Projects\Example'. For personal skills use .\start.ps1 -SkillsOnly -Destination "$HOME\.codex\skills". Restart the client to discover new skills. New Unreal projects also get the PlaytestFeedback plugin (in-game report with screenshots, log and performance; local first).
- **FabCatalogue** exports a searchable HTML and CSV under %LOCALAPPDATA%\ProjectStarter\library from the local Epic v2 library snapshot. This is private user data. The index may lag the online account. Missing, paid, free, installed and licensed-for-redistribution are different states.
- **Backend and releases** remain separate. The game uses Supabase via HTTPS and fetches the signed Sentry CLI through its own symbol upload script. No migration, release, upload, paid generation or public hosting runs during setup.

## Accounts

-SignIn offers official GitHub, Codex and Claude Code login flows and opens installed Epic, Steam and T3 applications on request. Sign into SteamCMD interactively for SteamPipe. No password collection. Use Claude Code browser sign-in for subscriptions. Leave ANTHROPIC_API_KEY blank unless using API billing. WinGet installs the [official CLI](https://code.claude.com/docs/en/setup). Use `winget upgrade Anthropic.ClaudeCode` for updates. Use -ConfigureKeys for optional Gemini, Tripo, ElevenLabs, Supabase, Sentry and Steam account name settings. Leave a field blank to preserve or skip it.

The settings are Windows DPAPI ciphertext under %LOCALAPPDATA%\ProjectStarter\accounts, scoped to this Windows user and machine. Programs running as that user can decrypt them. Remove the corresponding .dpapi file to forget a saved entry. Startup does not change existing global environment variables. In a trusted PowerShell session run `.\accounts.ps1 -Activate` to populate that process and its future children. Close the shell and those children to end their access. Use `.\accounts.ps1 -ShowStatus` to check presence without displaying values. Do not put keys in URLs, the website, scripts, command arguments or source control. Provider billing and entitlement checks are separate.

## Background game tools

A full Windows install with `-Project` prepares a separate Python 3.12 environment under the local ProjectStarter tools folder. It installs hash-checked [Playwright](https://github.com/microsoft/playwright) and the MCP Python SDK, then checks the installed Edge browser and Blender in the background. The check uses a synthetic triangle in a temporary project and opens no desktop windows.

On an existing workstation with uv, Microsoft Edge and Blender, install or verify just these tools without scaffolding a project or changing any accounts.

```powershell
.\setup.ps1 -Project 'D:\Projects\Example' -GameTools -WhatIf
.\setup.ps1 -Project 'D:\Projects\Example' -GameTools
```

For T3, use the printed command and four arguments as a project-scoped stdio server named `blender-assembly`. The interpreter runs the local bridge with `-I`, then the server path, project folder and Blender executable. Keep those absolute paths on the workstation. Setup leaves T3 registration to the project coordinator. Codex CLI registration remains an independent option. Browser tests cover HTML concepts. Check a native game in its engine.

To update versions, edit `game-tools/requirements.in` and regenerate with `uv pip compile game-tools/requirements.in --python-version 3.12 --python-platform windows --no-header --no-annotate --only-binary=:all: --generate-hashes -o game-tools/requirements.txt`. Rerun the isolated check. Use a separate tools root when testing incompatible bridge changes.

## Blender assembly

-BlenderMcp with -Project copies the versioned server under %LOCALAPPDATA%\ProjectStarter and registers a project-named server in the Codex CLI profile. Registration is visible to that profile. Use the T3 project MCP settings for T3-hosted clients, with the same uv executable and arguments. Only configure one copy per client. The first run downloads the MCP Python SDK with uv. Use -BlenderPath for a custom executable.

1. Put trusted GLB, FBX and BVH files in the chosen project's ArtSource directory. Use find_parts to list matches. Untrusted import files may reference other resources. The path checks are not a security sandbox.
2. Call assemble with a list of parts. Example input follows.

```json
{"parts":[{"file":"Workshop/hall.glb"},{"file":"Workshop/sign.glb","parent":0,"position":[0,3,4]}],"frame":1}
```

3. Positions use metres, rotations use XYZ degrees. A bone attachment references an earlier part and its exact bone name. BVH clips use centimetres and import as separate armatures. Bind meshes and retarget animation separately.
4. Call preview with the returned assembly name. Results live in fresh Saved/BlenderAssembly folders. The worker starts a separate background Blender, disables auto-execution, and offers no general-purpose Python command. Never share private output inadvertently.

## Updating the guide

GitHub Pages serves the root of the main branch. Edit `index.html` alongside setup changes. Keep raw library exports and game files outside the repository. With permission to publish the catalogue, run `python public_catalogue.py path/to/FabLibrary.csv . --date YYYY-MM-DD` and review the public titles and listing links in the diff before committing.

## Unreal content folders

Keep vendor packs in `Content/ThirdParty/<Pack>/` and the game's own work in `Content/<Project>/<Feature>/`. Use one project short name, such as the module name Studio Desk creates. For example, leave a chair in `Content/ThirdParty/OfficePack/` and put the lobby that uses it in `Content/Orchard/Lobby/`. That lets the team refresh a pack without overwriting its own work.

Use the [Unreal asset organization skill](template/.agents/skills/asset-organization/SKILL.md) before import. Group studio assets by feature, then by type when helpful. Name them `Prefix_Name_Descriptor_Variant` with the last two parts optional, such as `Lobby/Materials/MI_Chair_Green`. The included check compares Content before and after each batch, including ignored files.

Keep plugin content and required vendor paths intact. For existing projects, follow the [Asset Pipeline migration checks](template/.agents/skills/asset-pipeline/SKILL.md#existing-projects) before moving packages.

## Windows Unreal setup without T3

Start Studio Desk and choose **Add project**. Enter a game name, the design brief and an optional UE 5.8 C++ module name such as `Orchard`. Use a short identifier without spaces. Git and Git LFS must be on PATH. An empty module field keeps the planning-only workflow. For an existing planning folder use **Today → Unreal setup**. Connect only trusted folders. The setup action preserves existing files and refuses to scaffold over an existing Unreal project.

1. Choose **Build editor target** to run the local UE 5.8 UnrealBuildTool with three parallel actions. Install Unreal 5.8 in the default Epic location and the Visual Studio C++ game workload first. Building executes local project rules. See `Saved/Logs/StudioBuild.log`.
2. Use the [Unreal content folders](#unreal-content-folders) above. Studio Desk excludes `Content/ThirdParty/` and `private/` from Git. Close the target project before importing. Keep source packs outside the game's Content tree.
3. For official Epic downloads, add the packs to a separate blank staging project or create the sample through the launcher. Place its Content folder under `private/Fab/<pack>/Content/` and choose **Import staged packs**. Keep Unreal plugin installations in Epic Launcher.
4. For optional unattended downloads, choose **Open Fab Downloader to sign in**. This explicitly runs the independent [Fab Downloader](https://github.com/Fobal/fab-downloader) 1.3.2 via uv. It uses unofficial Epic interfaces and may stop working. Sign in directly in that app and close it. Studio Desk never asks for the authorization code. Enter exact owned titles one per line and choose **Download and import**. The batch uses the existing downloader session with no browser interaction. Missing titles or incompatible versions need review. A project can explicitly pin an earlier UE5 content-only pack in the optional `contentVersions` map in `Data/FabAssets.json`, keyed by exact title. Verify the assets in the target engine. Sample projects and code plugins do not accept this fallback. The project default list is `Data/FabAssets.json` with version 1 and a titles array. Local edits to the list stay in the current browser.
5. For large assets enter a mounted Drive parent path and choose **Create folder**. **Archive packs** creates a TAR per imported pack and SHA-256 MANIFEST.txt under `<Module>-ThirdParty`. **Download, import and archive** chains all three steps. Only use storage permitted for these assets and users. **Restore packs** on a second machine checks the manifest and recreates the vendor folders. Files with conflicting contents stop that pack. Existing packs are never deleted or overwritten. Drive sync happens separately.
6. Reopen the editor, check references and package a test build. The importer copies Unreal packages and MP4, BK2 and WebM media, preserves the source and adds Core Redirects. It does not merge third-party configuration, code or plugin binaries, retarget rigs or wire gameplay. Review those dependencies in the source project. Keep the Desk server running during jobs. Reopen **Unreal setup** to see background progress.

For scripted setup use `uv run --no-project --python 3.12 python unreal_setup.py setup --root <existing-folder> --module Orchard` in the Desk runtime folder. Other actions are `download`, `import`, `prepare`, `archive` and `restore`. Use `--drive <mounted-parent>` for storage actions. No agent or T3 installation is needed.

The Windows starter also accepts `./start.ps1 -Destination D:\Games\Orchard -UnrealModule Orchard` or `./setup.ps1 -Install -Project D:\Games\Orchard -UnrealModule Orchard`.

## Coordinator requests

Ask the coordinator for the desired outcome. The game-coordinator skill assigns independent jobs to eligible machines using current load, reserves shared files, queues overlapping edits and reports results back to the same conversation. It uses the project’s available agent and board tools. Setup installs instructions and a local planning helper. It starts no service or agent. The coordinator dispatches when handling a work request, subject to runtime permissions. A progress question starts no work. Keep approval for integration separate.
