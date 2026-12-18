# Run C: run B (tides + SAL + pkg/wetdry, checkpoint69t) with the new
# bathymetry and ice-shelf draft from GEBCO 2026 + Wallcraft false-island
# fixes + BedMachine Antarctica v4.1 / Greenland v7, no minimum depth and no
# digging (Box trillium/GEBCO/GEBCO26onLLC, README.txt there).
# Differences from run B (readme_sal_wetdry_69t.txt):
#   - bathyFile, SHELFICEtopoFile: depth/draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin
#   - 885 blank tiles of 90x54: SIZE.h_90x54x2235, data.exch2_90x54x2235,
#     mpiexec -np 2235 (input_gebco26/job*); made with
#     input_gebco26/make_blanklist.py DEPTH DRAFT
#   - initial conditions: start C from the 1jan23 files named in input/data
#     and input/data.seaice (T, S, sea ice; U, V, Eta at rest), NOT from the
#     Theta/Salt/U/V/Eta/SI*.0000000200.data files that runs A, A' and B
#     use: those are masked to the v13b bathymetry and have T = S = 0 in
#     cells wet only in the new bathymetry (run C stopped at step 3).
#     The 1jan23 T and S have values in all 1,160,035,855 wet cells of the
#     new bathymetry (checked on all 173 levels). C is a stability and
#     timing test, so it need not start from the same state as A, A', B.
#   - SEAICE_CAP_ICELOAD off (#undef in a local SEAICE_OPTIONS.h in the
#     build folder): the full ice + snow load is passed to the ocean. With
#     the 1jan23 sea ice the 5 m cap would act in 5203 cells (median excess
#     0.5 m, max 2.1 m); llc90 test without the cap stable for 5 days.
#   - JRA55-do runoff in the 1748 cells that are dry only in the new
#     bathymetry is not applied (MITgcm masks it)
# Before step 3: copy the two llc1080 files from Box to $BATHY on /nobackup.

# ========
# LLC1080 tides+sal+wetdry (run C, GEBCO26onLLC bathymetry) on NAS non-Athena
# ========

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_gebco26
# GEBCO26onLLC llc1080 files (Box trillium/GEBCO/GEBCO26onLLC):
BATHY=/nobackup/hzhang1/llc_1080/GEBCO26onLLC
mkdir $WORKDIR
cd $WORKDIR
git clone https://github.com/MITgcm/MITgcm
git clone https://github.com/MITgcm-contrib/llc_hires
git clone https://github.com/MITgcm-contrib/ecco_darwin
cd $WORKDIR/MITgcm
git checkout checkpoint69t
cd $WORKDIR/MITgcm/pkg
ln -s ../../llc_hires/llc_90/tides_exps/pkg_tides tides
ln -s ../../llc_hires/llc_90/tides_exps/pkg_sal   sal
ln -s ../../ecco_darwin/pkg/wetdry/src wetdry
cd ..
mkdir build run

# 2
# build llc_1080 model configuration
module purge
module load comp-intel mpi-hpe hdf4 hdf5/1.8.18_mpt netcdf/4.4.1.1_mpt

cd $WORKDIR/MITgcm/build
MOD='../../llc_hires/athena/llc_1080'
cp $MOD/code_69t/SIZE.h_90x54x2235 SIZE.h
# no sea-ice load cap for run C (local copy overrides code_69t)
sed "s/^#define SEAICE_CAP_ICELOAD/#undef SEAICE_CAP_ICELOAD/" \
 $MOD/code_69t/SEAICE_OPTIONS.h > SEAICE_OPTIONS.h
../tools/genmake2 -mpi -mods "$MOD/code_wetdry_69t $MOD/code_sal_69t $MOD/code_69t" \
 -of $MOD/code_sal_69t/linux_amd64_ifort+mpi_ice_nas
make depend
make -j

# 3
# run llc_1080 model configuration
cd $WORKDIR/MITgcm/run
ln -sf ../build/mitgcmuv .
ln -sf /nobackup/kzhang/llc1080/run_template/*1jan23* .
ln -sf /nobackup/kzhang/llc1080/run_template/jra55* .
ln -sf $BATHY/depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf $BATHY/draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
cp $MOD/input_gebco26/job* .
sed -i "s/^ bathyFile *=.*/ bathyFile      ='depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data data_asyncio
sed -i "s/^ SHELFICEtopoFile *=.*/ SHELFICEtopoFile   = 'draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data.shelfice
# SAL reference bottom pressure (same as runs A' and B): Dan_PhiBot_ref.bin
# has the v13b land mask; with sal_refFile=' ' pkg/sal takes the reference from the first
# time step instead (sal_apply.F, iniRef)
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2235 data.exch2

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal

# ========
# LLC1080 tides+sal+wetdry (run C, GEBCO26onLLC bathymetry) on NAS Athena
# ========

ssh athfe01
source /opt/cray/pe/modules/3.2.11.7/init/bash
module switch PrgEnv-cray PrgEnv-intel
module use /u/ojahn/software/modulefiles
module load jahn/shtns/3.7.5_intel-2023.2.1

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_gebco26
# GEBCO26onLLC llc1080 files (Box trillium/GEBCO/GEBCO26onLLC):
BATHY=/nobackup/hzhang1/llc_1080/GEBCO26onLLC
mkdir $WORKDIR
cd $WORKDIR
git clone https://github.com/MITgcm/MITgcm
git clone https://github.com/MITgcm-contrib/llc_hires
git clone https://github.com/MITgcm-contrib/ecco_darwin
cd $WORKDIR/MITgcm
git checkout checkpoint69t
cd $WORKDIR/MITgcm/pkg
ln -s ../../llc_hires/llc_90/tides_exps/pkg_tides tides
ln -s ../../llc_hires/llc_90/tides_exps/pkg_sal   sal
ln -s ../../ecco_darwin/pkg/wetdry/src wetdry
cd ..
mkdir build run

