import drive74, priority74 as policy
import resident74,hunt74,importlib
importlib.reload(policy)
if not hasattr(hunt74,'hints'):importlib.reload(hunt74)
schedule=policy.priority
Hunter=hunt74.Hunter
drive74.rapidbatch=resident74.batch
