# Run in a clean Windows PowerShell process. Uses only synthetic account values.
$ErrorActionPreference='Stop'
$kit=Split-Path -Parent $PSScriptRoot
$testRoot=Join-Path ([IO.Path]::GetTempPath()) ('starter-'+[guid]::NewGuid())
$project=Join-Path $testRoot 'Hello World'
$previousLocal=$env:LOCALAPPDATA
try {
    foreach ($path in Get-ChildItem -LiteralPath $kit -Recurse -Filter '*.ps1') {
        $tokens=$null
        $errors=$null
        [void][Management.Automation.Language.Parser]::ParseFile($path.FullName,[ref]$tokens,[ref]$errors)
        if ($errors.Count) { throw "$path has parse errors: $errors" }
    }
    $apps=Get-Content (Join-Path $kit 'programs.json') -Raw | ConvertFrom-Json
    if (($apps.id | Sort-Object -Unique).Count -ne $apps.Count -or 'Anthropic.ClaudeCode' -notin $apps.id) { throw 'Check package IDs' }
    & (Join-Path $kit 'start.ps1') -Destination $project -PrivateGitHub -WhatIf
    if (Test-Path -LiteralPath $project) {throw 'Preview changed files'}
    & (Join-Path $kit 'start.ps1') -Destination $project
    $single = Join-Path $testRoot 'One skill'
    $starter = Join-Path $kit 'start.ps1'
    foreach ($bad in 'unknown-skill','..\other','*') {
        $blocked=$false
        try { & $starter -Destination $single -SkillsOnly -Skill $bad } catch { $blocked=$true }
        if (!$blocked -or (Test-Path $single)) { throw 'Invalid skill selection was accepted' }
    }
    & $starter -Destination $single -SkillsOnly -Skill playtest-triage
    if (@(Get-ChildItem $single -Directory).Count -ne 1 -or !(Test-Path "$single\playtest-triage\scripts\feedback_digest.py")) { throw 'Skill scope or companion missing' }
    $only = "$single\playtest-triage\SKILL.md"
    [IO.File]::WriteAllText($only,'local edits')
    & $starter -Destination $single -SkillsOnly -Skill playtest-triage
    if ((Get-Content $only -Raw) -ne 'local edits') { throw 'Skill overwrite' }
    $tools = Join-Path $testRoot 'Tool preview'
    & (Join-Path $kit 'setup.ps1') -Project $project -GameTools -ToolsRoot $tools -WhatIf
    if (Test-Path -LiteralPath $tools) { throw 'Tools preview wrote files' }
    $requirements = Get-Content -Raw (Join-Path $kit 'game-tools/requirements.txt')
    if ($requirements -notmatch 'playwright==' -or $requirements -notmatch 'mcp==' -or $requirements -notmatch '--hash=sha256:') {
        throw 'Missing game tool pins'
    }
    $blocked=$false
    try { & (Join-Path $kit 'start.ps1') -Destination $project -PrivateGitHub -WhatIf }
    catch { $blocked=$_.Exception.Message -like '*empty project folder*' }
    if (!$blocked) {throw 'Expected existing folder protection'}
    foreach ($doc in 'gdd','preproduction','references','ui-style-guide','requests') {
        if (!(Test-Path "$project\docs\$doc.md")) {throw "Missing $doc"}
    }
    if ((Get-Command git.exe -ErrorAction SilentlyContinue) -and !(Test-Path "$project\.git")) {throw 'No local repository'}
    [IO.File]::WriteAllText("$project\docs\gdd.md",'keep design')
    $skillCount=@(Get-Content (Join-Path $kit 'skills.json') -Raw | ConvertFrom-Json | ForEach-Object {$_}).Count
    if ($skillCount -lt 30) {throw 'Skill catalogue looks incomplete'}
    if ((Get-Item (Join-Path $kit 'template\AGENTS.md')).Length -gt 20KB) {throw 'Template AGENTS.md exceeds its own size rule'}
    $agreement=Get-Content "$project\AGENTS.md" -Raw
    foreach ($path in 'Content/ThirdParty/<Pack>/','Content/<Project>/<Feature>/') {
        if (!$agreement.Contains($path)) {throw "Missing Unreal content convention for $path"}
    }
    foreach ($folder in '.agents','.claude') {
        if (@(Get-ChildItem "$project\$folder\skills" -Filter SKILL.md -File -Recurse -Force).Count -ne $skillCount -or !(Test-Path "$project\$folder\skills\game-ui-ux\SKILL.md")) {throw "Missing skills in $folder"}
    }
    foreach ($folder in '.agents','.claude') {
        if (!(Test-Path "$project\$folder\skills\game-resource-index\references\resources.md")) {throw "Missing resource table for $folder"}
        foreach ($effectSkill in 'game-vfx','game-vfx-reviewer','asset-organization','game-foundation','unreal-code-structure','agent-briefs','worst-first') {
            $part="skills\$effectSkill\SKILL.md"
            $installed=Join-Path $project "$folder\$part"
            $source=Join-Path $kit "template\.agents\$part"
            if ((Get-FileHash -LiteralPath $installed).Hash -ne (Get-FileHash -LiteralPath $source).Hash) {
                throw "$effectSkill mismatch for $folder"
            }
        }
        foreach ($part in 'SKILL.md','scripts\lead_plan.py','references\placement.md','references\automatic-mode.md','references\release-and-upkeep.md') {
            $expected=Join-Path $kit "template\.agents\skills\game-coordinator\$part"
            $actual=Join-Path $project "$folder\skills\game-coordinator\$part"
            if ((Get-FileHash $actual).Hash -ne (Get-FileHash $expected).Hash) {throw "Coordinator mismatch for $folder"}
        }
    }
    $regression='skills\unreal-regression\SKILL.md'
    $research='skills\research-before-implementation\SKILL.md'
    foreach ($folder in '.agents','.claude') {
        if ((Get-FileHash "$project\$folder\$regression").Hash -ne (Get-FileHash "$kit\template\.agents\$regression").Hash) {
            throw "Unreal regression skill mismatch for $folder"
        }
        if ((Get-FileHash "$project\$folder\$research").Hash -ne (Get-FileHash "$kit\template\.agents\$research").Hash) {
            throw "Research skill mismatch for $folder"
        }
    }
    $sourceSkill=Join-Path $kit 'template\.agents\skills\game-ui-ux\SKILL.md'
    foreach ($folder in '.agents','.claude') {
        $copy=Join-Path $project "$folder\skills\game-ui-ux\SKILL.md"
        if ((Get-FileHash $copy).Hash -ne (Get-FileHash $sourceSkill).Hash) {throw "Skill content mismatch for $folder"}
    }
    if (!(Test-Path "$project\CLAUDE.md")) {throw 'Missing Claude instructions'}
    # PlaytestFeedback plugin and the feedback reader in playtest-triage.
    $plugin=Join-Path $project 'Plugins\PlaytestFeedback'
    $descriptor=Get-Content -Raw (Join-Path $plugin 'PlaytestFeedback.uplugin') | ConvertFrom-Json
    if ($descriptor.Modules[0].Name -ne 'PlaytestFeedback' -or $descriptor.Modules[0].Type -ne 'Runtime') {throw 'Invalid PlaytestFeedback descriptor'}
    $templatePlugin=Join-Path $kit 'template\Plugins\PlaytestFeedback'
    $pluginFiles=@(Get-ChildItem -LiteralPath $templatePlugin -Recurse -File -Force)
    if ($pluginFiles.Count -lt 20) {throw 'PlaytestFeedback plugin is incomplete'}
    foreach ($file in $pluginFiles) {
        $copy=Join-Path $plugin $file.FullName.Substring($templatePlugin.Length+1)
        if (!(Test-Path -LiteralPath $copy) -or (Get-FileHash -LiteralPath $copy).Hash -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {throw "Plugin copy differs: $($file.Name)"}
    }
    # Public privacy scan: generic patterns here; project-specific patterns only from an untracked file
    # named by STARTER_PRIVATE_DENY (one regular expression per line). This script is the scanner, so it is not scanned.
    $patterns=@('C:[\\/]Users[\\/]','/home/[a-z]','sb_secret_','sb_publishable_','sntrys_','\.supabase\.co','ingest\.[a-z.]*sentry\.io',
        'service_role','-----BEGIN [A-Z ]*PRIVATE KEY','[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
    if ($env:STARTER_PRIVATE_DENY) {
        if (!(Test-Path -LiteralPath $env:STARTER_PRIVATE_DENY)) {throw 'STARTER_PRIVATE_DENY names a missing file'}
        $patterns+=@(Get-Content -LiteralPath $env:STARTER_PRIVATE_DENY | Where-Object { $_.Trim() -and !$_.StartsWith('#') })
    }
    $scanned=@($pluginFiles)+@(Get-ChildItem -LiteralPath (Join-Path $kit 'template\.agents\skills\playtest-triage') -Recurse -File -Force)+
        @(Get-Item (Join-Path $kit "template\.agents\$regression"),(Join-Path $kit 'template\AGENTS.md'),(Join-Path $kit 'README.md'),(Join-Path $kit 'studio-desk\README.md'))
    foreach ($file in $scanned) {
        $text=[IO.File]::ReadAllText($file.FullName)
        foreach ($pattern in $patterns) { if ($text -cmatch $pattern) {throw "Private or personal data pattern in $($file.FullName)"} }   # case-sensitive, like git grep
    }
    $uv=(Get-Command uv.exe -ErrorAction Stop).Source
    $digest=Join-Path $kit 'template\.agents\skills\playtest-triage\scripts\feedback_digest.py'
    $selfTest=& $uv run --no-project --python 3.12 python -B $digest --self-test
    if ($LASTEXITCODE -or ($selfTest -join "`n") -notmatch 'PASS') {throw 'feedback_digest self-test failed'}
    foreach ($tool in 'director-requests\scripts\requests.py','feedback-to-rules\scripts\rules.py','director-review\scripts\show.py','game-ui-ux\scripts\check_icons.py') {
        $toolTest=& $uv run --no-project --python 3.12 python -B (Join-Path $project ".agents\skills\$tool") --self-test
        if ($LASTEXITCODE -or ($toolTest -join "`n") -notmatch 'PASS') {throw "$tool self-test failed"}
    }
    & $uv run --no-project --python 3.12 python -B (Join-Path $project '.agents\skills\director-requests\scripts\requests.py') (Join-Path $project 'docs\requests.md')
    if ($LASTEXITCODE) {throw 'The empty request list is invalid'}
    & $uv run --no-project --python 3.12 python -B (Join-Path $project '.agents\skills\feedback-to-rules\scripts\rules.py') check (Join-Path $project 'docs\director-rules.md')
    if ($LASTEXITCODE) {throw 'The empty rule list is invalid'}
    foreach ($folder in '.agents','.claude') {
        & $uv run --no-project --python 3.12 python -B (Join-Path $project "$folder\skills\asset-organization\scripts\test_import.py")
        if ($LASTEXITCODE) {throw "Import checks failed in $folder"}
        & $uv run --no-project --python 3.12 python -B (Join-Path $project "$folder\skills\unreal-code-structure\scripts\test_structure.py")
        if ($LASTEXITCODE) {throw "Structure checks failed in $folder"}
    }
    # Studio Desk reads a report written in the plugin's layout.
    $deskRoot=Join-Path $testRoot 'desk reports'
    $readBack=@'
import importlib.util, pathlib, sys
spec = importlib.util.spec_from_file_location('feedback_digest', sys.argv[1])
digest = importlib.util.module_from_spec(spec)
sys.modules['feedback_digest'] = digest
spec.loader.exec_module(digest)
root = pathlib.Path(sys.argv[2]).resolve()
folder = root / 'Saved' / 'Playtest' / 'Feedback'
folder.mkdir(parents=True)
digest.write_fixture(folder / '20260131-120000_0f8e2b7c.zip', digest.fixture_report())
sys.path.insert(0, sys.argv[3])
import production
rows, failures = production.reports(root)
print(len(rows), failures)
'@
    $deskResult=& $uv run --project (Join-Path $kit 'studio-desk') python -B -c $readBack $digest $deskRoot (Join-Path $kit 'studio-desk')
    if ($LASTEXITCODE -or (($deskResult | Select-Object -Last 1) -ne '1 0')) {throw "Studio Desk did not read the feedback fixture: $deskResult"}
    [IO.File]::WriteAllText("$project\AGENTS.md",'keep edits')
    & (Join-Path $kit 'start.ps1') -Destination $project
    if ([IO.File]::ReadAllText("$project\AGENTS.md") -ne 'keep edits') {throw 'Overwrote edits'}
    if ([IO.File]::ReadAllText("$project\docs\gdd.md") -ne 'keep design') {throw 'Overwrote GDD'}
    $env:LOCALAPPDATA=Join-Path $testRoot 'settings'
    function Read-Host {param($Prompt,[switch]$AsSecureString) ConvertTo-SecureString 'starter-test-value' -AsPlainText -Force }
    & (Join-Path $kit 'accounts.ps1') -Configure
    $key=Join-Path $env:LOCALAPPDATA 'ProjectStarter\accounts\ANTHROPIC_API_KEY.dpapi'
    if ((Get-Content -LiteralPath $key -Raw).Contains('starter-test-value')) {throw 'Plaintext key'}
    $value=ConvertTo-SecureString ([IO.File]::ReadAllText($key))
    if ([Net.NetworkCredential]::new('', $value).Password -ne 'starter-test-value') {throw 'Credential roundtrip failed'}
    Write-Output 'PASS Windows starter'
} finally {
    $env:LOCALAPPDATA=$previousLocal
    if ((Split-Path -Leaf $testRoot) -match '^starter-[a-f0-9-]{36}$' -and (Test-Path -LiteralPath $testRoot)) {
        [IO.Directory]::Delete($testRoot,$true)
    }
}
