#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh work/v75/kill/build.sh
cd work/v77
if [ "${REPLAY:-fast}" != classic ]; then sh fastverify78/build.sh; fi
replay() {
  if [ "${REPLAY:-fast}" = classic ]; then
    python3 -B verify77.py "results/$1.json.gz" -j "${JOBS:-4}" --strict -o "results/$2.repeat.json"
  else
    python3 -B fastverify78/run.py "results/$1.json.gz" -j "${JOBS:-4}" -o "results/$2.repeat.json"
  fi
}
replay clean77 verified77
replay add77 extra77
replay end77 last77
replay focus77 done77
replay h1177 root77
replay g1177 gdone77
replay live77 live-verified77
replay proof78a audit78a
replay proof78b audit78b
replay proof78c audit78c
replay proof78d audit78d
replay proof78e audit78e
replay proof78job0 audit78job0
replay proof78job1 audit78job1
replay proof78job2 audit78job2
replay proof78job3 audit78job3
replay proof78job4 audit78job4
replay proof78job6 audit78job6
replay proof78job7 audit78job7
replay proof78f10a audit78f10a
replay proof78job8 audit78job8
replay proof78coh001 audit78coh001
replay proof78coh002 audit78coh002
replay proof78coh003 audit78coh003
replay proof78coh004 audit78coh004
replay proof78coh005 audit78coh005
replay proof78coh006 audit78coh006
replay proof78coh008 audit78coh008
replay proof78coh017 audit78coh017
replay proof78coh018 audit78coh018
replay proof78coh031 audit78coh031
replay proof78coh039 audit78coh039
replay proof78coh047 audit78coh047
replay proof78coh073 audit78coh073
python3 -B verify_index.py
cd ../v76
python3 -B verify76.py -j "${JOBS:-4}"
