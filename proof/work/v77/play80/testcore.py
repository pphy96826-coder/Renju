import zipfile,sys,json,tempfile,pathlib,subprocess
from build import HERE,prepare
def core(source):
 with zipfile.ZipFile(source)as z,tempfile.TemporaryDirectory(dir=HERE)as d:
    data=prepare(z.read,set(z.namelist()));p=pathlib.Path(d)
    (p/'meta.json').write_text(json.dumps(data))
    for j,v in enumerate(data['volumes']):(p/(str(j)+'.gz')).write_bytes(z.read(v['path']))
    (p/'core.js').write_text('global.self=global;\n'+(HERE/'engine.js').read_text()+'\n'+(HERE/'testcore.js').read_text())
    subprocess.run(['node','core.js',*sys.argv[2:]],cwd=p,check=True)
if __name__=='__main__':core(sys.argv[1])
