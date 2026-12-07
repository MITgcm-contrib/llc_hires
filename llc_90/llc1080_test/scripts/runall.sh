#!/bin/bash
# runall.sh [NAME ...] : 5-day runs, one after another ($NPROC MPI ranks each).
# Default: all runs in the list below. Log line per run: name, return code, seconds.
. "$(dirname "$0")/env.sh"
LIST="A   A  dug 0.6 0
Ap6 Ap dug 0.6 0
Ap  Ap dug 1.0 0
B   B  dug 1.0 1
C   B  new 1.0 1
B6  B  dug 0.6 1
C6  B  new 0.6 1
B6s B  dug 0.6 1 2.0
C6s B  new 0.6 1 2.0"
echo "$LIST" | while read name build bathy imp wd shear; do
  if [ $# -gt 0 ] && [[ " $* " != *" $name "* ]]; then continue; fi
  $TEST/scripts/mkrun.sh $name $build $bathy $imp $wd $shear; cd $W/run_$name
  s=$(date +%s); $MPIEXEC -n $NPROC ./mitgcmuv < /dev/null > out.log 2>&1; rc=$?
  echo "$name rc=$rc $(( $(date +%s) - s ))s $(tail -1 STDOUT.0000)"
done
