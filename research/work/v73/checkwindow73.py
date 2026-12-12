"""A/B instrument the Renju four-three shortcut in a private copy of the engine."""
import sys,subprocess,shutil,hashlib
from pathlib import Path
from compare73 import HERE
import trap73,compare73
base=Path('rapfi-rollout').resolve()
dir=HERE.parent/'window'
header=Path('game/wincheck.h')
raw=(base/'rapfi/Rapfi'/header).read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=='9552bf045e97b1ed07dcf3bed9668398cab30fbe6030269dfb315c167a69f128'
if not (dir/'src').exists():shutil.copytree(base/'rapfi/Rapfi',dir/'src')
old='''                if (!isFakeCMove && defendP4 < E_BLOCK4)
                    return mate_in(ply + 5);'''
new='''                if (!isFakeCMove && defendP4 < E_BLOCK4) {
                    if (Rule == Rule::RENJU && self == BLACK && ply == 2 && board.ply()==24) {
                        Pos last = board.getHistoryMove(23);
                        Pos prev = board.getHistoryMove(22);
                        if (prev.x()==4 && prev.y()==8 && last.x()==8 && last.y()==11) {
                            auto f = std::fopen("window.txt","a");
                            if (f) {
                                std::fprintf(f,"ply=%d beta=%d return=%d attack=%d defend=%d\\n",ply,(int)beta,(int)mate_in(ply+5),pos.y()*15+pos.x(),defendMove.y()*15+defendMove.x());
                                std::fclose(f);
                            }
                            if (std::getenv("SKIP_E7_I4")) continue;
                        }
                    }
                    return mate_in(ply + 5);
                }'''
assert raw.count(old)==1
(dir/'src'/header).write_text('#include <cstdlib>\n#include <cstdio>\n'+raw.replace(old,new))
build=dir/'build'
subprocess.run(['cmake','-S',str(dir/'src'),'-B',str(build),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DENABLE_LTO=OFF','-DUSE_SSE=ON','-DUSE_AVX2=ON','-DUSE_AVX512=ON','-DUSE_VNNI=ON','-DUSE_BMI2=ON'],check=True)
subprocess.run(['cmake','--build',str(build),'-j','4'],check=True)
for p in (base/'build').iterdir():
    if p.name=='config.toml' or p.suffix in ['.lz4','.bin']:shutil.copyfile(p,build/p.name)
import os
trap73.EXE=compare73.EXE=build/'pbrain-rapfi'
for skip in [False,True]:
    if skip:os.environ['SKIP_E7_I4']='1'
    else:os.environ.pop('SKIP_E7_I4',None)
    trap73.HERE=dir/('skip' if skip else 'normal')/'src'
    trap73.HERE.parent.mkdir(parents=True,exist_ok=True)
    trap73.test()
    compare73.engine.close()
    trace=build/'window.txt'
    if trace.exists():trace.replace(trap73.HERE.parent/'window.txt')
