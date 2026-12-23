#!/bin/bash
# vai.sh NN : aggancia, controlla e disegna la mesh sul foglio NN
cd /home/claude/case3d/src; python3 snap.py | sed 's/np.int32(\([0-9]*\))/\1/g'; python3 foglio.py /tmp/m$1.png -m $(python3 -c "
from lista import N; i=int('$1')-1; print(*N[i*6:i*6+6])")
