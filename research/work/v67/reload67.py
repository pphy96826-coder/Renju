"""Require the sealed candidate, then replay the complete transition with a new process."""
from publish67 import *
def run():
    for i in range(200):
        guard()
        if (D67/'sealed-result.json').is_file():break
        if 'Traceback' in (D67/'publish67.log').read_text():raise RuntimeError('publication failed')
        time.sleep(1)
    else:raise RuntimeError('no release')
    activate()
if __name__=='__main__':run()
