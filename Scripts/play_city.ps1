# Mission 3's gray city to walk through on your own, as the game (without the editor). Shift sprints as long as you like.
#   powershell -ExecutionPolicy Bypass -File Scripts\play_city.ps1
$projDir = Split-Path $PSScriptRoot -Parent
$engine = & (Join-Path $PSScriptRoot "find_engine.ps1")
$arguments = "`"$projDir\SecretOfGrifinik.uproject`" /Game/City/Maps/L_City -game -windowed -ResX=1600 -ResY=900 -nosplash"
Start-Process (Join-Path $engine "Engine\Binaries\Win64\UnrealEditor.exe") -ArgumentList $arguments
