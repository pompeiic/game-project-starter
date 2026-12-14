# Windows 11 / PowerShell 5.1+. Without switches, inspect only.
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$Project,
    [string]$UnrealModule,
    [switch]$PrivateGitHub,
    [string]$TeamRepo,
    [string]$DeskRepo,
    [string]$DashboardRepo,
    [switch]$Install,
    [switch]$BlenderMcp,
    [switch]$GameTools,
    [switch]$ConfigureKeys,
    [switch]$SignIn,
    [switch]$FabCatalogue,
    [string]$BlenderPath,
    [string]$EnginePath = 'C:\Program Files\Epic Games\UE_5.8',
    [string]$ToolsRoot = "$env:LOCALAPPDATA\ProjectStarter"
)
$ErrorActionPreference='Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Use Windows PowerShell or PowerShell on Windows.' }
$programs = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'programs.json') | ConvertFrom-Json
$failures = [Collections.Generic.List[string]]::new()
function Find-Program($entry) {
    if ($entry.name -eq 'Blender' -and $BlenderPath) {
        if (Test-Path -LiteralPath $BlenderPath -PathType Leaf) { return (Resolve-Path -LiteralPath $BlenderPath).Path }
        throw 'BlenderPath must point to blender.exe'
    }
    if ($entry.name -eq 'SteamCMD' -and $Project) {
        $local = Join-Path $Project 'Tools\steamcmd\steamcmd.exe'
        if (Test-Path -LiteralPath $local) { return $local }
    }
    if ($entry.name -eq 'Visual Studio 2026') {
        $vs = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
        if (Test-Path -LiteralPath $vs) {
            $found = & $vs -latest -products '*' -version '[18.0,19.0)' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
            if ($found) { return $found }
        }
    }
    if ($entry.path) {
        $path = [Environment]::ExpandEnvironmentVariables($entry.path)
        if (Test-Path -LiteralPath $path) { return $path }
    }
    if ($entry.exe) { return (Get-Command $entry.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source) }
}
function Invoke-Checked([string]$Exe,[string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe exited with $LASTEXITCODE" }
}
function Sync-ToolPath {
    $env:Path = @($env:Path,[Environment]::GetEnvironmentVariable('Path','Machine'),[Environment]::GetEnvironmentVariable('Path','User'),"$HOME\.local\bin","$env:LOCALAPPDATA\Microsoft\WinGet\Links") -join ';'
}
if ($Project) {
    $Project=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Project)
}
if ($PrivateGitHub -and (!$Project -or !$Install)) { throw 'Use -PrivateGitHub with -Install and -Project.' }
if ($DashboardRepo -and !$Project) { throw 'Use -DashboardRepo with -Project.' }
foreach ($remote in @($DeskRepo,$DashboardRepo)) {
    if ($remote -and $remote -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$') { throw 'Use OWNER/REPO for the source repositories.' }
    if ($remote -and $remote -eq $TeamRepo) {throw 'Use a separate repository for snapshots.'}
}
if ($TeamRepo -and (!$Project -or $TeamRepo -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$')) {
    throw 'Specify -Project and -TeamRepo OWNER/PRIVATE-REPO.'
}
if ($GameTools -and !$Project) { throw 'Specify -Project for GameTools.' }
if ($BlenderMcp -and !$Project) { throw 'Specify -Project for Blender MCP.' }
if ($Install -and !(Get-Command winget -ErrorAction SilentlyContinue)) { throw 'Install Windows App Installer from https://aka.ms/getwinget first.' }
foreach ($app in $programs) {
    $detected = Find-Program $app
    if ($detected) { Write-Host "Found $($app.name)  $detected"; continue }
    Write-Host "Missing $($app.name)  $($app.id)"
    if (!$Install -or !$PSCmdlet.ShouldProcess($app.id,'Install with WinGet')) { continue }
    $arguments = @('install','--exact','--source','winget','--id',$app.id,'--no-upgrade')
    if ($app.version) { $arguments += @('--version',$app.version) }
    if ($app.id -eq 'Microsoft.VisualStudio.Community') {
        $arguments += @('--override','--wait --passive --norestart --add Microsoft.VisualStudio.Workload.NativeGame --includeRecommended --add Microsoft.VisualStudio.Component.Windows11SDK.26100')
    }
    try { Invoke-Checked 'winget' $arguments; Sync-ToolPath }
    catch { $failures.Add("$($app.name)  $_") }
}
$ue=Join-Path $EnginePath 'Engine\Binaries\Win64\UnrealEditor.exe'
if (Test-Path -LiteralPath $ue) { Write-Host "Found Unreal Editor  $ue" }
else { Write-Warning 'Install UE 5.8 in Epic Games Launcher > Unreal Engine > Library or supply -EnginePath.' }
$vc = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
if ((Test-Path $vc) -and !(& $vc -products '*' -version '[18.0,19.0)' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath)) {
    Write-Warning 'Use Visual Studio Installer > Modify to add Game development with C++ and Windows SDK.'
}
$uv=Get-Command uv.exe -ErrorAction SilentlyContinue
if ($uv) {
    $py=& $uv.Source python list 3.12 --only-installed | Select-Object -First 1
    if ($py) { Write-Host "Found Python 3.12  $py" }
    else { Write-Host 'Missing Python 3.12' }
}
$accounts=Join-Path $PSScriptRoot 'accounts.ps1'
if (($ConfigureKeys -or $SignIn) -and $PSCmdlet.ShouldProcess('Current Windows user','Configure selected accounts')) {
    & $accounts -Configure:$ConfigureKeys -SignIn:$SignIn -ShowStatus
} else { & $accounts -ShowStatus }
if ($Install -and $PSCmdlet.ShouldProcess('Python and Git LFS','Configure')) {
    if ($uv) { Invoke-Checked $uv.Source @('python','install','3.12') } else { $failures.Add('uv unavailable. Restart PowerShell and rerun.') }
    if (Get-Command git.exe -ErrorAction SilentlyContinue) { Invoke-Checked 'git' @('lfs','install','--skip-repo') }
    if ($Project) {
        $starterOptions = @{Destination=$Project}
        if ($UnrealModule) { $starterOptions.UnrealModule=$UnrealModule }
        if ($PrivateGitHub) { $starterOptions.PrivateGitHub=$true }
        & (Join-Path $PSScriptRoot 'start.ps1') @starterOptions
    }
}
# Keep project tools outside source control. T3 registration belongs to its project MCP API.
$prepareTools = $GameTools -or ($Install -and $Project)
$bridgeReady = $false
if (($BlenderMcp -or $prepareTools) -and $PSCmdlet.ShouldProcess($Project,'Prepare background Blender bridge')) {
    $blender = Find-Program ($programs | Where-Object name -eq 'Blender')
    if (!$blender -or !$uv -or !(Test-Path -LiteralPath $Project -PathType Container)) { throw 'Missing Blender, uv or project folder.' }
    $target = Join-Path $ToolsRoot 'blender-v1'
    [void][IO.Directory]::CreateDirectory($target)
    foreach ($file in 'worker.py','server.py') {
        $src=Join-Path $PSScriptRoot "blender\$file"
        $dst=Join-Path $target $file
        if (!(Test-Path -LiteralPath $dst)) { [IO.File]::Copy($src,$dst,$false) }
        # A Git checkout may have converted LF to CRLF. Any code difference is still a conflict.
        if ([IO.File]::ReadAllText($src).Replace("`r`n","`n") -cne [IO.File]::ReadAllText($dst).Replace("`r`n","`n")) {
            throw 'Different Blender bridge already present. Choose a separate -ToolsRoot.'
        }
    }
    $bridgeReady = $true
    if ($prepareTools) {
        $envRoot=Join-Path $ToolsRoot 'game-tools-v1'
        $python=Join-Path $envRoot 'Scripts\python.exe'
        if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
            Invoke-Checked $uv.Source @('venv','--python','3.12',$envRoot)
        }
        Invoke-Checked $uv.Source @('pip','install','--python',$python,'--only-binary',':all:','--require-hashes','-r',(Join-Path $PSScriptRoot 'game-tools\requirements.txt'))
        $server=Join-Path $target 'server.py'
        Invoke-Checked $python @('-I',(Join-Path $PSScriptRoot 'game-tools\check.py'),$server,$blender)
        Write-Host "UI test interpreter and Blender MCP command = $python"
        Write-Host "Blender MCP arguments (each a separate value) = -I | $server | $Project | $blender"
        Write-Host 'Use the project MCP settings in T3. No global server was added.'
    }
}
if ($BlenderMcp -and ($bridgeReady -or $WhatIfPreference) -and $PSCmdlet.ShouldProcess($Project,'Register project-specific Blender server in Codex CLI')) {
    $name='blender-'+((Split-Path -Leaf $Project) -replace '[^a-zA-Z0-9_-]','-')
    $cmd=@('run','--script',(Join-Path $target 'server.py'),$Project,$blender)
    $known=(& codex mcp list --json | ConvertFrom-Json) | Where-Object name -eq $name
    if ($LASTEXITCODE) { throw 'Could not list Codex MCP servers.' }
    if (!$known) { Invoke-Checked codex (@('mcp','add',$name,'--',$uv.Source)+$cmd) }
    elseif (($known.transport.args -join '|') -ne ($cmd -join '|')) { throw 'Server name already in use for another configuration.' }
    else { Write-Host "Already registered $name" }
}
if ($FabCatalogue -and $PSCmdlet.ShouldProcess($ToolsRoot,'Export a private Fab catalogue')) {
    Invoke-Checked uv @('run','--no-project','--python','3.12','python',(Join-Path $PSScriptRoot 'fab_catalogue.py'),'--output',(Join-Path $ToolsRoot 'library'))
}
if ($TeamRepo -and $PSCmdlet.ShouldProcess($TeamRepo,'Verify and connect a private team review repository for this project')) {
    if (!(Test-Path -LiteralPath $Project -PathType Container)) {throw 'Create the project folder first.'}
    Invoke-Checked uv @('run','--no-project','--python','3.12','python',(Join-Path $PSScriptRoot 'team_portal.py'),$Project,'--connect',$TeamRepo)
}
function Get-StudioSource([string]$Remote,[string]$Directory) {
    $expected="https://github.com/$Remote.git"
    if (Test-Path -LiteralPath $Directory) {
        $origin = & git -C $Directory remote get-url origin
        if ($LASTEXITCODE -or $origin -ne $expected -or !(Test-Path -LiteralPath (Join-Path $Directory '.git'))) {
            throw "Existing folder has a different origin. Choose another -ToolsRoot."
        }
        Write-Host "Keeping existing checkout in $Directory. Update it with git pull --ff-only when ready."
    } else {
        Invoke-Checked git @('clone','--',$expected,$Directory)
    }
}
Write-Host "Studio Desk is included. Open $PSScriptRoot\Start Studio Desk.cmd"
if (($DeskRepo -or $DashboardRepo) -and $PSCmdlet.ShouldProcess('Studio Desk','Connect trusted Desk sources or dashboard')) {
    if ($DeskRepo) {
    $desk = Join-Path $ToolsRoot 'StudioDesk'
    Get-StudioSource $DeskRepo $desk
    } else { $desk = Join-Path $PSScriptRoot 'studio-desk' }
    if (!(Test-Path -LiteralPath (Join-Path $desk 'Start Studio Desk.cmd'))) { throw 'Missing Studio Desk launcher.' }
    if ($DashboardRepo) {
        $dashboard=Join-Path $ToolsRoot 'PlaytestDashboard'
        Get-StudioSource $DashboardRepo $dashboard
        Invoke-Checked uv @('run','--no-project','--python','3.12','python',(Join-Path $PSScriptRoot 'connect_dashboard.py'),$Project,$dashboard)
    }
    Write-Host "Review the checkout, then start $desk\Start Studio Desk.cmd and connect the project folder."
}
if ($failures.Count) { throw ($failures -join [Environment]::NewLine) }
