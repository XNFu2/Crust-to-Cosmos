[CmdletBinding(SupportsShouldProcess)]
param([switch]$Restore)
$ErrorActionPreference = 'Stop'
$mods = Join-Path (Split-Path $PSScriptRoot -Parent) 'minecraft/mods'
# The development-tool exclusions are distribution-only. These content choices apply on both sides.
$patterns = (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'sync-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json).disabledContent
$files = @(Get-ChildItem -LiteralPath $mods -File)
foreach ($file in $files) {
    $active = $file.Name -replace '\.disabled$', ''
    if (-not ($patterns | Where-Object { $active -like $_ })) { continue }
    $target = if ($Restore) { $active } else { $active + '.disabled' }
    if ($file.Name -eq $target) { continue }
    if (Test-Path -LiteralPath (Join-Path $mods $target)) { throw "Target already exists: $target" }
    if ($PSCmdlet.ShouldProcess($file.FullName, "Rename to $target")) {
        Rename-Item -LiteralPath $file.FullName -NewName $target
        Write-Output $target
    }
}
