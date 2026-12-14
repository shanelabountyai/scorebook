"""Backtest (PRD 8): score at the cut-off, then see how each grade ended up inside the window.

Every score is ``score_dataset(..., as_of=cutoff)``; there is no second scoring path (SB-04). Deals are read
only by ``outcomes`` to label what happened after the cut-off (L-3).
"""

from __future__ import annotations

from typing import Any

from scorebook import clock
from scorebook.dataset import Dataset
from scorebook.model import Model
from scorebook.outcomes import Outcome, population, window_end
from scorebook.rates import percent, shown
from scorebook.result import Result, label_line
from scorebook.scoring import score_dataset

NOTICE = "These figures describe invented records and say nothing about any real funnel."
LIMITS = (
    "Limit 1, property snapshots: the CSV files hold each property's value on the day of the export, "
    "not on the cut-off day. If a job title or a company's size was edited after the cut-off, this "
    "backtest scored the edited value. scorebook cannot see that from the files and does not claim the "
    "backtest is free of leakage.",
    "Limit 2, open deals: a contact with an open deal at the cut-off is in the population. Its "
    "engagement may partly be the sales process itself (a booked meeting), which flatters any "
    "engagement rule.",
)


def header(dataset: Dataset, *models: Model) -> dict[str, Any]:
    """The label line, the notice when the data is synthetic, and both limits (PRD 8.4, AC-B3)."""
    out: dict[str, Any] = {
        "label": label_line(dataset.meta.synthetic, any(m.illustrative for m in models)),
        "limits": list(LIMITS),
    }
    if dataset.meta.synthetic:
        out["notice"] = NOTICE
    return out


def figures(results: list[Result], outcomes: dict[str, Outcome], model: Model) -> dict[str, Any]:
    """The PRD 8.4 figures for one model over the population. ``results`` are already in ranked order."""
    ranked = [r for r in results if r.contact_id in outcomes]
    lab = {r.contact_id: outcomes[r.contact_id].label for r in ranked}
    won = [r for r in ranked if lab[r.contact_id] == "won"]
    lost = [r for r in ranked if lab[r.contact_id] == "lost"]

    by_grade = []
    for g in model.grades:
        rows = [lab[r.contact_id] for r in ranked if r.grade == g.id]
        w, lo = rows.count("won"), rows.count("lost")
        by_grade.append(
            {"grade": g.id, "contacts": len(rows), "won": w, "lost": lo, "no_outcome": len(rows) - w - lo,
             "decided": w + lo, "win_rate": percent(w, w + lo)}
        )  # fmt: skip

    t = model.hot_threshold
    hw = sum(r.score >= t for r in won)
    hl = sum(r.score >= t for r in lost)
    in_order = sum(a.score > b.score for a in won for b in lost)
    tied = sum(a.score == b.score for a in won for b in lost)
    pairs = len(won) * len(lost)
    return {
        "model": model.id,
        "counts": {
            "population": len(ranked), "won": len(won), "lost": len(lost),
            "no_outcome": len(ranked) - len(won) - len(lost),
        },
        "by_grade": by_grade,
        "overall": {"won": len(won), "lost": len(lost), "decided": len(won) + len(lost),
                    "win_rate": percent(len(won), len(won) + len(lost))},
        "hot": {
            "threshold": t, "hot_won": hw, "hot_lost": hl,
            "not_hot_won": len(won) - hw, "not_hot_lost": len(lost) - hl,
            "hot_that_won": percent(hw, hw + hl), "won_that_were_hot": percent(hw, len(won)),
        },
        "pairs": {
            "total": pairs, "in_order": in_order, "out_of_order": pairs - in_order - tied, "tied": tied,
            "percent": percent(2 * in_order + tied, 2 * pairs),
        },
        "ranked": [
            {"rank": i, "contact_id": r.contact_id, "score": r.score, "grade": r.grade,
             "label": lab[r.contact_id], "deals": list(outcomes[r.contact_id].deals)}
            for i, r in enumerate(ranked, 1)
        ],
    }  # fmt: skip


def run(
    dataset: Dataset, model: Model, cutoff: str, window_days: int
) -> tuple[dict[str, Any], list[Result], dict[str, Outcome]]:
    """(the backtest envelope, every result at the cut-off, the population's outcomes)."""
    at = clock.parse(cutoff)
    end = window_end(at, window_days)
    outcomes, excluded = population(dataset.contacts, dataset.deals, at, end)
    results = score_dataset(dataset, model, at)
    env = {
        **header(dataset, model),
        **figures(results, outcomes, model),
        "dataset": dataset.meta.id,
        "cutoff": cutoff,
        "window_days": window_days,
        "window_end": clock.format_ts(end),
        "contacts_in_file": len(dataset.contacts),
        "excluded": [{"contact_id": o.contact_id, "why": o.label, "deals": list(o.deals)} for o in excluded],
        "results": [r.to_json() for r in results if r.contact_id in outcomes],
    }
    return env, results, outcomes


# ---- text -------------------------------------------------------------------------------------------------


def opening(env: dict[str, Any]) -> list[str]:
    return [line for line in (env["label"], env.get("notice", "")) if line]


def figures_text(f: dict[str, Any]) -> list[str]:
    c, o, h, p = f["counts"], f["overall"], f["hot"], f["pairs"]
    lines = [
        f"Population {c['population']}: won {c['won']}, lost {c['lost']}, no outcome {c['no_outcome']}",
        "grade  contacts  won  lost  no outcome  win rate",
    ]
    for g in f["by_grade"]:
        lines.append(
            f"{g['grade']:<5}  {g['contacts']:>8}  {g['won']:>3}  {g['lost']:>4}  {g['no_outcome']:>10}  "
            f"{shown(g['won'], g['decided'])}"
        )
    lines += [
        f"Overall win rate: {shown(o['won'], o['decided'])}",
        f"At the hot threshold (score >= {h['threshold']}), decided contacts only:",
        f"  hot and won {h['hot_won']}, hot and lost {h['hot_lost']}, "
        f"not hot and won {h['not_hot_won']}, not hot and lost {h['not_hot_lost']}",
        f"  of the hot contacts, won: {shown(h['hot_won'], h['hot_won'] + h['hot_lost'])}",
        f"  of the won contacts, hot: {shown(h['hot_won'], o['won'])}",
        f"Pair ordering, {p['total']} won-lost {'pair' if p['total'] == 1 else 'pairs'}: "
        f"in order {p['in_order']}, out of order "
        f"{p['out_of_order']}, tied {p['tied']}; {shown(2 * p['in_order'] + p['tied'], 2 * p['total'])}",
    ]
    return lines


def text(env: dict[str, Any]) -> str:
    lines = opening(env)
    lines.append(
        f"Backtest of {env['model']} over {env['dataset']}: cut-off {env['cutoff']}, "
        f"window {env['window_days']} "
        f"days, window end {env['window_end']}"
    )
    lines.append(f"Contacts in the file {env['contacts_in_file']}; excluded {len(env['excluded'])}:")
    lines += [
        f"  {x['contact_id']} {x['why']}" + (f" ({', '.join(x['deals'])})" if x["deals"] else "")
        for x in env["excluded"]
    ]
    lines += figures_text(env)
    lines.append("rank  contact  score  grade  outcome     deals")
    for r in env["ranked"]:
        lines.append(
            f"{r['rank']:>4}  {r['contact_id']:<7}  {r['score']:>5}  {r['grade']:<5}  {r['label']:<10}  "
            f"{' '.join(r['deals']) or '-'}"
        )
    lines += env["limits"]
    return "\n".join(lines) + "\n"
