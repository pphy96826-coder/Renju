from pathlib import Path
import tempfile,zipfile,json,sys,hashlib
from importlib.util import spec_from_file_location,module_from_spec
with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    with zipfile.ZipFile('../../outputs/Renju-v78.zip') as z:
        if z.testzip():raise ValueError('corrupt package')
        z.extractall(d)
    base=folder/'work/v77'
    spec=spec_from_file_location('verify_index',base/'verify_index.py')
    m=module_from_spec(spec);spec.loader.exec_module(m)
    for file in (base/'results').glob('*.json'):
        rec=json.loads(file.read_bytes())
        if rec.get('format')=='seven-v77':
            signing=rec['sha256']
            if not any(hashlib.sha256(p.read_bytes()).hexdigest()==signing for p in (base/'results').glob('*.json.gz')):raise ValueError('artifact mismatch')
            file.with_suffix('.repeat.json').write_bytes(file.read_bytes())
    m.report(base/'results')
