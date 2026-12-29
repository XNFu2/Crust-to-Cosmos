#Requires -Version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

$packRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$syncScript = Join-Path $packRoot "sync-and-export.ps1"
$manifestPath = Join-Path $packRoot "sync-manifest.json"
$packTomlPath = Join-Path $packRoot "pack.toml"
$versionScript = Join-Path (Split-Path -Parent $packRoot) "tools\pack_version.py"

function Invoke-PackVersion([string[]]$VersionArgs) {
    & python -B -X utf8 $versionScript @VersionArgs
    if ($LASTEXITCODE -ne 0) { throw "整合包版本检查或修改失败，退出码 $LASTEXITCODE" }
}

function Get-PackField([string]$text, [string]$field) {
    $pattern = '(?m)^[ \t]*' + $field + '[ \t]*=[ \t]*(["''])([^\r\n]+?)\1[ \t]*(?:#.*)?\r?$'
    if ($text -match $pattern) { return $Matches[2] }
    throw "pack.toml 缺少有效的 $field 字段"
}

function Get-PackStatus {
    $packRaw = Get-Content -LiteralPath $packTomlPath -Raw -Encoding UTF8
    $name = Get-PackField $packRaw "name"
    $ver = Get-PackField $packRaw "version"
    $mc = Get-PackField $packRaw "minecraft"
    $nf = Get-PackField $packRaw "neoforge"

    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $rawMcDir = $manifest.instanceMinecraftDir
    $mcDir = if ([System.IO.Path]::IsPathRooted($rawMcDir)) {
        [System.IO.Path]::GetFullPath($rawMcDir)
    } else {
        [System.IO.Path]::GetFullPath((Join-Path $packRoot $rawMcDir))
    }

    $modCount = if (Test-Path (Join-Path $mcDir "mods")) {
        (Get-ChildItem -LiteralPath (Join-Path $mcDir "mods") -Filter "*.jar" -File -Force).Count
    } else { 0 }

    $cfgRules = @($manifest.configInclude).Count
    $localFile = Join-Path (Split-Path -Parent $packRoot) '.ctc-local.json'
    $exportRoot = $packRoot
    if (Test-Path -LiteralPath $localFile) {
        $exportRoot = (Get-Content -LiteralPath $localFile -Raw -Encoding UTF8 | ConvertFrom-Json).project
        if (!(Test-Path -LiteralPath $exportRoot -PathType Container)) {throw 'Missing CTC project directory'}
    }
    $distDir = Join-Path $exportRoot $manifest.exportDir
    $latestZip = $null
    if (Test-Path -LiteralPath $distDir) {
        $latestZip = Get-ChildItem -LiteralPath $distDir -Filter "*.zip" -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    }

    return [PSCustomObject]@{
        Name      = $name
        Version   = $ver
        MC        = $mc
        NeoForge  = $nf
        McDir     = $mcDir
        DistDir   = $distDir
        ModCount  = $modCount
        CfgRules  = $cfgRules
        LatestZip = $latestZip
    }
}

function Pause-Return {
    Write-Host ""
    Write-Host "按任意键返回菜单..." -ForegroundColor DarkGray
    try {
        [void][Console]::ReadKey($true)
    } catch {
        Read-Host "按 Enter 返回菜单" | Out-Null
    }
}

function Request-PackVersionChange([string]$currentVersion, [switch]$Export) {
    Write-Host "当前整合包版本 v$currentVersion" -ForegroundColor Cyan
    if ($Export) {
        $value = (Read-Host "输入新版本号，例如 0.2.0 或 0.2.0-rc.1，留空取消").Trim()
        $prompt = "写入版本、同步并导出 CurseForge 包？[y/N]"
    } else {
        Write-Host "patch / minor / major 递增版本，sync 按 pack.toml 修复主菜单版本"
        $value = (Read-Host "输入版本号或上述命令，留空取消").Trim()
        $prompt = "确认写入版本？不会打包。[y/N]"
    }
    if (-not $value) { Write-Host "已取消。"; return }
    $versionArgs = @("--set", $value)
    if (-not $Export) {
        if ($value -eq "sync") {
            # Preview an explicit target so an out-of-date caption can be repaired.
            $versionArgs = @("--set", $currentVersion)
        } elseif ($value -in @("patch", "minor", "major")) {
            $versionArgs = @("--bump", $value.ToLowerInvariant())
        }
    }
    Invoke-PackVersion $versionArgs
    if ((Read-Host $prompt).Trim() -notin @("y", "yes")) {
        Write-Host "已取消。"
        return
    }
    if ((Get-PackStatus).Version -cne $currentVersion) {
        throw "预览后 pack.toml 版本已变化，请重新预览"
    }
    if ($Export) {
        & $syncScript -Version $value -Export
    } elseif ($value -eq "sync") {
        Invoke-PackVersion @("--write")
    } else {
        Invoke-PackVersion ($versionArgs + "--write")
    }
}

