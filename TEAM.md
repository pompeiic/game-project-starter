# Hybrid game workspace

| Location | Responsibility | Access |
|---|---|---|
| Local workstation | Game source, builds, test logs, agent sessions, raw evidence and decisions | Operator |
| Existing playtest service | Feedback, sessions, replays, performance and crashes | Authenticated testers and authorized staff |
| Private GitHub repository | Reviewed summaries and selected screenshots | People with repository access |
| Public starter | Installer, examples and documentation | Public |

There is no public Studio Desk endpoint. The portal uses GitHub's authenticated repository view. There is no separate hosted app or token in the browser. The starter includes a standalone publisher and a connection understood by compatible Studio Desk installations. Studio Desk and a compatible private playtest dashboard are optional installations. Setup does not deploy a playtest backend or configure tester accounts.

## Connect each PC

1. Create a dedicated **private**, non-fork GitHub repository with an initial README and a main branch. Use a separate repository for each audience. Check organization base permissions, teams, installed apps and outside collaborators. Assign Read to reviewers and Write only to publishers. Keep the repository private. Git history retains old snapshots.
2. Install GitHub CLI and uv with the starter. Run `gh auth login` on each publishing workstation. Use an account with permission for the chosen repository. Readers only need a browser.
3. In a clone of this starter, run the following against an existing project. Replace the sample values. Omit -Install when linking an existing folder to avoid scaffolding.

~~~powershell
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo 'YOUR-ORG/example-reviews' -WhatIf
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo 'YOUR-ORG/example-reviews'
~~~

The connection checks repository identity and visibility. Only the canonical name and numeric repository ID are saved under %LOCALAPPDATA%\ProjectStarter\teams, keyed by local path. To change destinations, inspect the mapping path printed on a conflicting connection and remove just that mapping. Disconnecting does not revoke anyone's GitHub access or delete previously shared files.

## Optional local Desk and playtest channels

For teams with access to compatible source repositories, run the following in the starter after signing in to GitHub. Use your actual repository names. Only clone sources you trust. Run on the workstation where you want these local tools. If Git has no GitHub credential helper, run `gh auth setup-git` after signing in.

~~~powershell
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo YOUR-ORG/example-reviews -DeskRepo OWNER/studio-desk -DashboardRepo YOUR-ORG/studio-dashboard -WhatIf
.\setup.ps1 -Project 'D:\Projects\Example' -TeamRepo YOUR-ORG/example-reviews -DeskRepo OWNER/studio-desk -DashboardRepo YOUR-ORG/studio-dashboard
~~~

Omit -DashboardRepo if you only need local reports. The launcher is %LOCALAPPDATA%\ProjectStarter\StudioDesk\Start Studio Desk.cmd unless you specify -ToolsRoot. Review the checkout, launch it and connect your project folder. Use -TeamRepo alone on a PC with an existing Desk. Setup preserves existing checkouts and refuses a different origin. Use git pull --ff-only in each clone to update.

The dashboard option links the existing authenticated playtest web app to Studio Desk on loopback. It requires the compatible project adapter in your Desk installation. The setup preserves existing sources.json values and does not replace a different configured dashboard. It also gives the project a playtest block, so Studio Desk shows reports, sessions and performance on its own pages. Restart Desk after changing connections, then sign in once under Playtesting. Never expose the local ports to the network.

## Share one review

In Studio Desk, open Reviews, choose the task, select **Share review**, edit the public-facing text for your team and opt into individual images. Inspect the preview and destination before publishing. The private portal opens from the same page. Other local review data remains on your computer.

Without Studio Desk, save a draft outside source control, for example in your personal drafts folder.

~~~json
{"title":"Tutorial pacing","status":"Retest","summary":"Repeat the first objective with the shorter hint."}
~~~

~~~powershell
$draft = "$HOME\Documents\review.json"
uv run --no-project --python 3.12 python team_portal.py 'D:\Projects\Example' --draft $draft
uv run --no-project --python 3.12 python team_portal.py 'D:\Projects\Example' --draft $draft --publish
~~~

For up to four images, add --with pillow before python and one --image PATH per screenshot after the draft argument. The publisher re-encodes images and omits original filenames and metadata. Check all visible pixels manually. Text checks reject common paths and credential patterns but cannot recognize every secret. Use only material authorized for the whole repository audience.

States are For review, Changes requested, Retest, Accepted and Deferred. The command prints a preview and requires the exact destination before upload. No background sync occurs. Each distinct export adds a Markdown folder under reviews. Existing commits remain available and concurrent updates cannot force-overwrite the branch. If interrupted, inspect the repository before retrying. To revoke access use GitHub settings. If a secret is disclosed, rotate it immediately.

External playtesters should use the existing game reporting channel. Keep service credentials, playtest archives, recordings, crash dumps, local file paths, agent conversations and deployment controls out of the team repository.