# 2
# build llc_1080 model configuration
cd $WORKDIR/MITgcm/build
MOD='../../llc_hires/athena/llc_1080'
cp $MOD/code_69t/SIZE.h_90x54x2235 SIZE.h
# no sea-ice load cap for run C (local copy overrides code_69t)
sed "s/^#define SEAICE_CAP_ICELOAD/#undef SEAICE_CAP_ICELOAD/" \
 $MOD/code_69t/SEAICE_OPTIONS.h > SEAICE_OPTIONS.h
../tools/genmake2 -mpi -mods "$MOD/code_wetdry_69t $MOD/code_sal_69t $MOD/code_69t" \
 -of $MOD/code_sal_69t/linux_amd64_ifort+mpi_cray_nas_shtns
make depend
make -j

# 3
# run llc_1080 model configuration
cd $WORKDIR/MITgcm/run
ln -sf ../build/mitgcmuv .
ln -sf /nobackup/kzhang/llc1080/run_template/*1jan23* .
ln -sf /nobackup/kzhang/llc1080/run_template/jra55* .
ln -sf $BATHY/depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf $BATHY/draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
cp $MOD/input_gebco26/job* .
sed -i "s/^ bathyFile *=.*/ bathyFile      ='depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data data_asyncio
sed -i "s/^ SHELFICEtopoFile *=.*/ SHELFICEtopoFile   = 'draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data.shelfice
# SAL reference bottom pressure (same as runs A' and B): Dan_PhiBot_ref.bin
# has the v13b land mask; with sal_refFile=' ' pkg/sal takes the reference from the first
# time step instead (sal_apply.F, iniRef)
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2235 data.exch2

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal_athena


# ========
# LLC1080 tides+sal+wetdry (run C, GEBCO26onLLC bathymetry)+async on NAS Athena
# ========

ssh athfe01
source /opt/cray/pe/modules/3.2.11.7/init/bash
module switch PrgEnv-cray PrgEnv-intel
module use /u/ojahn/software/modulefiles
module load jahn/shtns/3.7.5_intel-2023.2.1

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_gebco26
# GEBCO26onLLC llc1080 files (Box trillium/GEBCO/GEBCO26onLLC):
BATHY=/nobackup/hzhang1/llc_1080/GEBCO26onLLC
mkdir $WORKDIR
cd $WORKDIR
git clone https://github.com/MITgcm/MITgcm
git clone https://github.com/MITgcm-contrib/llc_hires
git clone https://github.com/MITgcm-contrib/ecco_darwin
cd $WORKDIR/MITgcm
git checkout checkpoint69t
cd $WORKDIR/MITgcm/pkg
ln -s ../../llc_hires/llc_90/tides_exps/pkg_tides tides
ln -s ../../llc_hires/llc_90/tides_exps/pkg_sal   sal
ln -s ../../ecco_darwin/pkg/wetdry/src wetdry
cd ..
mkdir build run

# 2
# build llc_1080 model configuration
cd $WORKDIR/MITgcm/build
MOD='../../llc_hires/athena/llc_1080'
cp $MOD/code-async_69t/SIZE.h_90x54x2235 SIZE.h
# no sea-ice load cap for run C (local copy overrides code_69t)
sed "s/^#define SEAICE_CAP_ICELOAD/#undef SEAICE_CAP_ICELOAD/" \
 $MOD/code_69t/SEAICE_OPTIONS.h > SEAICE_OPTIONS.h
../tools/genmake2 -mpi -mods "$MOD/code_wetdry_69t $MOD/code_sal_69t $MOD/code-async_69t $MOD/code_69t" \
 -of $MOD/code_sal_69t/linux_amd64_ifort+mpi_cray_nas_shtns_asyncio
make depend
make -j

# 3
# run llc_1080 model configuration
cd $WORKDIR/MITgcm/run
ln -sf ../build/mitgcmuv .
ln -sf /nobackup/kzhang/llc1080/run_template/*1jan23* .
ln -sf /nobackup/kzhang/llc1080/run_template/jra55* .
ln -sf $BATHY/depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf $BATHY/draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
cp $MOD/input_gebco26/job* .
sed -i "s/^ bathyFile *=.*/ bathyFile      ='depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data data_asyncio
sed -i "s/^ SHELFICEtopoFile *=.*/ SHELFICEtopoFile   = 'draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin',/" data.shelfice
# SAL reference bottom pressure (same as runs A' and B): Dan_PhiBot_ref.bin
# has the v13b land mask; with sal_refFile=' ' pkg/sal takes the reference from the first
# time step instead (sal_apply.F, iniRef)
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2235 data.exch2
cp data_asyncio data
# The default eedata writes uncompressed asyncio output (no mask needed).
# Do not use eedata_asyncio for this run: its asyncio_maskDir
# (bitmask.1080x173) was made for the v13b land mask; compressed output
# needs a bitmask for this bathymetry (ask Bron Nelson).

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal_async_athena
