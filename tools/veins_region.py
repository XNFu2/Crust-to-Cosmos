"""Read-only Anvil ore inventory. Requires nbtlib and numpy. Run after save-all flush or exit."""
import argparse
from collections import Counter
import gzip
from io import BytesIO
from pathlib import Path
import re
import struct
import zlib

import nbtlib
import numpy as np

from veins import VEINS

TARGETS = {block for *_, mix in VEINS.values() for rows in mix.values() for block in rows}


def chunks(path):
    with path.open('rb') as f:
        header = f.read(4096)
        for (slot,) in struct.iter_unpack('>I', header):
            if not slot:
                continue
            f.seek((slot >> 8) * 4096)
            length, kind = struct.unpack('>IB', f.read(5))
            if not 1 < length <= (slot & 255) * 4096 - 4 or kind not in (1, 2, 3):
                raise ValueError(f'{path}: truncated, external, or unsupported compression {kind}')
            raw = f.read(length - 1)
            if kind == 1:
                raw = gzip.decompress(raw)
            elif kind == 2:
                raw = zlib.decompress(raw)
            chunk = nbtlib.File.parse(BytesIO(raw))
            if chunk['Status'] in ('minecraft:full', 'full'):
                yield chunk


def unpack(states):
    bits = max(4, (len(states['palette']) - 1).bit_length())
    if len(states['palette']) == 1:
        return np.zeros(4096, dtype=np.uint64)
    longs = np.asarray(states['data'], dtype=np.int64).astype(np.uint64)
    shifts = np.arange(64 // bits, dtype=np.uint64) * bits
    result = ((longs[:, None] >> shifts) & ((1 << bits) - 1)).reshape(-1)[:4096]
    assert result.size == 4096 and result.max() < len(states['palette'])
    return result


def classify(name):
    ig = re.match(r'immersivegeology:.*?_(poor|normal|rich)_ore_block_([^_]+)_', name)
    if ig:
        return 'IG/' + ig[2]
    if name in TARGETS:
        return name
    if re.search(r'(_ore($|_)|:ore_|:raw_.*_block$|:salt_block$)', name):
        return 'other/' + name


def main():
    p = argparse.ArgumentParser()
    p.add_argument('region', type=Path)
    args = p.parse_args()
    blocks, touched, bounds, sample = Counter(), Counter(), {}, {}
    count = 0
    for path in sorted(args.region.glob('r.*.*.mca')):
        for chunk in chunks(path):
            count += 1
            seen = set()
            for section in chunk['sections']:
                states = section.get('block_states')
                if not states:
                    continue
                values = None
                for pos, state in enumerate(states['palette']):
                    key = classify(str(state['Name']))
                    if not key:
                        continue
                    if values is None:
                        values = unpack(states)
                    hits = np.flatnonzero(values == pos)
                    if not hits.size:
                        continue
                    blocks[key] += int(hits.size)
                    seen.add(key)
                    y = int(section['Y']) * 16
                    slot = int(hits[0])
                    lo, hi = bounds.get(key, (10000, -10000))
                    bounds[key] = (min(lo, y + slot // 256), max(hi, y + int(hits[-1]) // 256))
                    sample.setdefault(key, (int(chunk['xPos']) * 16 + slot % 16, y + slot // 256,
                                            int(chunk['zPos']) * 16 + slot // 16 % 16))
            touched.update(seen)
    if not count:
        raise SystemExit('No full Anvil chunks found.')
    print('Full chunks:', count)
    print('material,blocks,chunks,min_y,max_y,sample_x,sample_y,sample_z')
    for key in sorted(blocks):
        print(key, blocks[key], touched[key], *bounds[key], *sample[key], sep=',')


if __name__ == '__main__':
    main()