function Run-ConfiguredDefaultsDiff([string]$mcDir) {
    Write-Host "=== configureddefaults 与 minecraft/ 差异检查 ===" -ForegroundColor Cyan
    $cdRoot = Join-Path $mcDir "configureddefaults"
    if (-not (Test-Path -LiteralPath $cdRoot)) {
        Write-Warning "未找到目录: $cdRoot"
        return
    }

    $files = Get-ChildItem -LiteralPath $cdRoot -File -Recurse -Force | Sort-Object FullName
    $diffCount = 0
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($cdRoot.Length).TrimStart('\') -replace '\\', '/'
        if ($rel -eq 'README.md') { continue }
        $mcFile = Join-Path $mcDir ($rel -replace '/', '\')
        if (-not (Test-Path -LiteralPath $mcFile)) {
            Write-Host ("  [仅在CD] {0}" -f $rel) -ForegroundColor Yellow
            continue
        }
        $h1 = (Get-FileHash -LiteralPath $f.FullName -Algorithm MD5).Hash
        $h2 = (Get-FileHash -LiteralPath $mcFile -Algorithm MD5).Hash
        if ($h1 -eq $h2) {
            Write-Host ("  [一致  ] {0}" -f $rel) -ForegroundColor Green
        } else {
            $diffCount++
            $t1 = $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
            $t2 = (Get-Item -LiteralPath $mcFile).LastWriteTime.ToString("yyyy-MM-dd HH:mm")
            Write-Host ("  [有差异] {0}  (CD: {1} | MC: {2})" -f $rel, $t1, $t2) -ForegroundColor Yellow
        }
    }
    Write-Host ""
    if ($diffCount -eq 0) {
        Write-Host "全部客户端预设均已同步一致。" -ForegroundColor Green
    } else {
        Write-Host ("共有 {0} 个文件存在差异（可按需确认是否同步到 configureddefaults）。" -f $diffCount) -ForegroundColor Yellow
    }
}

function Inspect-LatestZip([string]$distDir) {
    Write-Host "=== 校验最新 CurseForge ZIP 导出包 ===" -ForegroundColor Cyan
    if (-not (Test-Path -LiteralPath $distDir)) {
        Write-Warning "导出目录不存在: $distDir"
        return
    }
    $latest = Get-ChildItem -LiteralPath $distDir -Filter "*.zip" -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $latest) {
        Write-Warning "未找到任何 .zip 导出包，请先执行导出。"
        return
    }

    Invoke-PackVersion @("--verify", $latest.FullName)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::OpenRead($latest.FullName)
    try {
        $sizeMB = [math]::Round($latest.Length / 1MB, 2)
        Write-Host ("文件  : {0} ({1} MB, 共 {2} 项)" -f $latest.Name, $sizeMB, $zip.Entries.Count) -ForegroundColor White

        $mEntry = $zip.GetEntry("manifest.json")
        if ($mEntry) {
            $reader = New-Object System.IO.StreamReader($mEntry.Open())
            $mJson = $reader.ReadToEnd() | ConvertFrom-Json
            $reader.Close()
            Write-Host ("信息  : {0} v{1} | MC {2} | {3}" -f $mJson.name, $mJson.version, $mJson.minecraft.version, $mJson.minecraft.modLoaders[0].id) -ForegroundColor Green
            Write-Host ("模组  : manifest.json 含 {0} 个 CurseForge 索引" -f $mJson.files.Count) -ForegroundColor Green
        }

        Write-Host ""
        Write-Host "--- 目录结构统计 ---" -ForegroundColor Cyan
        $zip.Entries | ForEach-Object {
            $parts = $_.FullName -split '/'
            if ($parts[0] -eq 'overrides' -and $parts.Count -gt 1) { "overrides/$($parts[1])" } else { $parts[0] }
        } | Group-Object | Sort-Object Name | ForEach-Object {
            Write-Host ("  {0,-32} {1,4} 项" -f $_.Name, $_.Count)
        }

        $ovrMods = $zip.Entries | Where-Object { $_.FullName -like 'overrides/mods/*' }
        if ($ovrMods) {
            Write-Host ""
            Write-Host "--- overrides/mods/ (本地/外部 JAR) ---" -ForegroundColor Cyan
            $ovrMods | ForEach-Object { Write-Host ("  {0}" -f $_.FullName) }
        }
    }
    finally {
        $zip.Dispose()
    }
}

