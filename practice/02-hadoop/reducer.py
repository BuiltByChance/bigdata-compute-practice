import sys
from itertools import groupby

def split(line):
    user, count, size = line.rstrip("\n").split("\t")
    return user, int(count), int(size)

for key, values in groupby(map(split, sys.stdin), key=lambda row: row[0]):
    visits = size = 0
    for _, n, b in values:
        visits += n
        size += b
    print(f"{key}\t{visits}\t{size}")
