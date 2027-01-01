#!/bin/bash
# shots.sh "start main school" samples width height: pictures of the city, each in a process of its own, two at a time (PYTHON: Python with bpy)
cd "$(dirname "$0")"; O=${CITY_CHECK:-/tmp/city_check}; mkdir -p $O; echo $1 | tr ' ' '\n' | xargs -P 2 -I{} sh -c "${PYTHON:-python3} city.py {} $2 $3 $4 > $O/log_{}.txt 2>&1"; echo finished > $O/done
