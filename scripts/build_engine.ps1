# Install the pinned official Godot editor and Windows export template, then export.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$version = "4.6.1-stable"
$stem = "Godot_v$version"
$cache = if ($env:RUNNER_TEMP) { Join-Path $env:RUNNER_TEMP "omni-godot-4.6.1" } else { Join-Path $env:LOCALAPPDATA "OMNI-build\godot-4.6.1" }
New-Item -ItemType Directory -Force $cache | Out-Null
$editor = Join-Path $cache "${stem}_win64.exe"
$console = Join-Path $cache "${stem}_win64_console.exe"
$template = Join-Path $cache "windows_release_x86_64.exe"
if (!(Test-Path $editor) -or !(Test-Path $template) -or !(Test-Path $console)) {
    $headers = @{"User-Agent"="PROJECT-OMNI-Build"; "Accept"="application/vnd.github+json"}
    if ($env:GH_TOKEN) { $headers["Authorization"]="Bearer $($env:GH_TOKEN)" }
    $release = Invoke-RestMethod -Headers $headers -Uri "https://api.github.com/repos/godotengine/godot-builds/releases/tags/$version"
    function Fetch-Asset($name) {
        $asset = $release.assets | Where-Object { $_.name -eq $name } | Select-Object -First 1
        if (!$asset -or $asset.digest -notmatch "^sha256:[0-9a-f]{64}$") { throw "Official asset/digest unavailable: $name" }
        $path = Join-Path $cache $name
        if (!(Test-Path $path) -or (Get-FileHash $path -Algorithm SHA256).Hash.ToLower() -ne $asset.digest.Substring(7)) {
            if (Test-Path $path) { Remove-Item $path -Force }
            Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $path -UseBasicParsing
        }
        if ((Get-FileHash $path -Algorithm SHA256).Hash.ToLower() -ne $asset.digest.Substring(7)) { throw "Godot download checksum mismatch: $name" }
        return $path
    }
    $zip = Fetch-Asset "${stem}_win64.exe.zip"
    Expand-Archive $zip $cache -Force
    $tpz = Fetch-Asset "${stem}_export_templates.tpz"
    # Do not unpack all platforms; only the needed official release template.
    python -c "import zipfile,sys,pathlib; z=zipfile.ZipFile(sys.argv[1]); p=pathlib.Path(sys.argv[2]); p.write_bytes(z.read('templates/windows_release_x86_64.exe'))" $tpz $template
    if ($LASTEXITCODE -ne 0) { throw "Template extraction failed" }
    Remove-Item $zip,$tpz -Force
}
$versionInfo = & $console --version
if ($LASTEXITCODE -ne 0 -or "$versionInfo" -notmatch '^4\.6\.1\.stable') { throw "Unexpected Godot version: $versionInfo" }
$templates = Join-Path $env:APPDATA "Godot\export_templates\4.6.1.stable"
New-Item -ItemType Directory -Force $templates | Out-Null
Copy-Item $template (Join-Path $templates "windows_release_x86_64.exe") -Force
$out = Join-Path $root "assets\engine"
New-Item -ItemType Directory -Force $out | Out-Null
$project = Join-Path $root "engine"
python (Join-Path $root "scripts\prepare_fonts.py")
if ($LASTEXITCODE -ne 0) { throw "Font preparation failed" }
& $console --headless --path $project --editor --import --quit
if ($LASTEXITCODE -ne 0) { throw "Godot import failed" }
$exe = Join-Path $out "OMNI-Engine.exe"
& $console --headless --path $project --export-release "Windows Desktop" $exe
if ($LASTEXITCODE -ne 0 -or !(Test-Path $exe)) { throw "Godot export failed" }
python (Join-Path $root "scripts\test_engine.py") $exe --require-fonts
if ($LASTEXITCODE -ne 0) { throw "Godot exported executable failed native bridge test" }
Write-Host "Godot Windows export verified: $exe"
