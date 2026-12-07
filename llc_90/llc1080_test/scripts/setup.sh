#!/bin/bash
# Get the source trees: MITgcm checkpoint69f and checkpoint69t, ecco_darwin (pkg/wetdry).
# pkg/tides comes from this repository (llc_90/tides_exps/pkg_tides).
set -e; . "$(dirname "$0")/env.sh"
mkdir -p $W; cd $W
[ -d MITgcm ]      || git clone https://github.com/MITgcm/MITgcm
[ -d ecco_darwin ] || git clone https://github.com/MITgcm-contrib/ecco_darwin
for t in 69f 69t; do
  if [ ! -d MITgcm_$t ]; then
    mkdir MITgcm_$t; git -C MITgcm archive checkpoint$t | tar -x -C MITgcm_$t
  fi
  ln -sfn $HIRES/llc_90/tides_exps/pkg_tides MITgcm_$t/pkg/tides
done
ln -sfn $W/ecco_darwin/pkg/wetdry/src MITgcm_69t/pkg/wetdry
git -C ecco_darwin log -1 --format='ecco_darwin %h %ad %s' --date=short
