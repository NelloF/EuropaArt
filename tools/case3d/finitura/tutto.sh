cd /tmp/h3; export SCRIVI=1 BM=/tmp/h3/nuo/bmesh/
p1(){ python3 $1.py > log_$1.txt 2>&1 || { echo ERRORE $1; tail -3 log_$1.txt; }; head -1 log_$1.txt | cut -c1-300; }
p1 ritocchi; p1 timpani; p1 alette; rm -rf base; cp -r nuo/bmesh base; p1 livella; p1 attacca; p1 ponti; p1 attacca; p1 fessure
python3 sagoma.py base nuo/bmesh   # via le strisce che sporgono dalla sagoma
