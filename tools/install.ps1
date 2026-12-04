# One-click install of Santiago for BeamNG.Earth. Run it through install.bat (double-click) in the folder you unzipped.
#
#   install.bat                          asks before it downloads anything
#   install.bat C:\path\textures.zip     use this ready-textures zip instead of downloading it
#
# Safe to run again: every step that is already done is skipped. It never closes BeamNG.drive for you.
# The manual route (README, "Manual install") does the same steps by hand.
param([string]$TexturesZip = "")

$ReleaseBase = "https://github.com/milkucha/BeamNG.Earth-Santiago/releases/download/v0.1"

$TexturesName = "BeamNG.Earth-Santiago-0.1-textures.zip"
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"      # (Invoke-WebRequest's progress bar makes big downloads very slow)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host ""; Write-Host "Stopped: $msg" -ForegroundColor Red; exit 1 }

function Ask($question, $default) {          # $default is "y" or "n"
    $hint = if ($default -eq "y") { "[Y/n]" } else { "[y/N]" }
    $a = (Read-Host "$question $hint").Trim().ToLower()
    if ($a -eq "") { $a = $default }
    return $a.StartsWith("y")
}

function Run($exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { Fail "'$exe $($arguments -join ' ')' failed (exit code $LASTEXITCODE)." }
}

function Download($url, $dest) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    if (Get-Command curl.exe -ErrorAction SilentlyContinue) {      # (Windows 10 and up: shows progress)
        Run "curl.exe" @("-L", "--fail", "-o", $dest, $url)
    } else {
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $dest
    }
}

function Unpack($zip, $dest) {       # the zips hold one top folder: drop it. tar.exe ships with Windows 10 and up.
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Run "tar.exe" @("-xf", $zip, "-C", $dest, "--strip-components=1")
}

function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
    $uvBin = Join-Path $env:USERPROFILE ".local\bin"                 # (where uv's installer puts it)
    if (Test-Path $uvBin) { $env:Path = "$uvBin;$env:Path" }
}

# 1. uv ------------------------------------------------------------------------------------------------------------
Say "1/5  uv (runs Python for this install)"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "uv is not installed. It is a small Python tool from Astral (https://docs.astral.sh/uv/)."
    Write-Host "I can install it with Astral's official installer: https://astral.sh/uv/install.ps1"
    if (-not (Ask "Install uv now?" "y")) { Fail "uv is needed. Install it from https://docs.astral.sh/uv/ and run install.bat again." }
    powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    Refresh-Path
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Fail "uv installed, but this window can't find it. Open a new window and run install.bat again." }
}
Write-Host "uv found: $((Get-Command uv).Source)"

# 2. BeamNG.Earth at the pinned tag ----------------------------------------------------------------------------------
Say "2/5  BeamNG.Earth (the mod this builds on)"
$cfg = Get-Content (Join-Path $Root "config.yaml") -Raw
if ($cfg -notmatch '(?ms)^upstream:.*?^\s+tag:\s*(\S+)') { Fail "can't find upstream.tag in config.yaml." }
$Tag = $Matches[1]
if ($cfg -notmatch '(?ms)^upstream:.*?^\s+commit:\s*(\S+)') { Fail "can't find upstream.commit in config.yaml." }
$Commit = $Matches[1]
$Up = Join-Path $Root "upstream"
$Marker = Join-Path $Up ".scl-tag"            # (written below, so the version can be told without git)

function Found-Version {                      # the tag upstream/ holds, or "" when it can't be told
    if (Test-Path $Marker) { return (Get-Content $Marker -Raw).Trim() }
    if ((Test-Path (Join-Path $Up ".git")) -and (Get-Command git -ErrorAction SilentlyContinue)) {
        $t = & git -C $Up describe --tags --exact-match 2>$null
        if ($LASTEXITCODE -eq 0 -and $t) { return "$t".Trim() }
    }
    return ""
}