function Open-InEditor([string]$filePath) {
    $codeCmd = Get-Command code -ErrorAction SilentlyContinue
    if ($codeCmd) {
        Start-Process -FilePath $codeCmd.Source -ArgumentList "`"$filePath`""
        Write-Host "已在 VS Code 中打开: $filePath" -ForegroundColor Green
    } else {
        Start-Process -FilePath "notepad.exe" -ArgumentList "`"$filePath`""
        Write-Host "已在记事本中打开: $filePath" -ForegroundColor Green
    }
}

$menuItems = @(
    @{ Key = "1"; Title = "一键同步 + 导出 CurseForge (.zip)";       Desc = "使用当前版本，输出到导出目录" }
    @{ Key = "2"; Title = "升级版本号并导出 CurseForge (.zip)";      Desc = "预览、确认并同步主菜单版本" }
    @{ Key = "3"; Title = "一键同步 + 双格式导出 (.zip + .mrpack)";  Desc = "同时导出 CurseForge 与 Modrinth 包" }
    @{ Key = "4"; Title = "仅同步并刷新 Packwiz 索引";               Desc = "同步文件并运行 packwiz refresh，不打包" }
    @{ Key = "5"; Title = "预览白名单命中的 config 清单 (Dry Run)";  Desc = "只扫描预览，不改动任何文件" }
    @{ Key = "6"; Title = "检查 configureddefaults 同步差异";        Desc = "对比客户端预设与 minecraft/ 差异" }
    @{ Key = "7"; Title = "校验最新导出 ZIP 包内容";                 Desc = "检查 manifest.json 模组数与 overrides 明细" }
    @{ Key = "8"; Title = "编辑 sync-manifest.json (白名单)";        Desc = "增减强制导出的 config 与排除模组" }
    @{ Key = "9"; Title = "打开导出目录";                Desc = "在资源管理器中打开输出文件夹" }
    @{ Key = "V"; Title = "仅修改整合包版本或修复主菜单";            Desc = "预览并确认，不同步文件或导出" }
    @{ Key = "0"; Title = "退出";                                    Desc = "也可按 Q 或 Esc 退出" }
)

