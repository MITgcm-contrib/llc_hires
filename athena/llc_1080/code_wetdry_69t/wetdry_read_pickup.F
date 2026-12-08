#include "WETDRY_OPTIONS.h"

C---+----1----+----2----+----3----+----4----+----5----+----6----+----7-|--+----|
CBOP
C !ROUTINE: WETDRY_READ_PICKUP

C !INTERFACE:
      SUBROUTINE WETDRY_READ_PICKUP( myIter, myThid )

C !DESCRIPTION:
C     Read the pkg/wetdry pickup file "pickup_wetdry.{suff}" (see
C     S/R WETDRY_WRITE_PICKUP) to restore the volume-budget scalars.

C !USES:
      IMPLICIT NONE
#include "SIZE.h"
#include "EEPARAMS.h"
#include "PARAMS.h"
#include "WETDRY.h"

C !INPUT PARAMETERS:
C     myIter :: time-step number of the pickup
C     myThid :: thread number
      INTEGER myIter
      INTEGER myThid
CEOP

#ifdef ALLOW_WETDRY
C !LOCAL VARIABLES:
      _RL budget(3)
      _RS dummyRS(1)
      INTEGER ioUnit, iRec
      CHARACTER*(10) suff
      CHARACTER*(MAX_LEN_FNAM) fn, filNam
      CHARACTER*(MAX_LEN_MBUF) msgBuf
      LOGICAL fileExist

      IF ( pickupSuff.EQ.' ' ) THEN
        IF ( rwSuffixType.EQ.0 ) THEN
          WRITE(suff,'(I10.10)') myIter
        ELSE
          CALL RW_GET_SUFFIX( suff, startTime, myIter, myThid )
        ENDIF
      ELSE
        suff = pickupSuff
      ENDIF
C-    always 64 bit (see S/R WETDRY_WRITE_PICKUP)
      ioUnit = 0
      iRec   = 1
      WRITE(fn,'(A,A)') 'pickup_wetdry.', suff
      CALL MDS_READVEC_LOC( fn, precFloat64, ioUnit, 'RL', 3,
     &                      budget, dummyRS, 0, 0, iRec, myThid )

      _BEGIN_MASTER(myThid)
      wdVolAdj = budget(1)
      wdCumIn  = budget(2)
      wdVol0   = budget(3)
      _END_MASTER(myThid)
      _BARRIER

C-    upwind side of each face; pickups written before this file existed
C     keep the side from the pickup velocity (restart not bit-exact)
      WRITE(fn,'(A,A)') 'pickup_wetdryface.', suff
      CALL MDS_CHECK4FILE( fn, '.data', 'WETDRY_READ_PICKUP',
     &                     filNam, fileExist, .TRUE., myThid )
      IF ( fileExist ) THEN
        CALL READ_REC_3D_RL( fn, precFloat64, 1, wdUpW, 1,
     &                       myIter, myThid )
        CALL READ_REC_3D_RL( fn, precFloat64, 1, wdUpS, 2,
     &                       myIter, myThid )
C-      .TRUE.: wdUpW/S are signed like uVel/vVel; across llc faces the
C       halo sign must flip as for the in-step values from uVel/vVel
        CALL EXCH_UV_XY_RL( wdUpW, wdUpS, .TRUE., myThid )
      ELSE
        _BEGIN_MASTER(myThid)
        WRITE(msgBuf,'(3A)') '** WARNING ** WETDRY_READ_PICKUP: no ',
     &   fn(1:25), ': upwind face sides from the pickup velocity'
        CALL PRINT_MESSAGE( msgBuf, errorMessageUnit,
     &                      SQUEEZE_RIGHT, myThid )
        _END_MASTER(myThid)
      ENDIF
C-    relaxed sea-ice load factor (wdLoadDepth); without the file it is
C     reset to its depth ramp (restart not bit-exact)
      IF ( wdLoadDepth.GT.wdCritDepth ) THEN
       WRITE(fn,'(A,A)') 'pickup_wetdryload.', suff
       CALL MDS_CHECK4FILE( fn, '.data', 'WETDRY_READ_PICKUP',
     &                      filNam, fileExist, .TRUE., myThid )
       IF ( fileExist ) THEN
        CALL READ_REC_3D_RL( fn, precFloat64, 1, wdLoadFac, 1,
     &                       myIter, myThid )
        CALL EXCH_XY_RL( wdLoadFac, myThid )
        _BEGIN_MASTER(myThid)
        wdLoadRead = .TRUE.
        _END_MASTER(myThid)
        _BARRIER
       ENDIF
      ENDIF
C-    bed bond (wdIceBondH); without the file it restarts from the
C     current seal condition (restart not bit-exact)
      IF ( wdIceBondH.GT.zeroRL ) THEN
       WRITE(fn,'(A,A)') 'pickup_wetdrybond.', suff
       CALL MDS_CHECK4FILE( fn, '.data', 'WETDRY_READ_PICKUP',
     &                      filNam, fileExist, .TRUE., myThid )
       IF ( fileExist ) THEN
        CALL READ_REC_3D_RL( fn, precFloat64, 1, wdBond, 1,
     &                       myIter, myThid )
        CALL EXCH_XY_RL( wdBond, myThid )
        _BEGIN_MASTER(myThid)
        wdBondRead = .TRUE.
        _END_MASTER(myThid)
        _BARRIER
       ENDIF
      ENDIF
C-    time the head release condition has held (wdBondLag); without the
C     file it restarts from 0
      IF ( wdBondLag.GT.zeroRL ) THEN
       WRITE(fn,'(A,A)') 'pickup_wetdrylift.', suff
       CALL MDS_CHECK4FILE( fn, '.data', 'WETDRY_READ_PICKUP',
     &                      filNam, fileExist, .TRUE., myThid )
       IF ( fileExist ) THEN
        CALL READ_REC_3D_RL( fn, precFloat64, 1, wdLiftT, 1,
     &                       myIter, myThid )
        CALL EXCH_XY_RL( wdLiftT, myThid )
       ENDIF
      ENDIF
#endif /* ALLOW_WETDRY */

      RETURN
      END
