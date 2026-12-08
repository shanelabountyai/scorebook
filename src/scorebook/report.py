"""The static HTML report (PRD 10): the backtest and compare envelopes and the scored results in, pages out.

Nothing is computed here that the engine did not compute, except the running total on a contact's page, the
row counts and the input file hashes. Pages are built in memory, so a refusal leaves no half-written folder.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from scorebook import backtest, clock, compare
from scorebook.dataset import COLUMNS, Dataset
from scorebook.html import link, num, page, table, tag, text
from scorebook.matching import domain
from scorebook.model import Model
from scorebook.result import Result, detail_text
from scorebook.sources import ENVELOPES, Context

RULES = {
    "L-1": "An event dated after the cut-off never reaches a score, a reason, a gap or a count.",
    "L-2": "A contact created after the cut-off is not scored. A company created after it is treated as "
    "absent.",
    "L-3": "Deals never feed a score. They are read only to label outcomes.",
    "L-4": "Fields that record the outcome are never scored: lifecyclestage and every deal column.",
    "L-5": "A contact whose outcome was already known at the cut-off is not in the population.",
    "L-6": "The outcome window is closed on the right: a deal closing after the window end is not an "
    "outcome.",
    "L-7": "Training sees nothing after its cut-off, and a trained model is graded only at a cut-off at or "
    "after it.",
    "limit-1": backtest.LIMITS[0],
    "limit-2": backtest.LIMITS[1],
}
_SAFE_ID = re.compile(r"[A-Za-z0-9_-]+")


class ReportError(Exception):
    pass


def _check_ids(dataset: Dataset, models: list[Model]) -> None:
    """Every id lands in a reference, split on ``.``; contact and model ids also name files (D-058)."""
    paged = {"contact": list(dataset.contacts), "model": [m.id for m in models]}
    others = {
        "company": list(dataset.companies),
        "deal": list(dataset.deals),
        "event": [e.id for e in dataset.events],
    }
    for what, ids in (paged | others).items():
        for i in ids:
            if not _SAFE_ID.fullmatch(i) or (what in paged and i in (*ENVELOPES, "run", "rule", "result")):
                raise ReportError(f"{what} id {i!r} cannot be used in a report: use letters, digits, - and _")
    for what, ids in paged.items():
        if len({i.casefold() for i in ids}) != len(set(ids)):
            raise ReportError(f"two {what} ids differ only by case")
    if len(models) == 2 and models[0].id == models[1].id and models[0] != models[1]:
        raise ReportError(f"two different models share the id {models[0].id}")


class _Report:
    def __init__(
        self, data: Path, files: list[Path], dataset: Dataset, models: list[Model], cutoff: str, days: int
    ) -> None:
        self.dataset, self.models, self.a = dataset, models, models[0]
        self.backtest, results, outcomes = backtest.run(dataset, self.a, cutoff, days)
        self.results, self.population = results, set(outcomes)
        self.envelopes: dict[str, dict[str, Any]] = {"backtest": self.backtest}
        if len(models) == 2:
            self.envelopes["compare"] = compare.run(
                dataset, self.a, models[1], cutoff=cutoff, window_days=days
            )
        self.run: dict[str, object] = {
            "dataset": dataset.meta.id,
            "cutoff": cutoff,
            "window_days": days,
            "window_end": self.backtest["window_end"],
            "model": self.a.id,
        }
        if len(models) == 2:
            self.run["model_b"] = models[1].id
        inputs = {f"sha256.{n}": data / n for n in ("dataset.yaml", *COLUMNS)}
        inputs |= {f"sha256.{key}": p for key, p in zip(("model", "model_b"), files, strict=False)}
        for key, path in inputs.items():
            self.run[key] = hashlib.sha256(path.read_bytes()).hexdigest()

    def context(self) -> Context:
        results = {r.contact_id: {**r.to_json(), "rank": i} for i, r in enumerate(self.results, 1)}
        models = {m.id: m for m in self.models}
        return Context(self.dataset, models, self.run, RULES, results, self.envelopes)

    # ---- shared pieces ------------------------------------------------------------------------------------

    def _run(self, key: str) -> str:
        return num(self.run[key], f"run#{key}")

    def _contact(self, cid: str, up: str = "") -> str:
        return link(f"{up}leads/{cid}.html", num(cid, f"contacts.csv#{cid}"))

    def _model_link(self, model: Model, key: str, up: str = "") -> str:
        return link(f"{up}model-{model.id}.html", f"Model {self._run(key)}")

    def page(self, title: str, heading: str, body: Iterable[str], up: str = "") -> str:
        """Every page: the label line, the models, the cut-off and the window (PRD 10.1)."""
        models = f"Scores are under model {self._run('model')}."
        if "model_b" in self.run:
            models += f" The comparison page sets model {self._run('model_b')} beside it."
        opening = backtest.opening(backtest.header(self.dataset, *self.models))
        banner = "".join(tag("p", text(line)) for line in opening)
        top = [
            f'<section aria-label="About this data">{banner}</section>',
            tag("p", f"{models} Cut-off {self._run('cutoff')}. Window {self._run('window_days')} days."),
        ]
        targets = [("index.html", "Index"), ("leads.html", "Leads"), ("backtest.html", "Backtest")]
        if "compare" in self.envelopes:
            targets.append(("compare.html", "Compare"))
        nav = [link(up + href, label) for href, label in targets]
        return page(title, top, nav, [tag("h1", heading), *body])

    def _not_listed(self) -> list[str]:
        """Names the contacts the ranked list cannot hold, from the backtest's own excluded list."""
        late = [
            num(x["contact_id"], f"contacts.csv#{x['contact_id']}")
            for x in self.backtest["excluded"]
            if x["why"] == "created_after_cutoff"
        ]
        return (
            [tag("p", f"Not listed, because created after the cut-off: {', '.join(late)}.")] if late else []
        )

    # ---- pages --------------------------------------------------------------------------------------------

    def index(self) -> str:
        pages = [link("leads.html", "Ranked list of leads"), link("backtest.html", "Backtest")]
        if "compare" in self.envelopes:
            pages.append(link("compare.html", "Comparison of the two models"))
        pages += [self._model_link(m, k) for m, k in zip(self.models, ("model", "model_b"), strict=False)]
        for r in self.results:
            contact = self.dataset.contacts[r.contact_id]
            name = f"{contact.firstname} {contact.lastname}".strip() or "(no name)"
            pages.append(
                f"Contact {self._contact(r.contact_id)}, {num(name, f'contacts.csv#{contact.id}')}, "
                f"score {num(r.score, f'result#{contact.id}.score')}"
            )
        runs = [
            ("Data set", "dataset"), ("Model", "model"), ("Second model", "model_b"), ("Cut-off", "cutoff"),
            ("Window in days", "window_days"), ("Window end", "window_end"),
        ]  # fmt: skip
        counts = {n: getattr(self.dataset, n.removesuffix(".csv")) for n in COLUMNS}
        return self.page(
            "<title>scorebook report</title>",
            "scorebook report",
            [
                tag("h2", "Pages"),
                tag("ul", "".join(tag("li", p) for p in pages)),
                *self._not_listed(),
                tag("h2", "This run"),
                table("What was run", ("Item", "Value"),
                      [(text(label), self._run(key)) for label, key in runs if key in self.run]),
                table("Input files", ("File", "File hash"),
                      [(text(k.removeprefix("sha256.")), self._run(k))
                       for k in self.run if k.startswith("sha256.")]),
                table("Rows read", ("File", "Rows"),
                      [(text(n), num(len(rows), f"count:rows.{n}")) for n, rows in counts.items()]),
            ],
        )  # fmt: skip

    def leads(self) -> str:
        rows, extra = [], []
        for rank, r in enumerate(self.results, 1):
            ref = f"result#{r.contact_id}"
            contact = self.dataset.contacts[r.contact_id]
            company = self.dataset.companies.get(contact.company_id)
            at_cutoff = clock.parse(str(self.run["cutoff"]))
            if company is not None and company.name and company.created <= at_cutoff:
                company_cell = num(company.name, f"companies.csv#{company.id}.name")
            else:
                company_cell = "none"
            largest = sorted(r.reasons, key=lambda x: -abs(x.points))[:3]  # stable: ties in reason order
            rows.append(
                (
                    num(rank, f"{ref}.rank"),
                    self._contact(r.contact_id),
                    company_cell,
                    num(r.score, f"{ref}.score"),
                    num(r.grade, f"{ref}.grade"),
                    num(r.fit, f"{ref}.fit"),
                    num(r.engagement, f"{ref}.engagement"),
                    "<br>".join(num(f"{x.points:+d} {x.label}", f"{ref}.reasons") for x in largest) or "none",
                    "yes" if r.contact_id in self.population else "no, left out of the backtest",
                )
            )
            extra.append([s for x in largest for s in x.sources])
        head = ("Rank", "Contact", "Company", "Score", "Grade", "Fit", "Engagement",
                "Largest reasons", "In the backtest population")  # fmt: skip
        return self.page(
            "<title>Ranked list of leads</title>",
            "Ranked list of leads",
            [table("Every contact scored at the cut-off", head, rows, extra), *self._not_listed()],
        )

    def _cell_value(self, ref: str) -> str:
        """What the data set holds at one reference a reason or a gap read."""
        file, _, rest = ref.partition("#")
        record_id, _, column = rest.partition(".")
        if file == "events.csv":
            event = next(e for e in self.dataset.events if e.id == record_id)
            return num(f"{event.event_type} at {clock.format_ts(event.occurred)}", ref)
        source = self.dataset.contacts if file == "contacts.csv" else self.dataset.companies
        attribute = "company_id" if column == "associatedcompanyid" else column
        value = getattr(source[record_id], attribute)
        if column == "email" and value:
            value = domain(value)  # the reasons show the domain only (PRD 7.5)
        return num(value or "blank", ref)

    def lead(self, r: Result) -> str:
        ref = f"result#{r.contact_id}"
        contact = self.dataset.contacts[r.contact_id]
        name = f"{contact.firstname} {contact.lastname}".strip() or "(no name)"
        row = f"contacts.csv#{contact.id}"
        total, reasons, extra, read = 0, [], [], []
        for x in r.reasons:
            total += x.points
            reasons.append(
                (
                    num(x.label, f"{ref}.reasons"),
                    num(f"{x.points:+d}", f"{ref}.reasons"),
                    num(total, f"{ref}.reasons"),
                    num(detail_text(x, self.a), f"{ref}.reasons"),
                )
            )
            extra.append(list(x.sources))
            read += [s for s in x.sources if s.split("#")[0] in COLUMNS]
        gaps = []
        for g in r.gaps:
            if g.why == "no_rule_for_event_type":
                what = num(f"{g.event_type}, {g.events} events", f"{ref}.gaps")
                gaps.append((what, "no rule for this event type"))
            else:
                gaps.append((num(g.attribute, f"{self.a.id}#{g.attribute}"), text(g.why.replace("_", " "))))
                if g.why == "no_company":
                    read.append(f"contacts.csv#{contact.id}.associatedcompanyid")
                elif g.field is not None:
                    entity, column = g.field.split(".", 1)
                    record = contact.id if entity == "contact" else contact.company_id
                    read.append(f"{'contacts' if entity == 'contact' else 'companies'}.csv#{record}.{column}")
        score = f"Score {num(r.score, ref + '.score')}, grade {num(r.grade, ref + '.grade')}"
        body = [
            f'<p class="score">{score}</p>',
            tag(
                "p",
                f"Fit {num(r.fit, ref + '.fit')} plus engagement {num(r.engagement, ref + '.engagement')}. "
                f"Rank {num(self.results.index(r) + 1, ref + '.rank')}. "
                + ("" if r.contact_id in self.population else "Left out of the backtest population."),
            ),
            tag("h2", "Reasons"),
            table("The reasons add up to the score", ("Reason", "Points", "Running total", "Detail"),
                  reasons, extra),
            tag("h2", "Not scored"),
            table("Gaps", ("What", "Why"), gaps) if gaps else tag("p", "Nothing."),
            tag("h2", "Cells read"),
            table("Rows and cells behind the reasons and gaps", ("Reference", "Value"),
                  [(num(s, s), self._cell_value(s)) for s in dict.fromkeys(read)]),
        ]  # fmt: skip
        heading = f"{num(contact.id, row)} {num(name, row)}"
        return self.page(
            f'<title data-source="{text(row)}">Contact {text(contact.id)}</title>', heading, body, up="../"
        )

    def _figures(self, f: dict[str, Any], base: str, who: str) -> list[str]:
        """The PRD 8.4 tables for one model. ``base`` is the path of ``f`` inside its envelope."""

        def count(path: str, value: object) -> str:
            return num(value, f"count:{base}{path}")

        def computed(path: str, value: object) -> str:
            return num(value, f"result#{base}{path}")

        c, o, h, p = f["counts"], f["overall"], f["hot"], f["pairs"]
        by_grade = [
            (computed(f"by_grade.{i}.grade", g["grade"]),
             *(count(f"by_grade.{i}.{k}", g[k])
               for k in ("contacts", "won", "lost", "no_outcome", "decided")),
             computed(f"by_grade.{i}.win_rate", g["win_rate"]))
            for i, g in enumerate(f["by_grade"])
        ]  # fmt: skip
        hot_rows = [
            ("Hot and won", count("hot.hot_won", h["hot_won"])),
            ("Hot and lost", count("hot.hot_lost", h["hot_lost"])),
            ("Not hot and won", count("hot.not_hot_won", h["not_hot_won"])),
            ("Not hot and lost", count("hot.not_hot_lost", h["not_hot_lost"])),
            ("Of the hot contacts, won",
             f"{count('hot.hot_won', h['hot_won'])} won, out of the hot decided contacts "
             f"({count('hot.hot_won', h['hot_won'])} won and {count('hot.hot_lost', h['hot_lost'])} lost), "
             f"{computed('hot.hot_that_won', h['hot_that_won'])}"),
            ("Of the won contacts, hot",
             f"{count('hot.hot_won', h['hot_won'])} of {count('overall.won', o['won'])}, "
             f"{computed('hot.won_that_were_hot', h['won_that_were_hot'])}"),
        ]  # fmt: skip
        return [
            table(f"Counts, {who}", ("Outcome", "Contacts"),
                  [(label, count(f"counts.{k}", c[k])) for label, k in
                   (("Population", "population"), ("Won", "won"), ("Lost", "lost"),
                    ("No outcome", "no_outcome"))]),
            table(f"By grade, {who}",
                  ("Grade", "Contacts", "Won", "Lost", "No outcome", "Decided", "Win rate"), by_grade),
            tag("p", f"Overall win rate, {who}: {count('overall.won', o['won'])} of "
                     f"{count('overall.decided', o['decided'])}, "
                     f"{computed('overall.win_rate', o['win_rate'])}."),
            table(f"At the hot threshold (score at least {computed('hot.threshold', h['threshold'])}), "
                  f"decided contacts only, {who}", ("Measure", "Value"), hot_rows),
            table(f"Pair ordering of won and lost contacts, {who}", ("Measure", "Value"),
                  [*((label, count(f"pairs.{k}", p[k])) for label, k in
                     (("Pairs", "total"), ("In order", "in_order"), ("Out of order", "out_of_order"),
                      ("Tied", "tied"))),
                   ("In order, ties counted as half", computed("pairs.percent", p["percent"]))]),
        ]  # fmt: skip

    def _deals(self, ids: list[str]) -> str:
        return " ".join(num(d, f"deals.csv#{d}") for d in ids) or "none"

    def _limits(self) -> list[str]:
        return [tag("h2", "Limits of this backtest")] + [
            tag("p", num(RULES[k], f"rule#{k}")) for k in ("limit-1", "limit-2")
        ]

    def backtest_page(self) -> str:
        env = self.backtest
        excluded = [
            (self._contact(x["contact_id"]) if x["why"] != "created_after_cutoff"
             else num(x["contact_id"], f"contacts.csv#{x['contact_id']}"),
             num(x["why"], f"result#backtest.excluded.{i}.why"), self._deals(x["deals"]))
            for i, x in enumerate(env["excluded"])
        ]  # fmt: skip
        ranked = [
            (num(x["rank"], f"result#backtest.ranked.{i}.rank"), self._contact(x["contact_id"]),
             num(x["score"], f"result#backtest.ranked.{i}.score"),
             num(x["grade"], f"result#backtest.ranked.{i}.grade"),
             num(x["label"], f"result#backtest.ranked.{i}.label"), self._deals(x["deals"]))
            for i, x in enumerate(env["ranked"])
        ]  # fmt: skip
        return self.page(
            "<title>Backtest</title>",
            "Backtest",
            [
                tag(
                    "p",
                    f"Window end {num(env['window_end'], 'result#backtest.window_end')}. Contacts in the "
                    f"file {num(env['contacts_in_file'], 'count:backtest.contacts_in_file')}; excluded "
                    f"{num(len(env['excluded']), 'count:backtest.excluded')}.",
                ),
                tag("h2", "Figures"),
                tag("p", "Won, lost, no outcome, grade, hot and pair counts are over "
                         f"{link('#ranked', 'the ranked list on this page')}: a contact is counted when its "
                         "grade and outcome match the row and column heading, and a pair is one won and one "
                         "lost contact. Contacts in the file counts the rows of the contacts file; excluded "
                         "counts the excluded list."),
                *self._figures(env, "backtest.", "this model"),
                tag("h2", "Excluded contacts"),
                table("Excluded", ("Contact", "Why", "Deals"), excluded),
                '<h2 id="ranked">Ranked list</h2>',
                table("Population, ranked among itself, so a rank can differ from the list of leads",
                      ("Rank", "Contact", "Score", "Grade", "Outcome", "Deals"), ranked),
                tag("h2", "Leakage rules"),
                table("What the backtest keeps out", ("Rule", "What it says"),
                      [(num(k, f"rule#{k}"), num(v, f"rule#{k}")) for k, v in RULES.items()
                       if k.startswith("L-")]),
                *self._limits(),
            ],
        )  # fmt: skip

    def compare_page(self) -> str:
        env = self.envelopes["compare"]

        def computed(path: str, value: object) -> str:
            return num(value, f"result#compare.{path}")

        rows = [
            (self._contact(r["contact_id"]),
             *(computed(f"contacts.{i}.{k}", r[k])
               for k in ("score_a", "grade_a", "score_b", "grade_b")),
             computed(f"contacts.{i}.delta", f"{r['delta']:+d}"),
             computed(f"contacts.{i}.label", r["label"]))
            for i, r in enumerate(env["contacts"])
        ]  # fmt: skip
        moves = [
            (computed(f"grade_movement.{i}.from", m["from"]), computed(f"grade_movement.{i}.to", m["to"]),
             num(m["count"], f"count:compare.grade_movement.{i}.count"),
             " ".join(self._contact(c) for c in m["contacts"]))
            for i, m in enumerate(env["grade_movement"])
        ]  # fmt: skip
        hot = []
        for key, who in (("hot_only_a", "A only"), ("hot_only_b", "B only")):
            hot += [
                (who, self._contact(x["contact_id"]), computed(f"{key}.{i}.label", x["label"]))
                for i, x in enumerate(env[key])
            ]
        body = [
            tag("p", f"Model A is {self._run('model')}. Model B is {self._run('model_b')}. "
                     f"Window end {computed('window_end', env['window_end'])}. Delta is B minus A."),
            tag("p", f"Counts are over {link('#contacts', 'the contact list on this page')}."),
            '<h2 id="contacts">Contacts</h2>',
            table("Population, largest change first",
                  ("Contact", "A score", "A grade", "B score", "B grade", "Delta", "Outcome"), rows),
            tag("h2", "Grade movement"),
            table("From the grade under A to the grade under B", ("From", "To", "Count", "Contacts"), moves),
            tag("h2", "Hot under one model only"),
            table("Hot under one model only", ("Model", "Contact", "Outcome"), hot) if hot
            else tag("p", "None."),
            tag("h2", "Backtest figures, side by side"),
        ]  # fmt: skip
        sides = zip(
            *(self._figures(env["backtest"][s], f"compare.backtest.{s}.", f"model {s.upper()}")
              for s in ("a", "b")),
            strict=True,
        )  # fmt: skip
        body += [block for pair in sides for block in pair]
        return self.page(
            "<title>Comparison</title>", "Comparison of the two models", [*body, *self._limits()]
        )

    def model_page(self, m: Model, key: str) -> str:
        def at(entry: str, value: object) -> str:
            return num(value, f"{m.id}#{entry}")

        def matches_on(b: Any) -> str:
            if b.op != "int_between":
                return ", ".join(b.values or [])
            if b.min is None:
                return f"{b.max} or less"
            return f"{b.min} or more" if b.max is None else f"{b.min} to {b.max}"

        body = [
            tag("p", f"Name: {at('name', m.name)}. Hot threshold {at('hot_threshold', m.hot_threshold)}. "
                     f"Fit cap {at('fit', m.fit.cap)}. Engagement cap {at('engagement', m.engagement.cap)}."),
            tag("h2", "Grades"),
            table("Lowest score for each grade", ("Grade", "Lowest score"),
                  [(at(f"grade.{g.id}", g.id), at(f"grade.{g.id}", g.min_score)) for g in m.grades]),
            tag("h2", "Fit bands"),
            table("Bands, tried in this order", ("Band", "Label", "Field", "Match", "Values", "Points"),
                  [(at(b.id, b.id), at(b.id, b.label), at(a.id, a.field), at(b.id, b.op),
                    at(b.id, matches_on(b)), at(b.id, b.points))
                   for a in m.fit.attributes for b in a.bands]),
            tag("h2", "Decay"),
            table("Percent of points kept by age", ("Age in days, at most", "Percent"),
                  [(at("decay", d.max_age_days), at("decay", d.percent)) for d in m.engagement.decay]),
            tag("h2", "Engagement rules"),
            table("One rule per event type", ("Rule", "Label", "Event type", "Points", "Cap", "Decays"),
                  [(at(r.id, r.id), at(r.id, r.label), at(r.id, r.event_type), at(r.id, r.points),
                    at(r.id, r.cap), "yes" if r.decays else "no") for r in m.engagement.rules]),
        ]  # fmt: skip
        t = m.trained
        if t is not None:
            values = [(k, v) for k, v in t if k != "coefficients"]
            body += [
                tag("h2", "How it was trained"),
                tag("p", "Trained weights, scored like a points model. The intercept is recorded and not "
                         "scored."),
                table("Training run", ("Item", "Value"),
                      [(text(k.replace("_", " ")), at("trained", v)) for k, v in values]),
                table("Coefficients, in millionths", ("Band or rule", "Coefficient"),
                      [(at(k, k), at("trained", v)) for k, v in t.coefficients.items()]),
            ]  # fmt: skip
        title = f'<title data-source="{text(m.id)}#id">Model {text(m.id)}</title>'
        return self.page(title, f"Model {self._run(key)}", body)

    def pages(self) -> dict[str, str]:
        out = {"index.html": self.index(), "leads.html": self.leads(), "backtest.html": self.backtest_page()}
        if "compare" in self.envelopes:
            out["compare.html"] = self.compare_page()
        for m, key in zip(self.models, ("model", "model_b"), strict=False):
            out.setdefault(f"model-{m.id}.html", self.model_page(m, key))
        for r in self.results:
            out[f"leads/{r.contact_id}.html"] = self.lead(r)
        return out


def build(
    data: Path, files: list[Path], dataset: Dataset, models: list[Model], cutoff: str, window_days: int
) -> tuple[dict[str, str], Context]:
    """(pages by relative path, what their references resolve against). ``files`` are the model files."""
    _check_ids(dataset, models)
    report = _Report(data, files, dataset, models, cutoff, window_days)
    return report.pages(), report.context()


def write(pages: dict[str, str], out: Path) -> None:
    """Into a folder that does not exist or is empty (PRD 10.1)."""
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ReportError(f"--out {out} must not exist or be an empty folder")
    for name, content in pages.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