function Render-Menu([int]$selectedIdx, $status) {
    Clear-Host
    $line = "=" * 68
    Write-Host $line -ForegroundColor DarkCyan
    Write-Host ("  {0}  |  Packwiz 打包控制台 (TUI)" -f $status.Name) -ForegroundColor Cyan
    Write-Host $line -ForegroundColor DarkCyan
    Write-Host ("  当前版本 : v{0,-12}   MC / NeoForge : {1} / {2}" -f $status.Version, $status.MC, $status.NeoForge) -ForegroundColor White
    Write-Host ("  启用模组 : {0,-13}   config 白名单 : {1} 条规则" -f $status.ModCount, $status.CfgRules) -ForegroundColor Gray
    if ($status.LatestZip) {
        $sz = [math]::Round($status.LatestZip.Length / 1MB, 2)
        $tm = $status.LatestZip.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
        Write-Host ("  最新导出 : {0} ({1} MB, {2})" -f $status.LatestZip.Name, $sz, $tm) -ForegroundColor DarkGreen
    } else {
        Write-Host "  最新导出 : (尚未生成)" -ForegroundColor DarkYellow
    }
    Write-Host ("-" * 68) -ForegroundColor DarkGray
    Write-Host "  [↑/↓] 移动  [Enter] 执行  [1-9/V] 直达  [0/Q/Esc] 退出" -ForegroundColor DarkGray
    Write-Host ""

    for ($i = 0; $i -lt $menuItems.Count; $i++) {
        $item = $menuItems[$i]
        $prefix = if ($i -eq $selectedIdx) { " > " } else { "   " }
        $label = "[{0}] {1}" -f $item.Key, $item.Title
        if ($i -eq $selectedIdx) {
            Write-Host ("{0}{1}" -f $prefix, $label) -ForegroundColor White -BackgroundColor DarkCyan -NoNewline
            Write-Host ("  {0}" -f $item.Desc) -ForegroundColor Cyan
        } else {
            Write-Host ("{0}{1}" -f $prefix, $label) -ForegroundColor Gray -NoNewline
            Write-Host ("  {0}" -f $item.Desc) -ForegroundColor DarkGray
        }
    }
    Write-Host ""
}

function Invoke-MenuAction([string]$key, $status) {
    Clear-Host
    try {
        switch ($key) {
            "1" {
                & $syncScript -Export
            }
            "2" {
                Request-PackVersionChange $status.Version -Export
            }
            "V" {
                Request-PackVersionChange $status.Version
            }
            "3" {
                & $syncScript -Export -ExportModrinth
            }
            "4" {
                & $syncScript
            }
            "5" {
                & $syncScript -DryRun
            }
            "6" {
                Run-ConfiguredDefaultsDiff $status.McDir
            }
            "7" {
                Inspect-LatestZip $status.DistDir
            }
            "8" {
                Open-InEditor $manifestPath
            }
            "9" {
                if (-not (Test-Path -LiteralPath $status.DistDir)) {
                    New-Item -ItemType Directory -Path $status.DistDir -Force | Out-Null
                }
                Start-Process explorer.exe "`"$($status.DistDir)`""
                Write-Host "已打开目录: $($status.DistDir)" -ForegroundColor Green
            }
        }
    }
    catch {
        Write-Host ""
        Write-Host "[执行失败] $($_.Exception.Message)" -ForegroundColor Red
    }
    Pause-Return
}

$selected = 0
while ($true) {
    $status = Get-PackStatus
    Render-Menu $selected $status

    $keyInfo = [Console]::ReadKey($true)
    $k = $keyInfo.Key
    $ch = $keyInfo.KeyChar

    if ($k -eq [ConsoleKey]::UpArrow -or $ch -eq 'w' -or $ch -eq 'W' -or $ch -eq 'k' -or $ch -eq 'K') {
        $selected = ($selected - 1 + $menuItems.Count) % $menuItems.Count
        continue
    }
    if ($k -eq [ConsoleKey]::DownArrow -or $ch -eq 's' -or $ch -eq 'S' -or $ch -eq 'j' -or $ch -eq 'J') {
        $selected = ($selected + 1) % $menuItems.Count
        continue
    }
    if ($k -eq [ConsoleKey]::Escape -or $ch -eq 'q' -or $ch -eq 'Q') {
        break
    }
    if ($k -eq [ConsoleKey]::Enter) {
        $chosenKey = $menuItems[$selected].Key
        if ($chosenKey -eq "0") { break }
        Invoke-MenuAction $chosenKey $status
        continue
    }

    # Direct shortcuts 0-9 and V.
    $charStr = [string]$ch
    $matchIdx = -1
    for ($i = 0; $i -lt $menuItems.Count; $i++) {
        if ($menuItems[$i].Key -eq $charStr) { $matchIdx = $i; break }
    }
    if ($matchIdx -ge 0) {
        $selected = $matchIdx
        if ($charStr -eq "0") { break }
        Invoke-MenuAction $charStr $status
    }
}

Clear-Host
Write-Host "已退出 Crust to Cosmos Packwiz 控制台。" -ForegroundColor DarkCyan
