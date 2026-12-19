[CmdletBinding(SupportsShouldProcess)]
param([Parameter(Mandatory)][string]$Destination,[switch]$SkillsOnly,[ValidatePattern('^[a-z0-9][a-z0-9-]+$')][string]$Skill,[switch]$PrivateGitHub,[ValidatePattern("^[A-Za-z][A-Za-z0-9_]{1,39}$")][string]$UnrealModule)
$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot 'template'
if ($SkillsOnly) { $root = Join-Path $root '.agents/skills' }
$scope = $root
if ($PSBoundParameters.ContainsKey('Skill')) {
    if (!$SkillsOnly -or !$Skill) { throw 'Select a skill with -SkillsOnly -Skill NAME' }
    $scope = Join-Path $root $Skill
    if (!(Test-Path -LiteralPath (Join-Path $scope 'SKILL.md') -PathType Leaf)) { throw "Unknown skill $Skill" }
}
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
$fresh = !(Test-Path -LiteralPath $target) -or !(Get-ChildItem -LiteralPath $target -Force | Select-Object -First 1)
if ($PrivateGitHub -and (!$fresh -or $SkillsOnly)) {
    throw 'Private GitHub setup requires a new, empty project folder.'
}
$files = @(Get-ChildItem -LiteralPath $scope -Recurse -File -Force | Where-Object {
    $_.FullName -notmatch '[\\/](?:\.ruff_cache|__pycache__|\.pytest_cache)[\\/]'
})
if (!$files.Count) { throw 'Empty template' }
foreach ($file in $files) {
    $relative = $file.FullName.Substring($root.Length + 1)
    $destinations = @($relative)
    if (!$SkillsOnly -and ($relative -match '^\.agents[\\/]skills[\\/]')) {
        $destinations += ($relative -replace '^\.agents', '.claude')
    }
    foreach ($relative in $destinations) {
        $path = Join-Path $target $relative
        if (Test-Path -LiteralPath $path) { Write-Output "Preserved $relative"; continue }
        $parent = Split-Path -Parent $path
        for ($dir = $parent; $dir; $dir = Split-Path -Parent $dir) {
            if ((Test-Path -LiteralPath $dir) -and ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Refusing to follow an existing link at $dir"
            }
            if ($dir -eq $target) { break }
        }
        if ($PSCmdlet.ShouldProcess($path, 'Create')) {
            [void][IO.Directory]::CreateDirectory($parent)
            [IO.File]::Copy($file.FullName,$path,$false)
            Write-Output "Created $relative"
        }
    }
}

if ($fresh -and !$SkillsOnly -and $PSCmdlet.ShouldProcess($target, 'Initialize local Git and LFS')) {
    if (Get-Command git.exe -ErrorAction SilentlyContinue) {
        & git.exe -C $target init -b main
        if ($LASTEXITCODE -eq 0) { & git.exe -C $target lfs install --local }
        if ($LASTEXITCODE -ne 0) { Write-Warning 'Verify Git and LFS setup on the M0 board.' }
    } else { Write-Warning 'Install Git and LFS before adding binary assets.' }
}

if ($UnrealModule -and !$SkillsOnly -and $PSCmdlet.ShouldProcess($target, 'Create UE 5.8 C++ project')) {
    & uv run --no-project --python 3.12 python (Join-Path $PSScriptRoot 'studio-desk/unreal_setup.py') setup --root $target --module $UnrealModule
    if ($LASTEXITCODE -ne 0) { throw 'Unreal setup failed. Existing files were preserved.' }
}

if ($PrivateGitHub -and $PSCmdlet.ShouldProcess($target, 'Create a private GitHub repository and push main')) {
    $publishArgs = @('--root', $target)
    if ($UnrealModule) { $publishArgs += @('--module', $UnrealModule) }
    & uv run --no-project --python 3.12 python (Join-Path $PSScriptRoot 'studio-desk/github_setup.py') @publishArgs
    if ($LASTEXITCODE -ne 0) { throw 'GitHub setup incomplete. Local files preserved. See the recovery step above.' }
}
