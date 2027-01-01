#!/bin/sh
# Starts Scripts/check.py before every commit. check.py copies this file into .git/hooks (it updates itself from there).
cd "$(git rev-parse --show-toplevel)" || exit 1
[ -f Scripts/check.py ] || exit 0          # an older branch without the checks
for py in python3 python py \
	"$GRIFINIK_ENGINE"/Engine/Binaries/ThirdParty/Python3/*/Win64/python.exe \
	/[c-h]/UE_5*/Engine/Binaries/ThirdParty/Python3/*/Win64/python.exe \
	"/c/Program Files/Epic Games"/UE_5*/Engine/Binaries/ThirdParty/Python3/*/Win64/python.exe \
	/[c-h]/UE_5*/Engine/Binaries/ThirdParty/Python3/Win64/python.exe; do
	# (5.9 has its Python in Python3/3.13/Win64, older ones in Python3/Win64)
	# (on Windows "python3" can be an empty stand-in that only opens the Store: so try it first)
	if "$py" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1; then
		exec "$py" Scripts/check.py --hook
	fi
done
echo "No Python 3.9 or newer found on this computer: the checks did not run. GitHub runs them after the upload." >&2
exit 0
