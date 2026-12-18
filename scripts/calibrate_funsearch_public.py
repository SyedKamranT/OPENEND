"""Replay pinned public FunSearch calibration from data literals only; never run notebook cells."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import numpy as np

PIN = 'ca20ad3bebe330b88c8120a143c53e36876d5fe3'
SOURCE = 'https://github.com/google-deepmind/funsearch/blob/cc53f274237d7ab05c19df939edbc1f9616a7c19/bin_packing/bin_packing.ipynb'

def parse(path):
    raw = path.read_bytes()
    blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    if blob != PIN:
        raise ValueError(f'unexpected notebook blob: {blob}')
    cells = json.loads(raw)['cells']
    datasets = {}
    for cell in cells:
        for line in cell['source']:
            m = re.fullmatch(r"datasets\['(OR3|Weibull 5k)'\] = (\{.*\})\s*", line)
            if m:
                datasets[m[1]] = ast.literal_eval(m[2])
    if tuple(datasets) != ('OR3', 'Weibull 5k') or list(map(len, datasets.values())) != [20, 5]:
        raise ValueError('unexpected dataset names or lengths')
    return datasets

def priorities(suite, arm, room, item):
    gap = room - item
    if arm == 'best_fit':
        return -gap
    if suite == 'OR3':
        # First matching threshold; multiply published decimal scores by 100.
        return np.select([gap <= g for g in (2, 3, 5, 7, 9, 12, 15, 21)],
                         [400, 300, 200, 100, 90, 95, 97, 98], default=99)
    cap = room.max()
    base = (room - cap)**2 / item + room**2 / (item**2)
    base += room**2 / item**3
    base[room > item] *= -1
    return np.diff(base, prepend=0.0)

def replay(suite, arm, capacity, items):
    remaining = np.full(len(items), capacity, dtype=np.int64)
    packed = [[] for _ in items]
    early = 0
    for item in items:
        if type(item) is not int or not 1 <= item <= capacity:
            raise ValueError('invalid item')
        existing = np.flatnonzero((remaining >= item) & (remaining < capacity))
        if arm == 'native':
            eligible = np.flatnonzero(remaining >= item)
        elif existing.size:
            eligible = existing
        else:
            eligible = np.flatnonzero(remaining == capacity)[:1]
        chosen = int(eligible[np.argmax(priorities(suite, arm, remaining[eligible], item))])
        opened_early = remaining[chosen] == capacity and existing.size > 0
        if arm != 'native' and opened_early:
            raise ValueError('restricted action violation')
        early += int(opened_early)
        remaining[chosen] -= item
        packed[chosen].append(item)
    if (Counter(items) != Counter(j for b in packed for j in b)
            or any(sum(b) != capacity - r or r < 0 for b, r in zip(packed, remaining))):
        raise ValueError('packing invariants violated')
    return {'bins': int(np.count_nonzero(remaining < capacity)), 'early_opens': early}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    args = parser.parse_args()
    arms = ('best_fit', 'native', 'restricted')
    report = {}
    for suite, cases in parse(args.notebook).items():
        rows = {}
        for name, row in cases.items():
            items = row['items']
            expected_count, expected_capacity = (500, 150) if suite == 'OR3' else (5000, 100)
            if row['num_items'] != len(items) or len(items) != expected_count or row['capacity'] != expected_capacity:
                raise ValueError(f'unexpected case dimensions: {name}')
            rows[name] = {a: replay(suite, a, row['capacity'], items) for a in arms}
        report[suite] = {'rows': rows,
                         'totals': {a: {k: sum(row[a][k] for row in rows.values())
                                        for k in ('bins', 'early_opens')} for a in arms}}
    print(json.dumps({'source': SOURCE, 'notebook_git_blob': PIN,
                      'notebook_sha256': hashlib.sha256(args.notebook.read_bytes()).hexdigest(),
                      'numpy': np.__version__, 'results': report}, indent=2))

if __name__ == '__main__':
    main()
