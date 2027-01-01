# Mission 3's gray city to walk through on your own, as the game (without the editor). Shift sprints as long as you like.
#   powershell -ExecutionPolicy Bypass -File Scripts\play_city.ps1
# -Monster: start in the street where the monster stands, not at the landing. -School: start in front of the school.
# -Engine: the folder of Unreal, if it should not be the one that find_engine.ps1 finds. -Extra: more for Unreal's command line.
param([string]$Engine = "", [string]$Extra = "", [switch]$Monster, [switch]$School)
if ($School) { $Extra = "-NearSchool $Extra" }
if ($Monster) { $Extra = "-NearHunter $Extra" }
$projDir = Split-Path $PSScriptRoot -Parent
if (-not $Engine) { $Engine = & (Join-Path $PSScriptRoot "find_engine.ps1") }
$arguments = "`"$projDir\SecretOfGrifinik.uproject`" /Game/City/Maps/L_City -game -windowed -ResX=1600 -ResY=900 -nosplash $Extra"
Start-Process (Join-Path $Engine "Engine\Binaries\Win64\UnrealEditor.exe") -ArgumentList $arguments
