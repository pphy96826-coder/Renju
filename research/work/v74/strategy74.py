import drive74,priority74 as policy
import elastic74
import resident74,hunt74,importlib,pressure74,sweep74
importlib.reload(policy)
if not getattr(elastic74,'elastic_siblings',False):
    elastic74._runtime={k:getattr(elastic74,k) for k in ('ext','batchplan','tail','merged','warm','ahead','partial') if hasattr(elastic74,k)}
    importlib.reload(elastic74)
    elastic74.elastic_siblings=True
import commit74
if not getattr(commit74,"checked_markers",False):
    importlib.reload(commit74)
    commit74.checked_markers=True
commit74.install()
import project74
if not getattr(project74,'batched_referee',False):
    import align74
    importlib.reload(align74)
    drive74.signed=align74.serial
    importlib.reload(project74);project74.batched_referee=True
import longfeed74
import split74
if not getattr(split74,'unbounded_names',False):
    state=split74.LAST,split74.loaded,split74.running
    importlib.reload(split74)
    split74.LAST,split74.loaded,split74.running=state
    split74.unbounded_names=True
if not getattr(longfeed74,'even_only',False):
    data=(longfeed74.reviewed,longfeed74.prior,longfeed74.rating,longfeed74.hints,longfeed74.last)
    importlib.reload(longfeed74)
    longfeed74.reviewed,longfeed74.prior,longfeed74.rating,longfeed74.hints,longfeed74.last=data
    longfeed74.even_only=True
def schedule(*args):
    import cProfile,pstats
    log=policy.D74/'plan.profile'
    if not log.exists() or (policy.D74/'reprofile').exists():
        (policy.D74/'reprofile').unlink(missing_ok=True)
        profiler=cProfile.Profile()
        tasks=profiler.runcall(policy.priority,*args)
        with log.open('w') as output:
            stats=pstats.Stats(profiler,stream=output)
            stats.sort_stats('cumulative').print_stats(50)
            stats.sort_stats('tottime').print_stats(35)
        jobs=tasks
    else:jobs=policy.priority(*args)
    if not jobs:
        from standby74 import park
        while not jobs and park(args):
            jobs=policy.priority(*args)
    if jobs:
        try:
            import lens74
            lens74.report(args[0],args[2],args[3],args[-1])
        except Exception as error:print('LENS_SKIPPED',str(error)[:140],flush=True)
    if args[-1]==350 and jobs and not getattr(drive74,'continuous',False):
        from continue74 import run_until_complete
        return run_until_complete(args,jobs)
    return jobs
import reuse74
if not getattr(resident74,'using_reuse',False):
    resident74.using_reuse=True
Hunter=reuse74.Reuse
drive74.rapidbatch=elastic74.batch
