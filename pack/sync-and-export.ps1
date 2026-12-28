[CmdletBinding()]
param(
    [switch]$Export,
    [switch]$ExportModrinth,
    [switch]$DryRun,
    [string]$Version = "",
    [ValidateSet("client", "server", "both")]
    [string]$Side = "client"
)

$ErrorActionPreference = "Stop"
$packRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$manifestPath = Join-Path $packRoot "sync-manifest.json"
$packTomlPath = Join-Path $packRoot "pack.toml"

if (-not (Test-Path -LiteralPath $manifestPath)) {
    throw "Manifest not found: $manifestPath"
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$rawMcDir = $manifest.instanceMinecraftDir
if ([System.IO.Path]::IsPathRooted($rawMcDir)) {
    $mcDir = [System.IO.Path]::GetFullPath($rawMcDir)
} else {
    $mcDir = [System.IO.Path]::GetFullPath((Join-Path $packRoot $rawMcDir))
}

if (-not (Test-Path -LiteralPath $mcDir)) {
    throw "Prism minecraft directory not found: $mcDir"
}

function Find-PackwizExe {
    $cmd = Get-Command packwiz -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $goBin = Join-Path $env:USERPROFILE "go\bin\packwiz.exe"
    if (Test-Path -LiteralPath $goBin) { return $goBin }
    throw "packwiz.exe not found in PATH or $goBin"
}

function Convert-GlobToRegex([string]$pattern) {
    $norm = ($pattern -replace '\\', '/').TrimStart('/')
    $escaped = [regex]::Escape($norm)
    $escaped = $escaped -replace '\\\*\\\*/', '(?:.*/)?'
    $escaped = $escaped -replace '\\\*\\\*', '.*'
    $escaped = $escaped -replace '\\\*', '[^/]*'
    $escaped = $escaped -replace '\\\?', '[^/]'
    return "^$escaped$"
}

function Test-AnyGlob([string]$relPath, [string[]]$patterns) {
    if (-not $patterns -or $patterns.Count -eq 0) { return $false }
    $norm = ($relPath -replace '\\', '/').TrimStart('/')
    foreach ($p in $patterns) {
        if ([string]::IsNullOrWhiteSpace($p)) { continue }
        $rx = Convert-GlobToRegex $p
        if ($norm -imatch $rx) { return $true }
    }
    return $false
}

function Remove-EmptyDirs([string]$rootDir) {
    if (-not (Test-Path -LiteralPath $rootDir)) { return }
    $dirs = Get-ChildItem -LiteralPath $rootDir -Directory -Recurse -Force | Sort-Object { $_.FullName.Length } -Descending
    foreach ($d in $dirs) {
        if (-not (Get-ChildItem -LiteralPath $d.FullName -Force)) {
            Remove-Item -LiteralPath $d.FullName -Force
        }
    }
}

function Sync-FileSet([string]$srcRoot, [string]$dstRoot, [System.Collections.Generic.HashSet[string]]$wantedRelPaths) {
    $copied = 0
    $unchanged = 0
    $deleted = 0

    if (-not $DryRun) {
        if (-not (Test-Path -LiteralPath $dstRoot)) {
            New-Item -ItemType Directory -Path $dstRoot -Force | Out-Null
        }
        if (Test-Path -LiteralPath $dstRoot) {
            $existing = Get-ChildItem -LiteralPath $dstRoot -File -Recurse -Force
            foreach ($f in $existing) {
                $rel = ($f.FullName.Substring($dstRoot.Length).TrimStart('\', '/') -replace '\\', '/')
                if (-not $wantedRelPaths.Contains($rel)) {
                    Remove-Item -LiteralPath $f.FullName -Force
                    $deleted++
                }
            }
        }
    }

    foreach ($rel in $wantedRelPaths) {
        $srcFile = Join-Path $srcRoot ($rel -replace '/', '\')
        $dstFile = Join-Path $dstRoot ($rel -replace '/', '\')
        $needCopy = $true
        if (Test-Path -LiteralPath $dstFile) {
            $sInfo = Get-Item -LiteralPath $srcFile -Force
            $dInfo = Get-Item -LiteralPath $dstFile -Force
            if ($sInfo.Length -eq $dInfo.Length -and $sInfo.LastWriteTimeUtc -eq $dInfo.LastWriteTimeUtc) {
                $needCopy = $false
                $unchanged++
            }
        }
        if ($needCopy) {
            if (-not $DryRun) {
                $parent = Split-Path -Parent $dstFile
                if (-not (Test-Path -LiteralPath $parent)) {
                    New-Item -ItemType Directory -Path $parent -Force | Out-Null
                }
                Copy-Item -LiteralPath $srcFile -Destination $dstFile -Force
                (Get-Item -LiteralPath $dstFile -Force).LastWriteTimeUtc = (Get-Item -LiteralPath $srcFile -Force).LastWriteTimeUtc
            }
            $copied++
        }
    }

    if (-not $DryRun) {
        Remove-EmptyDirs $dstRoot
    }

    return [PSCustomObject]@{ Copied = $copied; Unchanged = $unchanged; Deleted = $deleted; Total = $wantedRelPaths.Count }
}

function Get-BracketDelta([string]$text) {
    # Strip single- and double-quoted strings before counting [ and ]
    $noStrings = [regex]::Replace($text, "'[^']*'|""(?:\\.|[^""\\])*""", "")
    $opens = ([regex]::Matches($noStrings, '\[')).Count
    $closes = ([regex]::Matches($noStrings, '\]')).Count
    return ($opens - $closes)
}

function Clean-PrismPwToml([string]$rawContent, [string]$fileNameNoExt, [string]$fullFileName, [hashtable]$sideOverrides) {
    $lines = $rawContent -split "\r?\n"
    $out = New-Object System.Collections.Generic.List[string]
    $skipSection = $false
    $skipBracketDepth = 0
    $isCurseForge = $rawContent -match '(?m)^\[update\.curseforge\]'
    $hasSideLine = $false

    $overrideSide = $null
    if ($sideOverrides.ContainsKey($fullFileName)) {
        $overrideSide = [string]$sideOverrides[$fullFileName]
    } elseif ($sideOverrides.ContainsKey($fileNameNoExt)) {
        $overrideSide = [string]$sideOverrides[$fileNameNoExt]
    }

    foreach ($line in $lines) {
        $trimmed = $line.Trim()

        # Continue skipping a multi-line x-prismlauncher array value
        if ($skipBracketDepth -gt 0) {
            $skipBracketDepth += Get-BracketDelta $trimmed
            if ($skipBracketDepth -lt 0) { $skipBracketDepth = 0 }
            continue
        }

        # Detect table headers
        if ($trimmed -match '^\[\[?([^\]]+)\]\]?$') {
            $header = $matches[1].Trim()
            if ($header -like 'x-prismlauncher*') {
                $skipSection = $true
                continue
            } else {
                $skipSection = $false
            }
        }
        if ($skipSection) { continue }

        # Skip top-level x-prismlauncher keys (single-line or multi-line array)
        if ($trimmed -match '^x-prismlauncher') {
            $delta = Get-BracketDelta $trimmed
            if ($delta -gt 0) { $skipBracketDepth = $delta }
            continue
        }

        # Normalize side field
        if ($trimmed -match "^side\s*=\s*['""]?([^'""]*)['""]?\s*$") {
            $origSide = $matches[1].Trim()
            $newSide = $origSide
            if ($overrideSide) {
                $newSide = $overrideSide
            } elseif ($isCurseForge) {
                if ($origSide -eq 'client') { $newSide = 'client' } else { $newSide = 'both' }
            } else {
                if ([string]::IsNullOrWhiteSpace($origSide)) { $newSide = 'both' }
            }
            $out.Add("side = '$newSide'")
            $hasSideLine = $true
            continue
        }

        $out.Add($line)
    }

    if (-not $hasSideLine) {
        $fallbackSide = if ($overrideSide) { $overrideSide } else { 'both' }
        $insertIdx = 0
        for ($i = 0; $i -lt $out.Count; $i++) {
            if ($out[$i].Trim().StartsWith('[')) { break }
            if (-not [string]::IsNullOrWhiteSpace($out[$i])) { $insertIdx = $i + 1 }
        }
        $out.Insert($insertIdx, "side = '$fallbackSide'")
    }

    $clean = New-Object System.Collections.Generic.List[string]
    $prevBlank = $false
    foreach ($l in $out) {
        $isBlank = [string]::IsNullOrWhiteSpace($l)
        if ($isBlank -and $prevBlank) { continue }
        $clean.Add($l)
        $prevBlank = $isBlank
    }
    while ($clean.Count -gt 0 -and [string]::IsNullOrWhiteSpace($clean[$clean.Count - 1])) {
        $clean.RemoveAt($clean.Count - 1)
    }
    return ($clean -join "`n") + "`n"
}

Write-Host "=== Crust to Cosmos Packwiz Sync ===" -ForegroundColor Cyan
Write-Host "Source : $mcDir"
Write-Host "Target : $packRoot"
if ($DryRun) { Write-Host "[DRY RUN] No files will be modified." -ForegroundColor Yellow }

# 1. Optional version update in pack.toml
if (-not [string]::IsNullOrWhiteSpace($Version)) {
    Write-Host "Updating pack.toml version -> $Version" -ForegroundColor Green
    if (-not $DryRun) {
        $tomlText = Get-Content -LiteralPath $packTomlPath -Raw -Encoding UTF8
        $tomlText = [regex]::Replace($tomlText, '(?m)^version\s*=\s*"[^"]*"', "version = `"$Version`"")
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($packTomlPath, $tomlText, $utf8NoBom)
    }
}

$packTomlRaw = Get-Content -LiteralPath $packTomlPath -Raw -Encoding UTF8
$packVersion = if ($packTomlRaw -match '(?m)^version\s*=\s*"([^"]+)"') { $matches[1] } else { "0.1.0" }

# 2. Sync mods (Prism .index/*.pw.toml + unindexed local jars)
$srcModsDir = Join-Path $mcDir "mods"
$srcIndexDir = Join-Path $srcModsDir ".index"
$dstModsDir = Join-Path $packRoot "mods"

$excludeMods = @()
if ($manifest.excludeMods) { $excludeMods = @($manifest.excludeMods) }
if ($manifest.disabledContent) { $excludeMods += @($manifest.disabledContent) }

$sideOverrides = @{}
if ($manifest.modSideOverrides) {
    $manifest.modSideOverrides.PSObject.Properties | ForEach-Object {
        $sideOverrides[$_.Name] = $_.Value
    }
}

$activeJars = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
Get-ChildItem -LiteralPath $srcModsDir -Filter "*.jar" -File -Force | ForEach-Object {
    [void]$activeJars.Add($_.Name)
}

$indexedJars = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
$wantedModFiles = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)

$pwSynced = 0
$pwSkippedDisabled = 0
$pwExcluded = 0
$localJarsCopied = 0
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (-not $DryRun -and -not (Test-Path -LiteralPath $dstModsDir)) {
    New-Item -ItemType Directory -Path $dstModsDir -Force | Out-Null
}

if (Test-Path -LiteralPath $srcIndexDir) {
    $pwFiles = Get-ChildItem -LiteralPath $srcIndexDir -Filter "*.pw.toml" -File -Force | Sort-Object Name
    foreach ($pf in $pwFiles) {
        $raw = Get-Content -LiteralPath $pf.FullName -Raw -Encoding UTF8
        $jarName = $null
        if ($raw -match "(?m)^filename\s*=\s*(?<quote>['""])(?<jar>.+?)\k<quote>\s*$") {
            $jarName = Split-Path -Leaf $matches.jar
        }
        if (-not $jarName -or -not $activeJars.Contains($jarName)) {
            $pwSkippedDisabled++
            continue
        }
        [void]$indexedJars.Add($jarName)

        if ((Test-AnyGlob $pf.Name $excludeMods) -or (Test-AnyGlob $jarName $excludeMods)) {
            $pwExcluded++
            continue
        }

        $slug = $pf.Name -replace '\.pw\.toml$', ''
        $cleaned = Clean-PrismPwToml $raw $slug $pf.Name $sideOverrides
        [void]$wantedModFiles.Add($pf.Name)

        if (-not $DryRun) {
            $dstFile = Join-Path $dstModsDir $pf.Name
            $writeIt = $true
            if (Test-Path -LiteralPath $dstFile) {
                $old = Get-Content -LiteralPath $dstFile -Raw -Encoding UTF8
                if ($old -eq $cleaned) { $writeIt = $false }
            }
            if ($writeIt) {
                [System.IO.File]::WriteAllText($dstFile, $cleaned, $utf8NoBom)
            }
        }
        $pwSynced++
    }
}

$localJarNames = New-Object System.Collections.Generic.List[string]
foreach ($jarName in ($activeJars | Sort-Object)) {
    if ($indexedJars.Contains($jarName)) { continue }
    if (Test-AnyGlob $jarName $excludeMods) {
        $pwExcluded++
        continue
    }
    [void]$wantedModFiles.Add($jarName)
    $localJarNames.Add($jarName)
    if (-not $DryRun) {
        $srcJar = Join-Path $srcModsDir $jarName
        $dstJar = Join-Path $dstModsDir $jarName
        $needCopy = $true
        if (Test-Path -LiteralPath $dstJar) {
            $sInfo = Get-Item -LiteralPath $srcJar -Force
            $dInfo = Get-Item -LiteralPath $dstJar -Force
            if ($sInfo.Length -eq $dInfo.Length -and $sInfo.LastWriteTimeUtc -eq $dInfo.LastWriteTimeUtc) {
                $needCopy = $false
            }
        }
        if ($needCopy) {
            Copy-Item -LiteralPath $srcJar -Destination $dstJar -Force
            (Get-Item -LiteralPath $dstJar -Force).LastWriteTimeUtc = (Get-Item -LiteralPath $srcJar -Force).LastWriteTimeUtc
        }
    }
    $localJarsCopied++
}

$staleMods = 0
if (-not $DryRun -and (Test-Path -LiteralPath $dstModsDir)) {
    Get-ChildItem -LiteralPath $dstModsDir -File -Force | ForEach-Object {
        if (-not $wantedModFiles.Contains($_.Name)) {
            Remove-Item -LiteralPath $_.FullName -Force
            $staleMods++
        }
    }
}

Write-Host ("[mods] {0} indexed (.pw.toml), {1} local jar ({2}), {3} skipped/disabled, {4} excluded, {5} stale removed" -f `
    $pwSynced, $localJarsCopied, ($localJarNames -join ", "), $pwSkippedDisabled, $pwExcluded, $staleMods)

# 3. Sync whitelisted config/ files
$srcConfigDir = Join-Path $mcDir "config"
$dstConfigDir = Join-Path $packRoot "config"
$configInclude = @($manifest.configInclude)
$configExclude = @($manifest.configExclude)

$allConfigFiles = Get-ChildItem -LiteralPath $srcConfigDir -File -Recurse -Force
$wantedConfigs = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)

foreach ($f in $allConfigFiles) {
    $rel = ($f.FullName.Substring($srcConfigDir.Length).TrimStart('\', '/') -replace '\\', '/')
    if ((Test-AnyGlob $rel $configInclude) -and -not (Test-AnyGlob $rel $configExclude)) {
        [void]$wantedConfigs.Add($rel)
    }
}

foreach ($pat in $configInclude) {
    $matchedAny = $false
    foreach ($rel in $wantedConfigs) {
        if (Test-AnyGlob $rel @($pat)) { $matchedAny = $true; break }
    }
    if (-not $matchedAny) {
        Write-Warning "[configInclude] Pattern matched 0 files: $pat"
    }
}

$cfgStat = Sync-FileSet $srcConfigDir $dstConfigDir $wantedConfigs
Write-Host ("[config] {0} matched (out of {1} total), {2} copied, {3} unchanged, {4} stale removed" -f `
    $cfgStat.Total, $allConfigFiles.Count, $cfgStat.Copied, $cfgStat.Unchanged, $cfgStat.Deleted)

if ($DryRun) {
    Write-Host "--- Matched config/ files (preview) ---" -ForegroundColor Yellow
    $wantedConfigs | Sort-Object | ForEach-Object { Write-Host "  config/$_" }
}

# 4. Sync general directories
foreach ($dirSpec in $manifest.syncDirectories) {
    $dirName = $dirSpec.name
    $srcDir = Join-Path $mcDir $dirName
    $dstDir = Join-Path $packRoot $dirName
    if (-not (Test-Path -LiteralPath $srcDir)) {
        Write-Warning "Directory not found in instance, skipping: $dirName"
        continue
    }
    $exList = if ($dirSpec.exclude) { @($dirSpec.exclude) } else { @() }
    $wanted = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    Get-ChildItem -LiteralPath $srcDir -File -Recurse -Force | ForEach-Object {
        $rel = ($_.FullName.Substring($srcDir.Length).TrimStart('\', '/') -replace '\\', '/')
        if (-not (Test-AnyGlob $rel $exList)) {
            [void]$wanted.Add($rel)
        }
    }
    $stat = Sync-FileSet $srcDir $dstDir $wanted
    Write-Host ("[{0}] {1} files ({2} copied, {3} unchanged, {4} stale removed)" -f `
        $dirName, $stat.Total, $stat.Copied, $stat.Unchanged, $stat.Deleted)
}

if ($DryRun) {
    Write-Host "Dry run complete." -ForegroundColor Yellow
    exit 0
}

# 5. Run packwiz refresh (and optional exports)
$packwizExe = Find-PackwizExe
Push-Location $packRoot
try {
    # A fresh checkout has no generated index. Packwiz reads it before refreshing.
    $indexPath = Join-Path $packRoot 'index.toml'
    if (-not (Test-Path -LiteralPath $indexPath)) {
        $packText = Get-Content -LiteralPath $packTomlPath -Raw -Encoding UTF8
        if ($packText -match '(?m)^file\s*=\s*"index\.toml"\s*$' -and $packText -match '(?m)^hash\s*=\s*""\s*$') {
            New-Item -Path $indexPath -ItemType File -Value 'hash-format = "sha256"' | Out-Null
        }
    }
    Write-Host "Running packwiz refresh..." -ForegroundColor Cyan
    & $packwizExe refresh
    if ($LASTEXITCODE -ne 0) { throw "packwiz refresh failed with exit code $LASTEXITCODE" }

    $exportOutDir = Join-Path $packRoot $manifest.exportDir
    if ($Export -or $ExportModrinth) {
        if (-not (Test-Path -LiteralPath $exportOutDir)) {
            New-Item -ItemType Directory -Path $exportOutDir -Force | Out-Null
        }
    }

    if ($Export) {
        $zipName = "{0}-{1}.zip" -f $manifest.exportFilePrefix, $packVersion
        $zipPath = Join-Path $exportOutDir $zipName
        if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
        Write-Host "Exporting CurseForge pack ($Side) -> $zipPath" -ForegroundColor Cyan
        & $packwizExe curseforge export --side $Side -o $zipPath
        if ($LASTEXITCODE -ne 0) { throw "packwiz curseforge export failed with exit code $LASTEXITCODE" }
        $zipSizeMB = [math]::Round((Get-Item -LiteralPath $zipPath).Length / 1MB, 2)
        Write-Host "CurseForge export succeeded: $zipPath ($zipSizeMB MB)" -ForegroundColor Green
    }

    if ($ExportModrinth) {
        $mrName = "{0}-{1}.mrpack" -f $manifest.exportFilePrefix, $packVersion
        $mrPath = Join-Path $exportOutDir $mrName
        if (Test-Path -LiteralPath $mrPath) { Remove-Item -LiteralPath $mrPath -Force }
        Write-Host "Exporting Modrinth pack -> $mrPath" -ForegroundColor Cyan
        & $packwizExe modrinth export -o $mrPath
        if ($LASTEXITCODE -ne 0) { throw "packwiz modrinth export failed with exit code $LASTEXITCODE" }
        $mrSizeMB = [math]::Round((Get-Item -LiteralPath $mrPath).Length / 1MB, 2)
        Write-Host "Modrinth export succeeded: $mrPath ($mrSizeMB MB)" -ForegroundColor Green
    }
}
finally {
    Pop-Location
}
