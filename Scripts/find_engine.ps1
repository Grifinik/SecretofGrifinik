# Prints the folder of Unreal Engine 5.8 on this PC (run_build.ps1 and rebuild_all.ps1 use it).
# Looks where the Epic Games Launcher writes down its installs, then in the usual folder.
param([string]$Version = "5.8")

$found = @()
$reg = Get-ItemProperty "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$Version" -ErrorAction SilentlyContinue
if ($reg) { $found += $reg.InstalledDirectory }
$list = Join-Path "$env:ProgramData" "Epic\UnrealEngineLauncher\LauncherInstalled.dat"
if (Test-Path $list) {
    $found += (Get-Content $list -Raw | ConvertFrom-Json).InstallationList |
        Where-Object { $_.AppName -eq "UE_$Version" } | ForEach-Object { $_.InstallLocation }
}
$found += "C:\Program Files\Epic Games\UE_$Version"
foreach ($f in $found) {
    if ($f -and (Test-Path (Join-Path $f "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"))) { return $f }
}
throw "Unreal Engine $Version was not found. Install it in the Epic Games Launcher, or give its folder with -Engine."
