#!/bin/bash
# mkrun.sh NAME BUILD BATHY(dug|new) IMPLICDIV WETDRY(0|1) [WDSHEARDEPTH]
#   make run folder $W/run_NAME ; WDSHEARDEPTH (m) sets wdShearDepth in data.wetdry
set -e; . "$(dirname "$0")/env.sh"
d=$W/run_$1; rm -rf $d; mkdir -p $d; cd $d
cp $TEST/input/* .
ln -s $SPICE_DIR/kernels kernels
for f in 1 2 3 4 5; do ln -s $W/grid/tile00$f.mitgrid .; done
for f in THETA SALT SIarea SIheff SIhsnow; do ln -s $W/inputs/${f}_llc90.bin .; done
ln -s $W/build_$2/mitgcmuv .
ln -s $W/inputs/depth_llc90_$3.bin depth.bin; ln -s $W/inputs/draft_llc90_$3.bin draft.bin
sed -i.bak "s/^ implicDiv2DFlow = .*/ implicDiv2DFlow = $4,/" data
if [ "$5" = 1 ]; then
  sed -i.bak 's/^ useShelfIce *= *\.TRUE\.,/&\
 useWETDRY      = .TRUE.,/' data.pkg
  [ -n "$6" ] && sed -i.bak "s/^ wdCritDepth.*/&\\
 wdShearDepth = $6,/" data.wetdry
else
  rm data.wetdry
fi
[ "$2" = A ] || sed -i.bak '/kpp_tavefreq/d' data.kpp    # removed in 69t (pkg/timeave gone)
rm -f *.bak
