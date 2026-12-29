"""Independent integer decode and operation schedule for a packed 4T2R image."""

from fixture import cell_index

TREES = {
    4: {7: (6, 8), 6: (3, 0), 3: (1, 5), 1: (0, 2), 2: (0, 0), 5: (4, 0), 4: (0, 0), 8: (0, 0)},
    5: {
        8: (7, 9),
        7: (3, 0),
        3: (1, 5),
        1: (0, 2),
        2: (0, 0),
        5: (4, 6),
        4: (0, 0),
        6: (0, 0),
        9: (0, 10),
        10: (0, 0),
    },
    6: {
        9: (8, 10),
        8: (4, 0),
        4: (2, 6),
        2: (1, 3),
        1: (0, 0),
        3: (0, 0),
        6: (5, 7),
        5: (0, 0),
        7: (0, 0),
        10: (0, 11),
        11: (0, 12),
        12: (0, 0),
    },
    7: {
        11: (7, 12),
        7: (3, 10),
        3: (1, 5),
        1: (0, 2),
        2: (0, 0),
        5: (4, 6),
        4: (0, 0),
        6: (0, 0),
        10: (9, 0),
        9: (8, 0),
        8: (0, 0),
        12: (0, 13),
        13: (0, 14),
        14: (0, 0),
    },
    8: {
        12: (8, 13),
        8: (4, 11),
        4: (2, 6),
        2: (1, 3),
        1: (0, 0),
        3: (0, 0),
        6: (5, 7),
        5: (0, 0),
        7: (0, 0),
        11: (10, 0),
        10: (9, 0),
        9: (0, 0),
        13: (0, 14),
        14: (0, 15),
        15: (0, 16),
        16: (0, 0),
    },
}


def bit_at(image, row, group, lane):
    return (image[4 * row + group] >> lane) & 1


def tree_schedule(scores, d):
    """Scan groups in order. A failed comparison must examine every group."""
    if d not in TREES or len(scores) != 32 or any(x < 0 or x > 2 * d for x in scores):
        raise ValueError("Invalid integral scores or width")
    cursor = {4: 7, 5: 8, 6: 9, 7: 11, 8: 12}[d]
    probes = []
    winner = 0
    for _ in range(5):
        for group in range(4):
            sample = sum(
                (s >= cursor) << lane for lane, s in enumerate(scores[8 * group : 8 * group + 8])
            )
            probes.append((group, cursor, sample))
            if sample:
                winner = 8 * group + (sample & -sample).bit_length() - 1
                break
        cursor = TREES[d][cursor][int(bool(sample))]
        if cursor == 0:
            if winner != scores.index(max(scores)):
                raise ValueError("Tree winner disagrees with the integer reference")
            return probes
    raise ValueError("Unterminated threshold search")


def evaluate(image, d, pair, tree=False):
    if d not in (4, 5, 6, 7, 8) or len(image) != 16 * d or not 0 <= pair < 1024:
        raise ValueError("Invalid packed image or input pair")
    feature = []
    embedding_reads = []
    for table, symbol in enumerate(divmod(pair, 32)):
        for i in range(d):
            cell = cell_index(d, symbol, table, i)
            feature.append(bit_at(image, *cell))
            addr = 4 * cell[0] + cell[1]
            if addr not in embedding_reads:
                embedding_reads.append(addr)
    scores = [
        sum(bit_at(image, 2 * d + j, k // 8, k % 8) == bit for j, bit in enumerate(feature))
        for k in range(32)
    ]
    winner = scores.index(max(scores))
    if tree:
        visits = tree_schedule(scores, d)
        best = max([level for _, level, hit in visits if hit] or [0])
        probes = visits
    else:
        probes = []
        best = 0
        mask = 1 << ((2 * d).bit_length() - 1)
        while mask:
            level = best | mask
            for group in range(4):
                sample = sum(
                    (s >= min(2 * d, level)) << lane
                    for lane, s in enumerate(scores[8 * group : 8 * group + 8])
                )
                probes.append((group, min(level, 2 * d), sample))
                if level > 2 * d:
                    break
                if sample:
                    best = level
                    break
            if best == 2 * d:
                break
            mask >>= 1
    if best != max(scores):
        raise ValueError("Search failed to reach the integer maximum")
    return dict(
        prediction=winner,
        scores=scores,
        reads=embedding_reads,
        probes=probes,
        cycles=1 + 2 * (len(probes) + len(embedding_reads)),
    )


def demonstration(image, d):
    """Pick a projection bit whose change changes the next output for the same input."""
    for pair in range(1024):
        before = evaluate(image, d, pair)
        winner = before["prediction"]
        for j in range(2 * d):
            address = 4 * (2 * d + j) + winner // 8
            changed = bytearray(image)
            changed[address] ^= 1 << (winner % 8)
            after = evaluate(changed, d, pair)
            if after["prediction"] != winner:
                return dict(
                    pair=pair,
                    address=address,
                    bit=winner % 8,
                    before=winner,
                    after=after["prediction"],
                    original=image[address],
                    changed=changed[address],
                )
    raise ValueError("No single projection-bit output change found")


def embedding_change(image, d):
    """Find an input-table edit, along with the logical byte sharing its selectors."""
    for pair in range(1024):
        before = evaluate(image, d, pair, tree=True)
        for address in before["reads"]:
            for bit in range(8):
                changed = bytearray(image)
                changed[address] ^= 1 << bit
                after = evaluate(changed, d, pair, tree=True)
                if before["prediction"] != after["prediction"]:
                    return dict(
                        pair=pair,
                        address=address,
                        neighbour=address ^ 4,
                        bit=bit,
                        before=before["prediction"],
                        after=after["prediction"],
                        original=image[address],
                        changed=changed[address],
                    )
    raise ValueError("No single input-bit output change found")
