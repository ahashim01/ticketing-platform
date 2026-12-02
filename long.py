def longest_unique_stretch(event_ids: list[str]) -> int:
    event_len = len(event_ids)
    if event_len <= 1:
        return event_len
    left = 0

    result = 0
    seen = set()

    for right, incoming in enumerate(event_ids):
        while incoming in seen:
            seen.remove(event_ids[left])
            left += 1
        seen.add(incoming)
        result = max(result, len(seen))

    return result
