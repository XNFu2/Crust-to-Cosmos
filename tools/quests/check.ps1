# Read only. -CompanionJar <jar> replaces the instance companion for resource checks only.
[CmdletBinding()]
param(
    [string]$Moddev = (Join-Path $PSScriptRoot '../../../Crust-to-Cosmos-Companion/build/moddev'),
    [string]$Game = (Join-Path $PSScriptRoot '..\..\minecraft'),
    [string]$Java = 'java',
    [string]$CompanionJar,
    [string]$BookDir = (Join-Path $Game 'config/ftbquests/quests'),
    [string]$PreviousBookDir,
    [switch]$QuestFlowMigration
)
$ErrorActionPreference = 'Stop'
$Game = (Resolve-Path -LiteralPath $Game).Path
$checkArgs = @($Game)
if ($PSBoundParameters.ContainsKey('CompanionJar')) {
    if (-not (Test-Path -LiteralPath $CompanionJar -PathType Leaf) -or
        [IO.Path]::GetExtension($CompanionJar) -ne '.jar') {
        throw "Expected a companion JAR file: $CompanionJar"
    }
    $checkArgs += (Resolve-Path -LiteralPath $CompanionJar).Path
} else {
    $checkArgs += '-'
}
$checkArgs += (Resolve-Path -LiteralPath $BookDir).Path
if ($PSBoundParameters.ContainsKey('PreviousBookDir')) {
    $checkArgs += (Resolve-Path -LiteralPath $PreviousBookDir).Path
}
if ($QuestFlowMigration) {
    if (-not $PreviousBookDir) { throw '-QuestFlowMigration requires -PreviousBookDir' }
    $checkArgs += '--quest-flow-migration'
}
$classpath = @(Get-Content -LiteralPath "$Moddev\clientLegacyClasspath.txt" -Encoding utf8)
$classpath += (Get-ChildItem -Path "$Moddev\artifacts\neoforge-*-merged.jar").FullName
$ftb = @(Get-ChildItem -Path "$Game\mods\ftb-library-neoforge-*.jar")
if ($ftb.Count -ne 1) { throw "Expected one FTB Library in $Game\mods" }
$classpath += $ftb[0].FullName
Push-Location -LiteralPath $PSScriptRoot
try {
    & python -X utf8 -B campaign.py --book $checkArgs[2]
    if ($LASTEXITCODE -ne 0) { throw "Campaign source audit failed with exit code $LASTEXITCODE" }
    & $Java '-Dfile.encoding=UTF-8' '-Dlog4j2.configurationFile=quiet.xml' -classpath ($classpath -join [IO.Path]::PathSeparator) QuestCheck.java @checkArgs
    if ($LASTEXITCODE -ne 0) { throw "Quest audit failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}
