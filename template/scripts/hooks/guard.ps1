# Claude Code PreToolUse guard (wired in .claude/settings.json). Exit 2 blocks the tool call.
# Turns three working rules into hard checks:
#  1. Never remove a worktree, or recursively delete a folder, while a linked folder (junction or
#     symlink, for example to shared art packs) is inside: the delete can follow it into the real files.
#  2. Leads (sessions in a linked git worktree) never merge a PR or push to main.
#  3. Leads never edit files in the main checkout.
# Codex sessions don't run Claude Code hooks; AGENTS.md states the same rules for them.
# Add a check here when a rule matters too much to leave to prose.

$ErrorActionPreference = 'Stop'
try { $j = [Console]::In.ReadToEnd() | ConvertFrom-Json } catch { exit 0 }
$tool = [string]$j.tool_name
$in = $j.tool_input
$cwd = if ($j.cwd) { [string]$j.cwd } else { (Get-Location).Path }

function Block([string]$why) {
    [Console]::Error.WriteLine("Blocked by scripts/hooks/guard.ps1: $why")
    exit 2
}

# Where this session works: its checkout root, and the main checkout if it is a linked worktree.
function Get-Checkout([string]$dir) {
    $d = $dir
    while ($d) {
        $git = Join-Path $d '.git'
        if (Test-Path -LiteralPath $git -PathType Container) { return @{ Root = $d; Main = $d; Linked = $false } }
        if (Test-Path -LiteralPath $git -PathType Leaf) {
            $line = (Get-Content -LiteralPath $git -TotalCount 1) -replace '^gitdir:\s*', ''
            $gitdir = [IO.Path]::GetFullPath($(if ([IO.Path]::IsPathRooted($line)) { $line } else { Join-Path $d $line }))
            # <main>\.git\worktrees\<name>
            $main = Split-Path (Split-Path (Split-Path $gitdir -Parent) -Parent) -Parent
            return @{ Root = $d; Main = $main; Linked = $true }
        }
        $parent = Split-Path $d -Parent
        if ($parent -eq $d) { break }
        $d = $parent
    }
    return $null
}

function Test-Junction([string]$path) {
    try {
        $item = Get-Item -LiteralPath $path -Force -ErrorAction Stop
        return [bool]($item.Attributes -band [IO.FileAttributes]::ReparsePoint)
    } catch { return $false }
}

# True when deleting $path recursively would walk into a linked folder (looks 3 levels down).
function Test-HoldsPacks([string]$path) {
    if (-not $path) { return $false }
    $full = if ([IO.Path]::IsPathRooted($path)) { $path } else { Join-Path $cwd $path }
    if (-not (Test-Path -LiteralPath $full -PathType Container) -or (Test-Junction $full)) { return $false }
    $queue = @(@{ Dir = $full; Depth = 0 })
    while ($queue.Count) {
        $next = $queue[0]; $queue = @($queue | Select-Object -Skip 1)
        try { $dirs = [IO.Directory]::GetDirectories($next.Dir) } catch { continue }
        foreach ($d in $dirs) {
            if ([IO.Path]::GetFileName($d) -eq '.git') { continue }
            if (Test-Junction $d) { return $true }
            if ($next.Depth -lt 3) { $queue += @{ Dir = $d; Depth = $next.Depth + 1 } }
        }
    }
    return $false
}

function Get-PathArgs([string]$text) {
    $found = [regex]::Matches($text, '"([^"]+)"|''([^'']+)''|(\S+)')
    foreach ($m in $found) {
        $v = [string]@($m.Groups[1].Value, $m.Groups[2].Value, $m.Groups[3].Value | Where-Object { $_ })[0]
        if ($v -and -not $v.StartsWith('-') -and $v -match '[\\/:]|^\.') { $v.TrimEnd('\', '/') }
    }
}

$here = Get-Checkout $cwd

if ($tool -in @('Bash', 'PowerShell')) {
    $cmd = [string]$in.command
    if ($cmd -match 'worktree\s+remove\s+(.+)') {
        foreach ($p in Get-PathArgs $Matches[1]) {
            if (Test-HoldsPacks $p) {
                Block "the worktree '$p' still has a linked folder inside; removing it could delete the files the link points to. Unhook the link first with cmd /c rmdir <link>."
            }
        }
    }
    if ($cmd -match '(Remove-Item|\brm\b|\brmdir\b|\brd\b|\bdel\b)' -and $cmd -match '(-Recurse|-r\b|-rf\b|-fr\b|/s\b)') {
        foreach ($p in Get-PathArgs $cmd) {
            if (Test-HoldsPacks $p) {
                Block "'$p' holds a linked folder; a recursive delete could follow it into the real files. Remove the link first with cmd /c rmdir."
            }
        }
    }
    if ($here -and $here.Linked) {
        if ($cmd -match 'gh\s+pr\s+merge') {
            Block 'leads never merge. Open the PR and report to the coordinator; only the coordinator merges.'
        }
        if ($cmd -match 'git\s+push\b[^;&|]*\s(\S+:)?(main|master)(\s|$)') {
            Block 'leads never push to main. Push your own branch and open a PR.'
        }
    }
    exit 0
}

if ($tool -in @('Edit', 'Write', 'MultiEdit', 'NotebookEdit') -and $here -and $here.Linked) {
    $file = [string]@($in.file_path, $in.notebook_path | Where-Object { $_ })[0]
    if ($file) {
        $full = [IO.Path]::GetFullPath($file)
        $main = $here.Main.TrimEnd('\') + '\'
        $root = $here.Root.TrimEnd('\') + '\'
        if ($full.StartsWith($main, [StringComparison]::OrdinalIgnoreCase) -and
            -not $full.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
            Block "'$full' is in the main checkout. Work only in your worktree: $($here.Root)"
        }
    }
}
exit 0
