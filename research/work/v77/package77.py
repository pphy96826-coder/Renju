from distribute import *
def pack():
    root=HERE.parent
    files=['v73/'+v for v in ('rules.c','rules.h','forbidden.c','mate10.cpp')]+['v75/kill/'+v for v in ('search.cpp','replay.cpp','api.py','__init__.py','build.sh')]+['v75/pins.json','math_proof/reference.py','v77/checklocks/__init__.py','v77/verify77.py','v77/agenda.py','v77/replay_order.py','v77/test_agenda.py','v77/verify_index.py']
    data=['bench-s2.json','bench-s4.json','trace-s2.json.gz','trace-s4.json.gz']
    for cert,check in PAIRS:data+=[cert+'.json.gz',check+'.json']
    files+=['v77/results/'+v for v in data]
    with zipfile.ZipFile(PUB/'Renju-v77.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for f in files:z.write(root/f,'work/'+f)
        for f in ['Map-v77.html','Groups-v77.csv','Queue-v77.csv','Lines-v77.csv','Renju-v77.md']:z.write(PUB/f,f)
        z.writestr('verify.sh','#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nsh work/v75/kill/build.sh\ncd work/v77\n'+''.join(f'python3 -B verify77.py results/{c}.json.gz -j "${{JOBS:-4}}" --strict -o results/{r}.repeat.json\n'for c,r in PAIRS)+'python3 -B verify_index.py\npython3 -B replay_order.py\n')
        z.writestr('README.txt','请先阅读 Renju-v77.md。打开 Map-v77.html 可离线查看各白四路线。\n在 macOS 或 Linux 上用 Python 3.10 以上版本、C 和 C++17 编译器运行 sh verify.sh 。\n仅重放排序实验可运行 python3 work/v77/replay_order.py 。\n每份分卷独立覆盖互不重复的白四路线，复验文件的 depths 字段按棋序十六进制索引。\n')
if __name__=='__main__':pack()
