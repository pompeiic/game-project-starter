# Windows PowerShell user-scoped encrypted settings. No keys in project files or command arguments.
param([switch]$Configure,[switch]$Activate,[switch]$SignIn,[switch]$ShowStatus)
$ErrorActionPreference = 'Stop'
$store = Join-Path $env:LOCALAPPDATA 'ProjectStarter\accounts'
$providers = [ordered]@{
    ANTHROPIC_API_KEY = 'https://console.anthropic.com/settings/keys (optional, skip for subscription login)'
    GEMINI_API_KEY = 'https://aistudio.google.com/apikey'
    TRIPO_API_KEY = 'https://platform.tripo3d.ai/'
    ELEVENLABS_API_KEY = 'https://elevenlabs.io/app/settings/api-keys'
    SUPABASE_ACCESS_TOKEN = 'https://supabase.com/dashboard/account/tokens'
    SENTRY_AUTH_TOKEN = 'https://sentry.io/settings/account/api/auth-tokens/'
    SENTRY_ORG = 'Sentry organization slug'
    SENTRY_PROJECT = 'Sentry project slug'
    SENTRY_URL = 'Sentry region URL'
    RTS_STEAM_USER = 'SteamPipe account name only'
}
function Set-SessionValue([string]$Name,[securestring]$Value) {
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try { [Environment]::SetEnvironmentVariable($Name,[Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr),'Process') }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}
foreach ($name in $providers.Keys) {
    $file = Join-Path $store ($name + '.dpapi')
    $available = [bool][Environment]::GetEnvironmentVariable($name,'Process') -or [bool][Environment]::GetEnvironmentVariable($name,'User')
    if ($Configure) {
        Write-Host "$name  $($providers[$name])"
        $entry = Read-Host 'Value (hidden). Enter preserves current value or skips' -AsSecureString
        if ($entry.Length) {
            [void][IO.Directory]::CreateDirectory($store)
            [IO.File]::WriteAllText($file,(ConvertFrom-SecureString $entry))
        }
        $entry.Dispose()
    }
    if ($Activate -and (Test-Path -LiteralPath $file)) {
        $entry = ConvertTo-SecureString ([IO.File]::ReadAllText($file))
        try { Set-SessionValue $name $entry } finally { $entry.Dispose() }
    }
    if ($ShowStatus) {
        $status = if (Test-Path -LiteralPath $file) {'Encrypted entry'} elseif ($available) {'Environment'} else {'Optional, unset'}
        Write-Host "$name  $status"
    }
}
if ($SignIn) {
    Write-Host 'Use the official sign-in windows. Never enter a password or one-time code in the starter.'
    if ((Get-Command gh -ErrorAction SilentlyContinue) -and (Read-Host 'Start GitHub web login? [y/N]') -eq 'y') { gh auth login --web --hostname github.com }
    if ((Get-Command codex -ErrorAction SilentlyContinue) -and (Read-Host 'Start Codex login? [y/N]') -eq 'y') { codex login }
    if ((Get-Command claude.exe -ErrorAction SilentlyContinue) -and (Read-Host 'Start Claude Code browser login? [y/N]') -eq 'y') { claude.exe auth login }
    foreach ($path in @("$env:LOCALAPPDATA\Epic Games\Launcher\EpicGamesLauncher.exe","$([Environment]::GetFolderPath('ProgramFilesX86'))\Steam\steam.exe","$env:LOCALAPPDATA\Programs\t3code\T3 Code (Beta).exe")) {
        if ((Test-Path -LiteralPath $path) -and (Read-Host "Open $([IO.Path]::GetFileName($path)) for sign-in? [y/N]") -eq 'y') { Start-Process -FilePath $path }
    }
    Write-Host 'In Epic, install Unreal Engine 5.8 and refresh Fab Library. Use SteamCMD interactive login for SteamPipe. No builds are uploaded.'
}
