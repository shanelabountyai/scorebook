"""Comparing two models over the same rows (PRD 9). Side by side; it never names a winner (D-021)."""

from __future__ import annotations

from typing import Any

from scorebook import backtest, clock
from scorebook.dataset import Dataset
from scorebook.model import Model
from scorebook.outcomes import Outcome, population, window_end
from scorebook.result import Result, label_line
from scorebook.scoring import score_dataset


def reason_difference(a: Result, b: Result) -> list[dict[str, Any]]:
    """Reasons matched by id: A's in A's order, then B's only, in B's order. ``None`` is absent (counts 0)."""
    pa = {r.id: r.points for r in a.reasons}
    pb = {r.id: r.points for r in b.reasons}
    ids = [r.id for r in a.reasons] + [r.id for r in b.reasons if r.id not in pa]
    return [{"id": i, "a": pa.get(i), "b": pb.get(i), "difference": pb.get(i, 0) - pa.get(i, 0)} for i in ids]


def run(
    dataset: Dataset,
    model_a: Model,
    model_b: Model,
    *,
    as_of: str | None = None,
    cutoff: str | None = None,
    window_days: int = 90,
    contact: str | None = None,
) -> dict[str, Any]:
    """Exactly one of ``as_of`` and ``cutoff``. Raises ``LookupError`` when ``contact`` has no result."""
    at = clock.parse(cutoff if cutoff is not None else str(as_of))
    res_a = score_dataset(dataset, model_a, at)
    res_b = {r.contact_id: r for r in score_dataset(dataset, model_b, at)}
    env: dict[str, Any] = {
        "label": label_line(dataset.meta.synthetic, model_a.illustrative or model_b.illustrative),
        "dataset": dataset.meta.id,
        "model_a": model_a.id,
        "model_b": model_b.id,
    }
    outcomes: dict[str, Outcome] | None = None
    if cutoff is not None:
        end = window_end(at, window_days)
        outcomes, _ = population(dataset.contacts, dataset.deals, at, end)
        env |= backtest.header(dataset, model_a, model_b)
        env |= {"cutoff": cutoff, "window_days": window_days, "window_end": clock.format_ts(end)}
        env["backtest"] = {
            "a": backtest.figures(res_a, outcomes, model_a),
            "b": backtest.figures(sorted(res_b.values(), key=lambda r: (-r.score, r.contact_id)), outcomes,
                                  model_b),
        }  # fmt: skip
    else:
        env["as_of"] = as_of

    rows = []
    for ra in res_a:
        if outcomes is not None and ra.contact_id not in outcomes:
            continue
        rb = res_b[ra.contact_id]
        row: dict[str, Any] = {
            "contact_id": ra.contact_id, "score_a": ra.score, "grade_a": ra.grade,
            "score_b": rb.score, "grade_b": rb.grade, "delta": rb.score - ra.score,
        }  # fmt: skip
        if outcomes is not None:
            row["label"] = outcomes[ra.contact_id].label
        rows.append(row)
    env["contacts"] = sorted(rows, key=lambda r: (-abs(r["delta"]), r["contact_id"]))

    rank_a = {g.id: i for i, g in enumerate(model_a.grades)}
    rank_b = {g.id: i for i, g in enumerate(model_b.grades)}
    moves: dict[tuple[str, str], list[str]] = {}
    for r in sorted(rows, key=lambda r: r["contact_id"]):
        moves.setdefault((r["grade_a"], r["grade_b"]), []).append(r["contact_id"])
    env["grade_movement"] = [
        {"from": ga, "to": gb, "count": len(ids), "contacts": ids}
        for (ga, gb), ids in sorted(moves.items(), key=lambda m: (rank_a[m[0][0]], rank_b[m[0][1]]))
    ]

    def only(x: str, y: str, tx: int, ty: int) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for r in sorted(rows, key=lambda r: r["contact_id"]):
            if r[f"score_{x}"] >= tx and r[f"score_{y}"] < ty:
                out.append({k: r[k] for k in ("contact_id", "label") if k in r})
        return out

    env["hot_only_a"] = only("a", "b", model_a.hot_threshold, model_b.hot_threshold)
    env["hot_only_b"] = only("b", "a", model_b.hot_threshold, model_a.hot_threshold)

    if contact is not None:
        ra_one = next((r for r in res_a if r.contact_id == contact), None)
        if ra_one is None:
            raise LookupError(contact)
        rb_one = res_b[contact]
        env["reason_difference"] = {
            "contact_id": contact,
            "delta": rb_one.score - ra_one.score,
            "rows": reason_difference(ra_one, rb_one),
        }
    return env


# ---- text -------------------------------------------------------------------------------------------------


def _pts(v: int | None) -> str:
    return "absent" if v is None else str(v)


def text(env: dict[str, Any]) -> str:
    lines = backtest.opening(env)
    when = (
        f"as of {env['as_of']}"
        if "as_of" in env
        else (f"cut-off {env['cutoff']}, window {env['window_days']} days, window end {env['window_end']}")
    )
    lines.append(f"{env['model_a']} (A) and {env['model_b']} (B) over {env['dataset']}, {when}")
    has_label = "cutoff" in env
    lines.append("contact  A score  A grade  B score  B grade  delta" + ("  outcome" if has_label else ""))
    for r in env["contacts"]:
        lines.append(
            f"{r['contact_id']:<7}  {r['score_a']:>7}  {r['grade_a']:<7}  "
            f"{r['score_b']:>7}  {r['grade_b']:<7}  "
            f"{r['delta']:>+5d}" + (f"  {r['label']}" if has_label else "")
        )
    lines.append("Grade movement (A to B):")
    for m in env["grade_movement"]:
        lines.append(f"  {m['from']} to {m['to']}: {m['count']} ({', '.join(m['contacts'])})")

    def hot(key: str) -> str:
        items = [x["contact_id"] + (f" ({x['label']})" if "label" in x else "") for x in env[key]]
        return ", ".join(items) or "none"

    lines.append(f"Hot under A only: {hot('hot_only_a')}")
    lines.append(f"Hot under B only: {hot('hot_only_b')}")
    if "backtest" in env:
        for side in ("a", "b"):
            lines.append(f"Backtest figures, {env['backtest'][side]['model']} ({side.upper()}):")
            lines += ["  " + line for line in backtest.figures_text(env["backtest"][side])]
    if "reason_difference" in env:
        d = env["reason_difference"]
        lines.append(f"Reason difference for {d['contact_id']} (B minus A):")
        lines.append(f"{'reason':<28}  {'A':>6}  {'B':>6}  {'difference':>10}")
        for r in d["rows"]:
            lines.append(f"{r['id']:<28}  {_pts(r['a']):>6}  {_pts(r['b']):>6}  {r['difference']:>+10d}")
        lines.append(f"{'total':<28}  {'':>6}  {'':>6}  {d['delta']:>+10d}")
    if "limits" in env:
        lines += env["limits"]
    return "\n".join(lines) + "\n"
