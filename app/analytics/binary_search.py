from collections.abc import Sequence


def lower_bound(values: Sequence[int], target: int) -> int:
    left, right = 0, len(values)
    while left < right:
        mid = (left + right) // 2
        if values[mid] < target:
            left = mid + 1
        else:
            right = mid
    return left


def upper_bound(values: Sequence[int], target: int) -> int:
    left, right = 0, len(values)
    while left < right:
        mid = (left + right) // 2
        if values[mid] <= target:
            left = mid + 1
        else:
            right = mid
    return left


def find_date_slice(ordinals: Sequence[int], date_from: int, date_to: int) -> tuple[int, int]:
    return lower_bound(ordinals, date_from), upper_bound(ordinals, date_to)
