# Settings for the llc1080_test scripts. Override any of them in the environment.
#   LLC90_WORK : work folder (MITgcm trees, builds, runs, grid/ and inputs/ from Box)
#   MPI_HOME   : MPI installation with bin/mpif90, bin/mpicc, bin/mpiexec, include/
#   SPICE_DIR  : folder with libspice.a and kernels/ (made by build_spice.sh)
#   NPROC      : MPI ranks (must match nPx in code/SIZE.h)
TEST=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)        # llc_hires/llc_90/llc1080_test
HIRES=$(cd "$TEST/../.." && pwd)                              # llc_hires
ATH=$HIRES/athena/llc_1080                                    # Athena llc1080 code_* folders
W=${LLC90_WORK:-$HOME/llc90_test}
SPICE_DIR=${SPICE_DIR:-$W/spice}
NPROC=${NPROC:-13}
if [ -n "$MPI_HOME" ]; then MPIEXEC=$MPI_HOME/bin/mpiexec; else MPIEXEC=mpiexec; fi
export SPICE_DIR MPI_HOME
