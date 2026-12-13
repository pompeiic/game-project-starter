# Project starter for Windows

Clone this repository to use the starter and pull future updates. Choose **Use this template** on GitHub for an independent copy, or fork it to contribute changes upstream.

```powershell
git clone https://github.com/pompeiic/game-project-starter.git
cd game-project-starter
```

[Setup guide](https://pompeiic.github.io/game-project-starter/) · [Fab catalogue](https://pompeiic.github.io/game-project-starter/library.html)

## Download and start Studio Desk

Studio Desk comes with this clone. Double-click **Start Studio Desk.cmd** in the top folder. You can also use PowerShell.

~~~powershell
& '.\Start Studio Desk.cmd'
~~~

The launcher offers to install uv if missing. The first run downloads Python and the locked dependencies. Leave the console open and go to [Studio Desk](http://127.0.0.1:45831/). No Unreal Engine, T3 account, private clone or API key is required for the local board. Choose **Add project** and connect a trusted folder or start with an idea. Select **Start walkthrough** on Overview.

For an app icon choose Install app in Edge or Chrome. This shortcut still uses the local server. Close the server before updating with `git pull --ff-only`. Your private data stays under %LOCALAPPDATA%\\StudioDesk. Keep project files, accounts and feedback out of the starter repository. See the [Desk guide](studio-desk/README.md) for private dashboards, optional integrations and mobile access.

## Pre-production

Create a game in Studio Desk or run `start.ps1 -Destination <new-folder>` and connect that folder in Desk. The installer uses the same starter when passed `-Install -Project`. Fresh folders get local Git and LFS when available. Existing files are preserved. No game assets, remote or paid agent launch are included.

Start with M0 on the board. Audit tools, verify version control, agree on coordinator responsibilities, consolidate references, interview the director using the GDD prompts, choose the prototype foundation and break M1 into testable cards. The coordinator is a role described in AGENTS.md. Board progress stays local. Connecting the same folder again preserves progress.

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
- **Project** with -Install adds AGENTS.md, decision and verification templates, PR template, Git defaults and five skills under .agents/skills and .claude/skills. Existing files are preserved. For template-only use .\start.ps1 -Destination 'D:\Projects\Example'. For personal skills use .\start.ps1 -SkillsOnly -Destination "$HOME\.codex\skills". Restart the client to discover new skills.
- **FabCatalogue** exports a searchable HTML and CSV under %LOCALAPPDATA%\ProjectStarter\library from the local Epic v2 library snapshot. This is private user data. The index may lag the online account. Missing, paid, free, installed and licensed-for-redistribution are different states.
- **Backend and releases** remain separate. The game uses Supabase via HTTPS and fetches the signed Sentry CLI through its own symbol upload script. No migration, release, upload, paid generation or public hosting runs during setup.

## Accounts

-SignIn offers official GitHub, Codex and Claude Code login flows and opens installed Epic, Steam and T3 applications on request. Sign into SteamCMD interactively for SteamPipe. No password collection. Use Claude Code browser sign-in for subscriptions. Leave ANTHROPIC_API_KEY blank unless using API billing. WinGet installs the [official CLI](https://code.claude.com/docs/en/setup). Use `winget upgrade Anthropic.ClaudeCode` for updates. Use -ConfigureKeys for optional Gemini, Tripo, ElevenLabs, Supabase, Sentry and Steam account name settings. Leave a field blank to preserve or skip it.

The settings are Windows DPAPI ciphertext under %LOCALAPPDATA%\ProjectStarter\accounts, scoped to this Windows user and machine. Programs running as that user can decrypt them. Remove the corresponding .dpapi file to forget a saved entry. Startup does not change existing global environment variables. In a trusted PowerShell session run `.\accounts.ps1 -Activate` to populate that process and its future children. Close the shell and those children to end their access. Use `.\accounts.ps1 -ShowStatus` to check presence without displaying values. Do not put keys in URLs, the website, scripts, command arguments or source control. Provider billing and entitlement checks are separate.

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
