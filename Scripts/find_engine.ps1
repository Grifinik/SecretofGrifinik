# Prints the folder of the Unreal Engine this project is made with (run_build.ps1 and rebuild_all.ps1 use it).
# The version stands in SecretOfGrifinik.uproject ("EngineAssociation"); -Version looks for another one.
# GRIFINIK_ENGINE (an environment variable with a folder) comes first, for example a copy on a faster drive. Then the
# places where the Epic Games Launcher writes down its installs, then the usual folder.
param([string]$Version = "")

if (-not $Version) {
    $proj = Join-Path (Split-Path $PSScriptRoot -Parent) "SecretOfGrifinik.uproject"
    $Version = (Get-Content $proj -Raw | ConvertFrom-Json).EngineAssociation
}

$found = @($env:GRIFINIK_ENGINE)
$builds = Get-ItemProperty "HKCU:\SOFTWARE\Epic Games\Unreal Engine\Builds" -ErrorAction SilentlyContinue
if ($builds) { $found += $builds.$Version }
$reg = Get-ItemProperty "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$Version" -ErrorAction SilentlyContinue
if ($reg) { $found += $reg.InstalledDirectory }
$list = Join-Path "$env:ProgramData" "Epic\UnrealEngineLauncher\LauncherInstalled.dat"
if (Test-Path $list) {
    $found += (Get-Content $list -Raw | ConvertFrom-Json).InstallationList |
        Where-Object { $_.AppName -eq "UE_$Version" } | ForEach-Object { $_.InstallLocation }
}
$found += "C:\Program Files\Epic Games\UE_$Version"
foreach ($f in $found) {
    if ($f -and [IO.File]::Exists("$f\Engine\Binaries\Win64\UnrealEditor-Cmd.exe")) { return $f }
}
throw "Unreal Engine $Version was not found. Install it in the Epic Games Launcher, or give its folder with -Engine."
