def partial(partition):
    groups = {}
    for user, status, size in partition:
        if status == 200:
            total, count = groups.get(user, (0, 0))
            groups[user] = total + size, count + 1
    return groups


def combine(left, right):
    result = left.copy()
    for user, (size, n) in right.items():
        total, count = result.get(user, (0, 0))
        result[user] = total + size, count + n
    return result


def finish(stats):
    return {user: total/count for user, (total, count) in stats.items()}
