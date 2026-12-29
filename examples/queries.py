"""Independent integer decode and operation schedule for a packed 4T2R image."""

from fixture import cell_index


def bit_at(image, row, group, lane):
    return (image[4 * row + group] >> lane) & 1


def evaluate(image, d, pair):
    if d not in (4, 5, 6) or len(image) != 16 * d or not 0 <= pair < 1024:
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
