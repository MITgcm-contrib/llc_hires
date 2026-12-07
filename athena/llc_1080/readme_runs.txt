# llc1080 tides + SAL experiments on Athena: runs A, A', B, C
# (plan: item 5, bathymetry; each run has its own WORKDIR so they can coexist)
#
# run  readme                              MITgcm   bathymetry / ice draft         wetdry  WORKDIR
# A    readme_sal.txt                      69f      GEBCO2025_on_LLC1080_v13b.bin  no      /nobackup/$USER/llc_1080
#                                                   BEDMACHINE_on_LLC1080_v13.bin
# A'   readme_sal_69t.txt                  69t      as A                           no      /nobackup/$USER/llc_1080_69t
# B    readme_sal_wetdry_69t.txt           69t      as A                           yes     /nobackup/$USER/llc_1080_wetdry
# C    readme_sal_wetdry_gebco26_69t.txt   69t      GEBCO26onLLC (GEBCO 2026 +     yes     /nobackup/$USER/llc_1080_gebco26
#                                                   Wallcraft + BedMachine, no
#                                                   digging)
#
# What each step changes:
#   A' - A : MITgcm checkpoint69f -> 69t (code_69t, code_sal_69t,
#            code-async_69t are A's changes merged onto 69t). 69t has no
#            pkg/timeave, so kpp_tavefreq was removed from input/data.kpp.
#            SAL reference: A uses sal_refFile='Dan_PhiBot_ref.bin'; A', B, C
#            use sal_refFile=' ' (reference = initial bottom pressure, then
#            PHLSALini.0000000000.data for restarts). The 69f -> 69t change
#            alone is round-off (llc90 test), so A' - A shows the effect of
#            the SAL reference.
#   B - A' : pkg/wetdry (ecco_darwin, f0293a0d or later; code_wetdry_69t,
#            input_wetdry_69t: wdMinDepth=0.05, wdCritDepth=0.10,
#            wdShearDepth=2.0). implicDiv2DFlow stays 0.6.
#   C - B  : new bathymetry and draft, 885 blank tiles (nPx=2235),
#            see the top of its readme.
# All four use implicSurfPress = implicDiv2DFlow = 0.6, ERA5 + JRA55-do
# forcing, ECCO v4r5 1 Jan 2023 initial conditions.
#
# Each readme has three sections: NAS non-Athena, Athena, Athena + asyncio.
# For A', B, C use the plain Athena section (not asyncio): asyncio writes
# 3-D U, V, W, T, S with every sea-level dump. The readmes set a 2-month run
# (endtime 5097600 s, 1 Jan - 1 Mar 2023) in one 120-h job in the long queue
# (input_sal/ and input_gebco26/job_llc1080_sal_athena; fits if llc1080 runs
# faster than 1.27 s per step), pickups at 30 days and at the end, monitor
# hourly, dumpfreq 0, and input/data.diagnostics writes hourly snapshots on
# the hour (global files with .meta): ETAN_hourly, sIceLoad_hourly,
# SAL_hourly; B and C also WDdryC_daily (daily dry fraction of each column,
# input_wetdry_69t/data.diagnostics). Checked on the llc90 test (1 day).
# Tiles 90x54: A, A', B use SIZE.h_90x54x2229 + data.exch2_90x54x2229 and
# mpiexec -np 2229 (input_sal/job*); C uses SIZE.h_90x54x2235 +
# data.exch2_90x54x2235 and -np 2235 (input_gebco26/job*). The asyncio job
# (-np 2560, 10 nodes) fits both.
#
# Blank tiles without a model run:
#   python3 input_gebco26/make_blanklist.py DEPTH.bin DRAFT.bin [sNx sNy]
# (reproduces the 891-tile list of data.exch2_90x54x2229 from v13b).
#
# Laptop test of the same code at llc90 (13 cores, 17 min per 5-day run):
#   llc_hires/llc_90/llc1080_test/readme.txt
# Results there: A' reproduces A to round-off; implicDiv2DFlow 0.6 -> 1
# changes eta max by 0.37 m; wetdry on with nothing dry changes eta by
# about 0.01 m; C runs stably with drying columns, volume budget error ~1e-15.
