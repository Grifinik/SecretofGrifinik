#!/bin/sh
# Starts Scripts/check.py before every commit. check.py copies this file into .git/hooks (it updates itself from there).
cd "$(git rev-parse --show-toplevel)" || exit 1
[ -f Scripts/check.py ] || exit 0          # an older branch without the checks
set -- python3 python py
# Unreal brings its own Python: 5.9 in Python3/3.13/Win64, older ones in Python3/Win64. (Each drive is written out: Git on
# Windows does not list the drives under /, so /[c-h]/ finds nothing.)
for ue in "$GRIFINIK_ENGINE" /c/UE_5* /d/UE_5* /e/UE_5* /f/UE_5* /g/UE_5* "/c/Program Files/Epic Games"/UE_5*; do
	set -- "$@" "$ue"/Engine/Binaries/ThirdParty/Python3/*/Win64/python.exe "$ue"/Engine/Binaries/ThirdParty/Python3/Win64/python.exe
done
for py in "$@"; do
	# (on Windows "python3" can be an empty stand-in that only opens the Store: so try it first)
	if "$py" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1; then
		exec "$py" Scripts/check.py --hook
	fi
done
echo "No Python 3.9 or newer found on this computer: the checks did not run. GitHub runs them after the upload." >&2
exit 0
