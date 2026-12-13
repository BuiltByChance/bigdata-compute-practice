def partial(partition):
    groups = {}
    for user, status, size in partition:
        if status == 200:
            groups.setdefault(user, []).append(size)
    return {k: sum(v)/len(v) for k, v in groups.items()}


def combine(left, right):
    result = left.copy()
    for key, value in right.items():
        result[key] = (result[key] + value)/2 if key in result else value
    return result


def finish(stats):
    return stats
