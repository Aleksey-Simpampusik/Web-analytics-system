from collections.abc import Iterable


def top_by_profit(keys: Iterable[str], profits: Iterable[float], limit: int = 5) -> list[dict]:
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}

    for key, profit in zip(keys, profits):
        totals[key] = totals.get(key, 0.0) + profit
        counts[key] = counts.get(key, 0) + 1

    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:limit]
    return [
        {"name": name, "profit": round(profit, 2), "orders": counts[name]}
        for name, profit in ranked
    ]
