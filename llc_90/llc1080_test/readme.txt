# llc1080_test: small laptop test of the llc1080 tides + wetdry set-up
#
# llc90 grid made by 12x12 coarsening of the llc1080 grid (it nests in llc1080
# and llc8640). It is NOT the ECCO v4 llc90 grid in ../ecco_v4r*, which is
# stretched near the equator. 5 faces (no face 6, as llc1080), 173 levels,
# 13 tiles of 90x90, deltaT=300 s, 5 days (1440 steps), about 17 min per run on
# 13 cores of an Apple M-series laptop.
#
# Same code and namelists as athena/llc_1080, with these differences:
#   - no pkg/sal (it needs SHTns); tides from pkg/tides with SPICE ephemerides
#   - constant atmosphere (data.exf, EXF_NML_03): 278.15 K, q=0.004, no wind,
#     swdown=100, lwdown=300, no precipitation
#   - initial T, S, sea ice: ECCO v4r5 1 Jan 2023 (from the llc1080 files)
#
# Runs (scripts/runall.sh):
#   name build bathymetry implicDiv2DFlow wetdry
#   A    A     dug        0.6             no    69f, as athena/llc_1080/readme_sal.txt
#   Ap6  Ap    dug        0.6             no    69t (A')
#   Ap   Ap    dug        1.0             no
#   B    B     dug        1.0             yes   69t + pkg/wetdry
#   C    B     new        1.0             yes
#   B6   B     dug        0.6             yes
#   C6   B     new        0.6             yes
#   B6s  B     dug        0.6             yes   + wdShearDepth=2 (upwind vertical
#   C6s  B     new        0.6             yes     shear only where flow depth < 4 m)
# bathymetry "new": GEBCO 2026 + Wallcraft fixes + BedMachine (trillium/GEBCO/
#   GEBCO26onLLC, llc1080), RAC-weighted 12x12 mean, no minimum depth.
# bathymetry "dug": "new" deepened as v13b (water column >= 15 m in the open
#   ocean, >= 50 m under ice) plus 25 m connectivity between neighbours
#   (scripts/connect.py). Without the connectivity, run A stops at about
#   3 h in CALC_R_STAR under an ice shelf near 70S, 25E.
#
# Needs: gfortran, an MPI library, git, curl, python3 with numpy (for
# compare.py only the standard library).

# 1. settings (put them in your shell, all scripts read them)
export LLC90_WORK=$HOME/llc90_test        # work folder
export MPI_HOME=/path/to/mpi              # has bin/mpif90 bin/mpicc bin/mpiexec
T=/path/to/llc_hires/llc_90/llc1080_test  # this folder

# 2. MITgcm checkpoint69f + checkpoint69t, ecco_darwin (pkg/wetdry)
$T/scripts/setup.sh

# 3. SPICE library (patched for -fconvert=big-endian) and kernels, about 120 MB
#    (Linux: PKG=PC_Linux_gfortran_64bit $T/scripts/build_spice.sh)
$T/scripts/build_spice.sh

# 4. grid and inputs, about 160 MB, from Box trillium/llc_90/llc1080_test
#    (synced Box folder, or the Box web page), into
#    $LLC90_WORK/grid and $LLC90_WORK/inputs, then check them:
cp -r ~/Box/Public/trillium/llc_90/llc1080_test/grid ~/Box/Public/trillium/llc_90/llc1080_test/inputs $LLC90_WORK/
cd $LLC90_WORK && shasum -a 256 -c $T/checksums.sha256

# 5. build A, Ap and B (about 5 min each); the optfile is for macOS arm64,
#    for Linux start from MITgcm/tools/build_options/linux_amd64_gfortran and
#    add the last block of darwin_arm64_gfortran_mpi_spice
$T/scripts/build.sh

# 6. run (about 2 h for all 7 runs; or name some: runall.sh A C6)
$T/scripts/runall.sh | tee $LLC90_WORK/runall.log

# 7. compare
python3 $T/scripts/compare.py          # differences between runs
python3 $T/scripts/compare.py --ref    # each run against results/*.mon
#    results/*.mon: monitor lines of the reference runs (macOS arm64, gfortran
#    16.2, MPICH 4.2.3, 13 ranks, ecco_darwin f0293a0d, llc_hires c21cf07). Other compilers or rank
#    counts give round-off differences that grow in time.

# Making the inputs again (not needed to run; reads the llc1080 files from
# the Box Public folder, set BOX_PUBLIC if it is not
# ~/Library/CloudStorage/Box-Box/Public):
python3 $T/scripts/make_grid.py       # grid/tile00?.mitgrid
python3 $T/scripts/make_inputs.py     # inputs/*.bin
python3 $T/scripts/connect.py         # 25 m connectivity on depth_llc90_dug.bin

# Results (2026-12-07), largest difference over the 5 days:
#   Ap6 - A   69f -> 69t                 eta 2e-4 m            (round-off)
#   Ap - Ap6  implicDiv2DFlow 0.6 -> 1   eta max -0.37 m, |v| -0.10 to -0.14 m/s
#   B6 - Ap6  wetdry on, nothing dry     eta 0.004-0.013 m, |u| 0.01 m/s
#   C6 - B6   new bathymetry             eta max -0.84 m, |v| +0.48 m/s
#   C6        21 dry columns at day 5, minimum water column 0.094 m,
#             volume budget error <= 3e-15 of the volume
#   B6s - B6  wdShearDepth 0 -> 2 m      0 (no face shallower than 4 m)
#   C6s - C6  wdShearDepth 0 -> 2 m      eta 4e-5 m, |u| 4e-5 m/s; still 21 dry
#             columns; no centred-shear warning from WETDRY_CHECK
