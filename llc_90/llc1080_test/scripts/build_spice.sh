#!/bin/bash
# Build libspice.a (NAIF SPICE Fortran toolkit) for pkg/tides and download the kernels.
# MITgcm is compiled with -fconvert=big-endian, which also applies to the binary
# kernel (DAF) files that SPICE opens; spice_convert_native.patch adds
# CONVERT='NATIVE' to those OPEN statements. Without it: SPICE(DAFNOSUCHHANDLE).
# Default toolkit: macOS gfortran 64 bit. For Linux set
#   PKG=PC_Linux_gfortran_64bit
set -e; . "$(dirname "$0")/env.sh"
PKG=${PKG:-MacIntel_OSX_gfortran_64bit}
N=https://naif.jpl.nasa.gov/pub/naif
mkdir -p $SPICE_DIR; cd $SPICE_DIR
[ -f toolkit.tar.Z ] || curl -f -o toolkit.tar.Z $N/toolkit/FORTRAN/$PKG/packages/toolkit.tar.Z
[ -d toolkit ] || (uncompress -c toolkit.tar.Z | tar x)
rm -rf build; mkdir build; cd build
cp ../toolkit/src/spicelib/*.f ../toolkit/src/spicelib/*.inc .
patch -p1 < $TEST/scripts/spice_convert_native.patch
ls *.f | xargs -P 8 -n 40 gfortran -c -O2 -std=legacy -fno-automatic -w
rm -f ../libspice.a; ar crs ../libspice.a *.o; cd ..
for f in lsk/naif0012.tls fk/planets/earth_assoc_itrf93.tf spk/planets/de430.bsp \
         pck/pck00010.tpc pck/gm_de431.tpc; do
  mkdir -p kernels/$(dirname $f)
  [ -f kernels/$f ] || curl -f -o kernels/$f $N/generic_kernels/$f
done
ls -l $SPICE_DIR/libspice.a; du -sh $SPICE_DIR/kernels
