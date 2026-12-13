# Windows 11 / PowerShell 5.1+. Without switches, inspect only.
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$Project,
    [switch]$Install,
    [switch]$Motion,
    [switch]$BlenderMcp,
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
if ($Install -and $PSCmdlet.ShouldProcess('Python and Git LFS','Configure')) {
    if ($uv) { Invoke-Checked $uv.Source @('python','install','3.12') } else { $failures.Add('uv unavailable. Restart PowerShell and rerun.') }
    if (Get-Command git.exe -ErrorAction SilentlyContinue) { Invoke-Checked 'git' @('lfs','install','--skip-repo') }
    if ($Project) { & (Join-Path $PSScriptRoot 'start.ps1') -Destination $Project }
}
if ($Motion -and $PSCmdlet.ShouldProcess($ToolsRoot,'Prepare MotionBricks with pinned revision and isolated Python')) {
    if (!(Get-Command nvidia-smi -ErrorAction SilentlyContinue)) { throw 'MotionBricks requires an NVIDIA GPU and compatible driver.' }
    $mb=Join-Path $ToolsRoot 'motionbricks'
    $revision='54fc563aeaaf819a753d72cc9fdc6713989cdd43'
    if (!(Test-Path -LiteralPath $mb)) {
        [void][IO.Directory]::CreateDirectory($mb)
        Invoke-Checked git @('-C',$mb,'init')
        Invoke-Checked git @('-C',$mb,'remote','add','origin','https://github.com/NVlabs/motionbricks.git')
        Invoke-Checked git @('-C',$mb,'fetch','--depth','1','origin',$revision)
        Invoke-Checked git @('-C',$mb,'checkout','--detach',$revision)
    }
    if ((& git -C $mb rev-parse HEAD) -ne $revision -or (& git -C $mb status --porcelain)) { throw 'Unexpected MotionBricks checkout. Choose another -ToolsRoot.' }
    Invoke-Checked git @('-C',$mb,'lfs','pull')
    Invoke-Checked uv @('sync','--directory',$mb,'--python','3.12','--frozen')
}
if ($BlenderMcp -and $PSCmdlet.ShouldProcess($Project,'Register project-specific Blender server in Codex CLI')) {
    $blender = Find-Program ($programs | Where-Object name -eq 'Blender')
    if (!$blender -or !$uv -or !(Test-Path -LiteralPath $Project -PathType Container)) { throw 'Missing Blender, uv or project folder.' }
    $target = Join-Path $ToolsRoot 'blender-v1'
    [void][IO.Directory]::CreateDirectory($target)
    foreach ($file in 'worker.py','server.py') {
        $src=Join-Path $PSScriptRoot "blender\$file"
        $dst=Join-Path $target $file
        if (!(Test-Path -LiteralPath $dst)) { [IO.File]::Copy($src,$dst,$false) }
        if ((Get-FileHash -LiteralPath $src).Hash -ne (Get-FileHash -LiteralPath $dst).Hash) { throw 'Different Blender bridge already present. Choose a separate -ToolsRoot.' }
    }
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
$accounts=Join-Path $PSScriptRoot 'accounts.ps1'
if (($ConfigureKeys -or $SignIn) -and $PSCmdlet.ShouldProcess('Current Windows user','Configure selected accounts')) {
    & $accounts -Configure:$ConfigureKeys -SignIn:$SignIn -ShowStatus
} else { & $accounts -ShowStatus }
if ($failures.Count) { throw ($failures -join [Environment]::NewLine) }
