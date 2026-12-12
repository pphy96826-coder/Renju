import drive74, priority74 as policy
import resident74,hunt74,importlib
importlib.reload(policy)
if not (policy.D74/'use_reference').exists():
    resident74.close()
    importlib.reload(hunt74)
    (policy.D74/'use_reference').write_text('1')
schedule=policy.priority
Hunter=hunt74.Hunter
drive74.rapidbatch=resident74.batch