if (Test-Path $Up) {
    $found = Found-Version
    if ($found -eq $Tag) {
        Write-Host "upstream/ is BeamNG.Earth $Tag, as needed. Skipping the download."
    } else {
        $what = if ($found -eq "") { "a version I can't tell" } else { $found }
        Write-Host "upstream/ holds BeamNG.Earth $what, but the patch is written for $Tag." -ForegroundColor Yellow
        Write-Host "I won't patch another version. I can move that folder aside (to upstream-old-<date>) and fetch $Tag."
        if (-not (Ask "Replace it with $Tag?" "n")) { Fail "upstream/ is the wrong version. Move it away yourself, or answer y next time." }
        Move-Item $Up ("$Up-old-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
    }
}
if (-not (Test-Path $Up)) {
    $url = "https://github.com/TecnaGamer/BeamNG.Earth/archive/$Commit.zip"   # (by commit: upstream deletes old dev tags)
    $zip = Join-Path $Root "data\download\BeamNG.Earth-$Tag.zip"
    $tmp = Join-Path $Root "data\download\upstream-unpacked"
    Write-Host "Downloading BeamNG.Earth $Tag from GitHub..."
    Download $url $zip
    if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
    Write-Host "Unpacking..."
    Unpack $zip $tmp
    Set-Content -Path (Join-Path $tmp ".scl-tag") -Value $Tag -Encoding ascii
    Move-Item $tmp $Up                     # (only now does upstream/ exist, so a stopped download is never taken for a good one)
    Remove-Item -Force $zip
}

# 3. Python environment -------------------------------------------------------------------------------------------------
Say "3/5  Python environment"
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Run "uv" @("venv", "--python", "3.12") }
Run "uv" @("pip", "install", "--python", $Py, "numpy", "pillow", "pyyaml", "shapely")

# 4. Textures ------------------------------------------------------------------------------------------------------------
Say "4/5  Textures"
$ScL = "upstream\mod\texture_sources\levels\beamng_earth\art\shapes\beamngEarth\scl\export_hashes.json"
if ((Test-Path (Join-Path $Root $ScL)) -or (Test-Path (Join-Path $Root "out\textures\*.png"))) {
    Write-Host "Textures are already there, skipping. (To redo them, delete upstream\mod\texture_sources and out\textures.)"
} else {
    $ready = $true
    if ($TexturesZip -eq "") {
        Write-Host "The textures are drawn by script. You can take the ready ones (download, about 356 MB) or draw them"
        Write-Host "yourself (no download, but slow: it takes a while, depending on the machine). The result is the same."
        $ready = Ask "Download the ready textures?" "y"
    }
    if ($ready) {
        if ($TexturesZip -ne "") {
            if (-not (Test-Path $TexturesZip)) { Fail "textures zip not found: $TexturesZip" }
            $zip = (Resolve-Path $TexturesZip).Path
        } else {
            if (-not $ReleaseBase) {
                Fail "the release address isn't set in tools\install.ps1 yet (`$ReleaseBase). Download $TexturesName by hand and run: install.bat <path to that zip>"
            }
            $zip = Join-Path $Root "data\download\$TexturesName"
            Write-Host "Downloading $TexturesName (about 356 MB)..."
            Download "$ReleaseBase/$TexturesName" $zip
        }
        Write-Host "Unpacking into this folder..."
        Unpack $zip $Root                  # (its top folder is dropped, so upstream/mod/texture_sources merges into place)
        if ($TexturesZip -eq "") { Remove-Item -Force $zip }
    } else {
        Write-Host "Drawing the textures. Go and make a coffee."
        Run $Py @("-m", "urbiq.textures", "--out", "out/textures")
        Run $Py @("-m", "urbiq.textures.night", "--out", "out/textures")
    }
}

# 5. Install into the game ----------------------------------------------------------------------------------------------
Say "5/5  Install into BeamNG.drive"
while (Get-Process -Name "BeamNG.drive*" -ErrorAction SilentlyContinue) {
    Write-Host "BeamNG.drive is running. Close it (I won't do it for you), then press Enter." -ForegroundColor Yellow
    Read-Host | Out-Null
}
Write-Host "This patches BeamNG.Earth, installs its packages and copies the mod into your BeamNG.drive user folder."
Write-Host "It encodes the textures too, which takes a while. Your current BeamNG.Earth mod is copied to data\backup first."
Run $Py @("tools\play.py", "--install")

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "Double-click play.bat, wait for 'Now start BeamNG.drive', then start the game."
Write-Host "(Ignore BeamNG.Earth's own 'run_server.bat' note above: play.bat starts that same server, with Santiago on.)"
