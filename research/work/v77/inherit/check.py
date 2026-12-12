"""Audit the open seven-parent partition without assuming any uncovered reply."""
import argparse
from collections import Counter
import json
from time import monotonic
from . import ALL, Inherit, mask, need, replay


def check(replay_all=False):
    started = monotonic()
    src = Inherit(verify=replay_all)
    counts = Counter()
    parents = holes = tested = 0
    roots = {'H9', 'G9', 'H10', 'G10', 'F10', 'G11', 'H11'}
    from reach import cells
    for key, gap in src.frontier.items():
        p = src.f.parents[key]
        if not gap or cells(p[1]) not in roots:
            continue
        covered = 0
        for w, t, origin in src.records(p):
            need(not covered >> w & 1, 'duplicate white edge')
            covered |= 1 << w
            if type(t) is not int:
                if replay_all:
                    tested += 1
                elif not counts[origin]:
                    replay(p+bytes([w]), t)
                    tested += 1
            counts[origin] += 1
        need(covered == ALL & ~(mask(p) | gap), 'coverage mismatch')
        parents += 1
        holes += gap.bit_count()
    need((parents, holes, sum(counts.values())) == (941, 30077, 171251), 'scope drift')
    return dict(parents=parents, missing=holes, exported=sum(counts.values()), by_source=counts,
                tactical_replays=tested, replay_all=replay_all, seconds=round(monotonic()-started, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay-all', action='store_true')
    print(json.dumps(check(parser.parse_args().replay_all), sort_keys=True))
