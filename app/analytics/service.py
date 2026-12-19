import time
from collections.abc import Callable
from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import select

from app.analytics.binary_search import find_date_slice, lower_bound, upper_bound
from app.analytics.bootstrap import channel_diff_ci, mean_profit_ci
from app.analytics.hash_map import top_by_profit
from app.analytics.isolation_forest import IsolationForest
from app.analytics.minhash_lsh import MinHashLSH, jaccard
from app.analytics.segment_tree import SegmentTree
from app.db import SessionLocal
from app.models.countries import Country
from app.models.item_types import ItemType
from app.models.orders import Order
from app.models.regions import Region

_DF: pd.DataFrame | None = None
_ORDINALS: list[int] = []
_COUNTRY_BASKETS: dict[str, set[str]] = {}
_MINHASH_MODEL: MinHashLSH | None = None
_MINHASH_SIGNATURES: dict = {}
_ISOLATION_MODEL: IsolationForest | None = None

GROUP_COLUMNS = {
    "country": "country",
    "item_type": "item_type",
    "sales_channel": "sales_channel",
}


def invalidate_cache() -> None:
    global _DF, _ORDINALS, _COUNTRY_BASKETS, _MINHASH_MODEL, _MINHASH_SIGNATURES, _ISOLATION_MODEL
    _DF = None
    _ORDINALS = []
    _COUNTRY_BASKETS = {}
    _MINHASH_MODEL = None
    _MINHASH_SIGNATURES = {}
    _ISOLATION_MODEL = None


def get_filter_options() -> dict[str, list[str]]:
    with SessionLocal() as db:
        regions = db.scalars(select(Region.name).order_by(Region.name)).all()
        item_types = db.scalars(select(ItemType.name).order_by(ItemType.name)).all()
        countries = db.scalars(select(Country.name).order_by(Country.name)).all()
    return {
        "regions": list(regions),
        "item_types": list(item_types),
        "countries": list(countries),
    }


def _load_data() -> None:
    global _DF, _ORDINALS

    stmt = (
        select(
            Order.order_id,
            Order.order_date,
            Order.ship_date,
            Order.sales_channel,
            Order.units_sold,
            Order.unit_price,
            Order.total_revenue,
            Order.total_profit,
            Country.name.label("country"),
            Region.name.label("region"),
            ItemType.name.label("item_type"),
        )
        .join(Country, Order.country_id == Country.id)
        .join(Region, Country.region_id == Region.id)
        .join(ItemType, Order.item_type_id == ItemType.id)
        .order_by(Order.order_date, Order.id)
    )

    with SessionLocal() as db:
        result = db.execute(stmt)
        df = pd.DataFrame(result.all(), columns=result.keys())

    for col in ("unit_price", "total_revenue", "total_profit"):
        df[col] = df[col].astype(float)

    df["date_ordinal"] = df["order_date"].map(date.toordinal)
    df["margin"] = np.where(df["total_revenue"] > 0, df["total_profit"] / df["total_revenue"], 0.0)
    df["ship_delay"] = (df["ship_date"] - df["order_date"]).map(lambda delta: delta.days)

    _DF = df
    _ORDINALS = df["date_ordinal"].tolist()


def _ensure_loaded() -> None:
    if _DF is None:
        _load_data()


def _ensure_minhash() -> None:
    global _COUNTRY_BASKETS, _MINHASH_MODEL, _MINHASH_SIGNATURES
    if _MINHASH_MODEL is not None:
        return

    _ensure_loaded()
    assert _DF is not None
    country_item_margin = _DF.groupby(["country", "item_type"])["margin"].mean().round(1)
    baskets: dict[str, set[str]] = {}
    for (country, item_type), margin_bucket in country_item_margin.items():
        baskets.setdefault(country, set()).add(f"{item_type}|{margin_bucket}")

    model = MinHashLSH(num_hashes=64, threshold=0.2)
    signatures = {name: model.signature(tokens) for name, tokens in baskets.items()}
    model.fit(signatures)

    _COUNTRY_BASKETS = baskets
    _MINHASH_SIGNATURES = signatures
    _MINHASH_MODEL = model


