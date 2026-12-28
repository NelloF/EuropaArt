cd /tmp/h3; export SCRIVI=1 BM=/tmp/h3/nuo/bmesh/
for p in ritocchi livella attacca ponti attacca fessure; do python3 $p.py > log_$p.txt 2>&1 || { echo ERRORE $p; tail -3 log_$p.txt; }; head -1 log_$p.txt | cut -c1-300; done
