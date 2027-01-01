param(
    [Parameter(Mandatory=$true)][string]$OutDir,
    [Parameter(Mandatory=$true)][string]$Version
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$out = (Resolve-Path $OutDir).Path
$prefix = 'hemato-browser-windows-x86_64-headless'
$zip = Join-Path $out "$prefix.zip"
$sum = (Get-Content "$zip.sha256" -Raw).Trim()
$hash = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
if ($sum -ne "$hash  $prefix.zip") { throw 'Verified archive SHA-256 mismatch' }
$msiVersion = & python (Join-Path $PSScriptRoot 'installer-version.py') $Version msi
if ($LASTEXITCODE -ne 0 -or $msiVersion -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid installer version' }
# CI uses the WiX 3.14.1 tools preinstalled on the Windows 2025 runner.
function Find-WixTool([string]$Name) {
    $candidate = Get-Command "$Name.exe" -ErrorAction SilentlyContinue
    if ($candidate) { return $candidate.Source }
    if ($env:WIX) {
        $path = Join-Path $env:WIX "bin\$Name.exe"
        if (Test-Path $path) { return $path }
    }
    $path = Join-Path ${env:ProgramFiles(x86)} "WiX Toolset v3.14\bin\$Name.exe"
    if (Test-Path $path) { return $path }
    throw "WiX tool unavailable: $Name"
}
function Invoke-Checked([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed (exit $LASTEXITCODE)" }
}
$heat = Find-WixTool heat
$candle = Find-WixTool candle
$light = Find-WixTool light
foreach ($tool in @($heat, $candle, $light)) {
    if ((Get-Item $tool).VersionInfo.FileVersion -notmatch '^3\.14\.1\.8722') {
        throw "Unexpected WiX tool version: $tool"
    }
}
$work = Join-Path ([IO.Path]::GetTempPath()) ('bloodium-installers-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
try {
    Expand-Archive -Path $zip -DestinationPath $work
    $payload = Join-Path $work $prefix
    $sha = & git -C $root rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or (Get-Content "$payload/SOURCE_COMMIT" -Raw).Trim() -ne $sha) {
        throw 'Archive provenance does not match checked-out source'
    }
    if (-not (Test-Path "$payload/hemato-headless.exe") -or (Test-Path "$payload/hemato-browser.exe")) { throw 'Expected headless-only payload' }
    Set-Content -Path "$payload/INSTALLER_VERSION" -Value $Version -Encoding ascii
    $msi = Join-Path $out "$prefix.msi"
    $exe = Join-Path $out "$prefix.exe"
    $fragment = Join-Path $work 'payload.wxs'
    $productObj = Join-Path $work 'product.wixobj'
    $payloadObj = Join-Path $work 'payload.wixobj'
    $bundleObj = Join-Path $work 'bundle.wixobj'
    # Harvest only files. Suppress COM/registry harvesting. Stable component
    # IDs derive from paths; -arch x64 gives the correct component bitness.
    Invoke-Checked $heat @('dir', $payload, '-nologo', '-ag', '-srd', '-sreg', '-scom',
        '-cg', 'Payload', '-dr', 'INSTALLFOLDER', '-var', 'var.PayloadRoot', '-out', $fragment)
    Invoke-Checked $candle @('-nologo', '-arch', 'x64', "-dPayloadRoot=$payload",
        '-out', $payloadObj, $fragment)
    Invoke-Checked $candle @('-nologo', '-arch', 'x64', "-dMsiVersion=$msiVersion", "-dReleaseTag=$Version",
        '-out', $productObj, (Join-Path $root 'packaging/windows/product.wxs'))
    Invoke-Checked $light @('-nologo', '-out', $msi, $productObj, $payloadObj)
    Invoke-Checked $candle @('-nologo', '-ext', 'WixBalExtension', "-dMsiVersion=$msiVersion",
        "-dReleaseTag=$Version", "-dMsiFile=$msi", '-out', $bundleObj,
        (Join-Path $root 'packaging/windows/bundle.wxs'))
    Invoke-Checked $light @('-nologo', '-ext', 'WixBalExtension', '-out', $exe, $bundleObj)
    foreach ($file in @($msi, $exe)) {
        if (-not (Test-Path $file) -or (Get-Item $file).Length -le 0) { throw "Installer missing: $file" }
        $digest = (Get-FileHash -Algorithm SHA256 $file).Hash.ToLowerInvariant()
        [IO.File]::WriteAllText("$file.sha256", "$digest  $([IO.Path]::GetFileName($file))`n", [Text.Encoding]::ASCII)
    }
} finally {
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