def _extract_features(df: pd.DataFrame) -> list[tuple[float, ...]]:
    return list(
        zip(
            df["units_sold"].astype(float),
            df["unit_price"].astype(float),
            df["margin"].astype(float),
            df["ship_delay"].astype(float),
        )
    )


def _ensure_isolation() -> None:
    global _ISOLATION_MODEL
    if _ISOLATION_MODEL is not None:
        return

    _ensure_loaded()
    assert _DF is not None
    forest = IsolationForest(n_trees=100, sample_size=256)
    forest.fit(_extract_features(_DF))
    _ISOLATION_MODEL = forest


def _run_binary_search(sliced: pd.DataFrame, left: int, right: int, bs_ms: float, **_params) -> dict:
    return {
        "left_index": left,
        "right_index": right,
        "matched": int(len(sliced)),
        "elapsed_ms": round(bs_ms, 3),
        "first_date": sliced["order_date"].iloc[0].isoformat() if not sliced.empty else None,
        "last_date": sliced["order_date"].iloc[-1].isoformat() if not sliced.empty else None,
    }


def _run_hash_map(sliced: pd.DataFrame, group_by: str = "country", limit: int = 5, **_params) -> dict:
    column = GROUP_COLUMNS.get(group_by, "country")
    items = top_by_profit(
        sliced[column],
        sliced["total_profit"].to_numpy(dtype=float),
        limit=max(1, min(int(limit), 20)),
    )
    return {"group_by": column, "items": items}


def _run_segment_tree(
    sliced: pd.DataFrame,
    sub_from: date | None = None,
    sub_to: date | None = None,
    **_params,
) -> dict:
    if sliced.empty:
        return {"days": 0, "sum": 0.0, "min": 0.0, "min_date": None, "max": 0.0, "max_date": None}

    daily = sliced.groupby("date_ordinal")["total_profit"].sum()
    day_ordinals = list(range(int(daily.index.min()), int(daily.index.max()) + 1))
    daily_values = [float(daily.get(day, 0.0)) for day in day_ordinals]

    left, right = 0, len(day_ordinals)
    if sub_from:
        left = lower_bound(day_ordinals, sub_from.toordinal())
    if sub_to:
        right = upper_bound(day_ordinals, sub_to.toordinal())
    left, right = min(left, right), max(left, right)

    tree = SegmentTree(daily_values)
    tree_sum, tree_min, tree_max = tree.query(left, right)
    window = daily_values[left:right]
    min_day = day_ordinals[left + window.index(tree_min)] if window else None
    max_day = day_ordinals[left + window.index(tree_max)] if window else None

    return {
        "days": len(window),
        "sum": round(tree_sum, 2),
        "min": round(tree_min, 2),
        "min_date": date.fromordinal(min_day).isoformat() if min_day else None,
        "max": round(tree_max, 2),
        "max_date": date.fromordinal(max_day).isoformat() if max_day else None,
    }


def _run_bootstrap(sliced: pd.DataFrame, n_resamples: int = 500, **_params) -> dict:
    resamples = max(50, min(int(n_resamples), 2000))
    profits = sliced["total_profit"].to_numpy(dtype=float)
    online = sliced.loc[sliced["sales_channel"] == "Online", "total_profit"].to_numpy(dtype=float)
    offline = sliced.loc[sliced["sales_channel"] == "Offline", "total_profit"].to_numpy(dtype=float)
    return {
        "mean": mean_profit_ci(profits, n_resamples=resamples),
        "channel_diff": channel_diff_ci(online, offline, n_resamples=resamples),
    }


