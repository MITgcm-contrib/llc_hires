# ========
# LLC1080 tides+sal+wetdry (run B) on NAS non-Athena
# ========

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_wetdry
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
cp $MOD/code_69t/SIZE.h_90x54x2229 SIZE.h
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
ln -sf /nobackup/kzhang/llc1080/run_template/*_on_LLC1080_v13* .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
# SAL reference bottom pressure: with sal_refFile=' ' pkg/sal takes it from
# the first time step (sal_apply.F, iniRef), as in runs A', B and C
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2229 data.exch2

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal

# ========
# LLC1080 tides+sal+wetdry (run B) on NAS Athena
# ========

ssh athfe01
source /opt/cray/pe/modules/3.2.11.7/init/bash
module switch PrgEnv-cray PrgEnv-intel
module use /u/ojahn/software/modulefiles
module load jahn/shtns/3.7.5_intel-2023.2.1

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_wetdry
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
cp $MOD/code_69t/SIZE.h_90x54x2229 SIZE.h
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
ln -sf /nobackup/kzhang/llc1080/run_template/*_on_LLC1080_v13* .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
# SAL reference bottom pressure: with sal_refFile=' ' pkg/sal takes it from
# the first time step (sal_apply.F, iniRef), as in runs A', B and C
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2229 data.exch2

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal_athena


# ========
# LLC1080 tides+sal+wetdry (run B)+async on NAS Athena
# ========

ssh athfe01
source /opt/cray/pe/modules/3.2.11.7/init/bash
module switch PrgEnv-cray PrgEnv-intel
module use /u/ojahn/software/modulefiles
module load jahn/shtns/3.7.5_intel-2023.2.1

# 1
# download MITgcm checkpoint69t and MITgcm-contrib/llc_hires
WORKDIR=/nobackup/$USER/llc_1080_wetdry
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
cp $MOD/code-async_69t/SIZE.h_90x54x2229 SIZE.h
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
ln -sf /nobackup/kzhang/llc1080/run_template/*_on_LLC1080_v13* .
ln -sf /nobackup/dmenemen/tarballs/llc_1080/run_template/tile00* .
ln -sf /nobackup/hzhang1/forcing/era5 .
ln -sf /nobackup/hzhang1/pub/llc1080/*.bin .
ln -sf /nobackup/ojahn/forcing/sal/llc1080/*.bin .
ln -sf /nobackup/dmenemen/forcing/SPICE/kernels .
cp $MOD/input/* .
cp $MOD/input_sal/* .
cp $MOD/input_wetdry_69t/* .
# SAL reference bottom pressure: with sal_refFile=' ' pkg/sal takes it from
# the first time step (sal_apply.F, iniRef), as in runs A', B and C
sed -i "s/^ *sal_refFile *=.*/ sal_refFile= ' ',/" data.sal
# RESTARTS: the first job writes this reference as PHLSALini.0000000000.data;
# before every later job set it, or pkg/sal takes a new reference from the
# restart state:
#   sed -i "s/^ *sal_refFile *=.*/ sal_refFile= 'PHLSALini.0000000000.data',/" data.sal
# needs ecco_darwin 2ac59f93 or later (implicDiv2DFlow=0.6, wdShearDepth,
# sea-ice free slip at wetdry-closed faces with SEAICE_no_slip)
cp data.exch2_90x54x2229 data.exch2
cp data_asyncio data

# 2-month run (1 Jan - 1 Mar 2023), one 120-h job (long queue), pickups at
# 30 days and at the end, monitor hourly,
# no write_state dumps (3-D); hourly ETAN, sIceLoad, SAL from data.diagnostics
sed -i -e "s/^ endtime=.*/ endtime= 5097600.,/" \
       -e "s/^ dumpfreq =.*/ dumpfreq = 0.,\n pChkptFreq = 2592000.,/" \
       -e "s/^ monitorFreq =.*/ monitorFreq = 3600.,/" data

qsub job_llc1080_sal_async_athena
