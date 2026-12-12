from collections import defaultdict

def blocks(offset, length, chunk=64 * 1024 * 1024):
    if offset < 0 or length < 0 or chunk <= 0:
        raise ValueError("invalid range")
    while length:
        slot, pos = divmod(offset, chunk)
        n = min(length, chunk - pos)
        yield slot, pos, n
        offset += n
        length -= n

pieces = list(blocks(6, 7, chunk=8))
print("read", pieces)
assert pieces == [(0,6,2), (1,0,5)] and list(blocks(8,0,8)) == []
assert list(blocks(7,1,8)) == [(0,7,1)]

cells = defaultdict(dict)
def put(row, column, ts, value):
    cells[row, column][ts] = value

def snapshot(lo, hi, column, as_of):
    for (row, col), history in sorted(cells.items()):
        if lo <= row < hi and col == column:
            valid = [t for t in history if t <= as_of]
            if valid:
                ts = max(valid)
                yield row, ts, history[ts]

put("alice#20261201","m:views",1000,2)
put("alice#20261201","m:views",2000,3)
put("alice#20261201","m:bytes",2000,450)
put("alice#20261202","m:views",3000,1)
put("bob#20261201","m:views",4000,5)
for cutoff in [1500, 4000]:
    result = list(snapshot("alice#20261201","alice#20261203","m:views",cutoff))
    print("at", cutoff, result)
    assert [x[2] for x in result] == ([2] if cutoff == 1500 else [3,1])
