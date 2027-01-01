P="/opt/bpyenv/bin/python -W ignore"; export THR=1 SPP=6
for i in 0 1 2 3; do $P mfilm.py $i 4 > work/film_$i.log 2>&1 & done; wait; echo done > work/film/done
