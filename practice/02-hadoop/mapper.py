import sys

for line in sys.stdin:
    user, status, size = line.rstrip("\n").split("\t")
    if status == "200":
        print(f"{user}\t1\t{int(size)}")