def _run_minhash_lsh(sliced: pd.DataFrame, country: str | None = None, top_k: int = 3, **_params) -> dict:
    _ensure_minhash()
    assert _MINHASH_MODEL is not None

    target = country if country in _COUNTRY_BASKETS else None
    if target is None and not sliced.empty:
        target = top_by_profit(sliced["country"], sliced["total_profit"].to_numpy(dtype=float), limit=1)[0]["name"]
    if target is None:
        target = next(iter(_COUNTRY_BASKETS))

    candidates = _MINHASH_MODEL.candidates(_MINHASH_SIGNATURES, target)
    target_sig = _MINHASH_SIGNATURES[target]
    similar = [
        {
            "country": name,
            "estimated_jaccard": round(_MINHASH_MODEL.estimate_jaccard(target_sig, _MINHASH_SIGNATURES[name]), 4),
            "exact_jaccard": round(jaccard(_COUNTRY_BASKETS[target], _COUNTRY_BASKETS[name]), 4),
        }
        for name in candidates
    ]
    similar.sort(key=lambda item: item["estimated_jaccard"], reverse=True)

    return {
        "country": target,
        "candidates_checked": len(candidates),
        "total_countries": len(_COUNTRY_BASKETS),
        "similar": similar[: max(1, min(int(top_k), 10))],
    }


def _run_isolation_forest(sliced: pd.DataFrame, top_n: int = 10, **_params) -> dict:
    _ensure_isolation()
    assert _ISOLATION_MODEL is not None

    scores = _ISOLATION_MODEL.score_samples(_extract_features(sliced))
    scored = sliced.assign(anomaly_score=scores)
    top_anomalies = scored.nlargest(max(1, min(int(top_n), 100)), "anomaly_score")

    anomalies = [
        {
            "order_id": int(row.order_id),
            "order_date": row.order_date.isoformat(),
            "country": row.country,
            "item_type": row.item_type,
            "sales_channel": row.sales_channel,
            "total_profit": round(float(row.total_profit), 2),
            "margin_pct": round(float(row.margin) * 100, 2),
            "ship_delay": int(row.ship_delay),
            "score": round(float(row.anomaly_score), 4),
        }
        for row in top_anomalies.itertuples(index=False)
    ]
    return {"scored": int(len(scored)), "anomalies": anomalies}


METHODS: dict[str, Callable[..., dict]] = {
    "binary_search": _run_binary_search,
    "hash_map": _run_hash_map,
    "segment_tree": _run_segment_tree,
    "bootstrap": _run_bootstrap,
    "minhash_lsh": _run_minhash_lsh,
    "isolation_forest": _run_isolation_forest,
}


def get_analytics(
    method: str = "binary_search",
    date_from: date | None = None,
    date_to: date | None = None,
    region: str | None = None,
    item_type: str | None = None,
    sales_channel: str | None = None,
    **method_params,
) -> dict:
    if method not in METHODS:
        raise ValueError(f"Неизвестный метод аналитики: {method}")

    _ensure_loaded()
    assert _DF is not None
    started = time.perf_counter()

    df = _DF
    min_ord = int(df["date_ordinal"].iloc[0])
    max_ord = int(df["date_ordinal"].iloc[-1])
    from_ord = date_from.toordinal() if date_from else min_ord
    to_ord = date_to.toordinal() if date_to else max_ord
    if from_ord > to_ord:
        from_ord, to_ord = to_ord, from_ord

    t0 = time.perf_counter()
    left, right = find_date_slice(_ORDINALS, from_ord, to_ord)
    sliced = df.iloc[left:right]
    bs_ms = (time.perf_counter() - t0) * 1000

    if region:
        sliced = sliced[sliced["region"] == region]
    if item_type:
        sliced = sliced[sliced["item_type"] == item_type]
    if sales_channel in ("Online", "Offline"):
        sliced = sliced[sliced["sales_channel"] == sales_channel]

    profits = sliced["total_profit"].to_numpy(dtype=float)
    summary = {
        "orders": int(len(sliced)),
        "revenue": round(float(sliced["total_revenue"].sum()), 2) if not sliced.empty else 0.0,
        "profit": round(float(profits.sum()), 2) if len(profits) else 0.0,
    }

    result = METHODS[method](sliced, left=left, right=right, bs_ms=bs_ms, **method_params)

    return {
        "method": method,
        "summary": summary,
        "result": result,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
