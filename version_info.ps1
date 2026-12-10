$ErrorActionPreference = 'Stop'

$buildInfo   = Join-Path $PSScriptRoot 'buildInfo.py'
$versionFile = Join-Path $PSScriptRoot 'version_info.txt'

if (-not (Test-Path -LiteralPath $buildInfo))   { Write-Error "File $buildInfo not found"; exit 1 }
if (-not (Test-Path -LiteralPath $versionFile)) { Write-Error "File $versionFile not found"; exit 1 }

$bi = Get-Content -LiteralPath $buildInfo -Raw
if ($bi -notmatch "socRev=ur'''([^']+)'''") {
    Write-Error "socRev not found in $buildInfo"
    exit 1
}
$rev = $Matches[1]
Write-Host "[INFO] socRev = $rev"

$raw   = [IO.File]::ReadAllText($versionFile)
$nl    = if ($raw -match "`r`n") { "`r`n" } else { "`n" }
$lines = $raw -split "`r?`n"

$foundPv = $false
$foundFv = $false
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "StringStruct\(u'ProductVersion'") {
        $lines[$i] = "        StringStruct(u'ProductVersion',`t`tu'$rev'),"
        $foundPv = $true
    }
    if ($lines[$i] -match "StringStruct\(u'FileVersion'") {
        $lines[$i] = "        StringStruct(u'FileVersion',`t`tu'$rev'),"
        $foundFv = $true
    }
}
if (-not $foundPv) { Write-Error "ProductVersion not found in $versionFile"; exit 1 }
if (-not $foundFv) { Write-Error "FileVersion not found in $versionFile"; exit 1 }

[IO.File]::WriteAllText($versionFile, ($lines -join $nl))
Write-Host "[OK] Updated to $rev in $versionFile"