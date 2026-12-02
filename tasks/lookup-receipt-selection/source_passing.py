def lookup_row(keys, target, approximate):
    if not keys:
        return None
    if not approximate:
        for index, key in enumerate(keys):
            if key == target:
                return index
        return None
    best = None
    for index, key in enumerate(keys):
        if key <= target:
            best = index
        else:
            break
    return best


