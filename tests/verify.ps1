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
    foreach ($doc in 'gdd','preproduction','references','ui-style-guide') {
        if (!(Test-Path "$project\docs\$doc.md")) {throw "Missing $doc"}
    }
    if ((Get-Command git.exe -ErrorAction SilentlyContinue) -and !(Test-Path "$project\.git")) {throw 'No local repository'}
    [IO.File]::WriteAllText("$project\docs\gdd.md",'keep design')
    foreach ($folder in '.agents','.claude') {
        if (@(Get-ChildItem "$project\$folder\skills" -Filter SKILL.md -File -Recurse -Force).Count -ne 10 -or !(Test-Path "$project\$folder\skills\game-ui-ux\SKILL.md")) {throw "Missing skills in $folder"}
    }
    foreach ($folder in '.agents','.claude') {
        foreach ($part in 'SKILL.md','scripts\lead_plan.py') {
            $expected=Join-Path $kit "template\.agents\skills\game-coordinator\$part"
            $actual=Join-Path $project "$folder\skills\game-coordinator\$part"
            if ((Get-FileHash $actual).Hash -ne (Get-FileHash $expected).Hash) {throw "Coordinator mismatch for $folder"}
        }
    }
    $research='skills\research-before-implementation\SKILL.md'
    foreach ($folder in '.agents','.claude') {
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
