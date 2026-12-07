#!/bin/bash
# build.sh [A|Ap|B ...]   (default: all three)
#   A  : checkpoint69f, Athena llc1080 code            (run A)
#   Ap : checkpoint69t, Athena code_69t                (runs Ap, Ap6)
#   B  : checkpoint69t, Athena code_wetdry_69t + code_69t, pkg/wetdry  (runs B, C, B6, C6)
# SAL is not built (it needs SHTns); the Athena code_sal* folders are not used.
set -e; . "$(dirname "$0")/env.sh"
OF=$TEST/darwin_arm64_gfortran_mpi_spice
for b in ${@:-A Ap B}; do
  case $b in
    A)  tree=69f; mods="$TEST/code $ATH/code" ;;
    Ap) tree=69t; mods="$TEST/code $ATH/code_69t" ;;
    B)  tree=69t; mods="$TEST/code_wetdry $TEST/code $ATH/code_wetdry_69t $ATH/code_69t" ;;
    *)  echo "unknown build $b"; exit 1 ;;
  esac
  d=$W/build_$b; rm -rf $d; mkdir -p $d; cd $d
  $W/MITgcm_$tree/tools/genmake2 -rootdir $W/MITgcm_$tree -mpi -mods "$mods" -of $OF > genmake.out 2>&1
  make depend > depend.out 2>&1
  make -j 8 > make.out 2>&1
  ls -l $d/mitgcmuv
done
