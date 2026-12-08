"""The static HTML report: AC-R1 to AC-R6 and SB-09 (PRD 10)."""

from __future__ import annotations

import itertools
import json
import re
import socket
from html.parser import HTMLParser
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook import clock, report, sources
from scorebook.cli import app
from scorebook.dataset import load_dataset
from scorebook.html import PALETTE
from scorebook.model import load_model
from tests.conftest import DATA, FIXTURES, MODEL_A, MODEL_B, ROOT, S

EXAMPLE = ROOT / "examples" / "report-illustrative-12"
BIG = FIXTURES / "datasets" / "synthetic-300"
TRAINED = FIXTURES / "models" / "trained-logistic-a.yaml"
VOID = {"meta", "br"}


class Walk(HTMLParser):
    """Every tag, every sourced span's text, and any digit that no element with a source holds."""

    def __init__(self, content: str) -> None:
        super().__init__()
        self.stack: list[tuple[str, dict[str, str | None], list[str]]] = []
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.sourced: list[tuple[str, dict[str, str | None], str]] = []
        self.loose: list[str] = []
        self.feed(content)
        self.close()
        assert not self.stack, f"unclosed: {[t for t, _, _ in self.stack]}"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = dict(attrs)
        self.tags.append((tag, d))
        if tag not in VOID:
            self.stack.append((tag, d, []))

    def handle_endtag(self, tag: str) -> None:
        name, attrs, text = self.stack.pop()
        assert name == tag
        if "data-source" in attrs:
            self.sourced.append((str(attrs["data-source"]), attrs, "".join(text)))

    def handle_data(self, data: str) -> None:
        for _, _, text in self.stack:
            text.append(data)
        if any(name == "style" for name, _, _ in self.stack):
            return
        if re.search(r"\d", data) and not any("data-source" in a for _, a, _ in self.stack):
            self.loose.append(data)


def build(data: Path, a: Path, b: Path | None) -> tuple[dict[str, str], sources.Context]:
    files = [a] if b is None else [a, b]
    return report.build(data, files, load_dataset(data), [load_model(f) for f in files], S, 90)


def cli(*args: str) -> tuple[int, str]:
    out = CliRunner().invoke(app, list(args))
    return out.exit_code, out.output


def run_report(out: Path, data: Path = DATA, b: Path | None = MODEL_B) -> tuple[int, str]:
    extra = [] if b is None else ["--model-b", str(b)]
    return cli(
        "report", "--data", str(data), "--model", str(MODEL_A), *extra, "--cutoff", S, "--out", str(out)
    )


def folder(path: Path) -> dict[str, bytes]:
    return {p.relative_to(path).as_posix(): p.read_bytes() for p in sorted(path.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module", params=["illustrative-12", "synthetic-300"])
def built(request: pytest.FixtureRequest) -> tuple[dict[str, str], sources.Context]:
    if request.param == "illustrative-12":
        return build(DATA, MODEL_A, MODEL_B)
    cutoff = load_model(TRAINED).trained
    assert cutoff is not None and cutoff.cutoff <= S
    return build(BIG, MODEL_A, TRAINED)


def test_ac_r1_no_script_no_handler_no_scheme(built: tuple[dict[str, str], sources.Context]) -> None:
    pages, _ = built
    for name, content in pages.items():
        assert "<script" not in content.lower() and "://" not in content, name
        for tag, attrs in Walk(content).tags:
            assert tag not in ("script", "img", "link", "iframe"), name
            assert not [k for k in attrs if k.startswith("on") or k == "src"], name
            href = attrs.get("href")
            if href is not None and href.startswith("#"):
                assert f'id="{href[1:]}"' in content, name
            elif href is not None:
                assert ":" not in href, name
                target = Path(name).parent / href
                parts: list[str] = []
                for part in target.parts:
                    parts.pop() if part == ".." else parts.append(part)
                assert "/".join(parts) in pages, f"{name} links to missing {href}"


def test_ac_r1_renders_with_the_network_unavailable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("a connection was attempted")

    monkeypatch.setattr(socket, "socket", refuse)
    code, output = run_report(tmp_path / "out")
    assert code == 0, output
    assert "Synthetic data." in output


def test_sb09_and_ac_r2_every_digit_sourced_every_reference_resolves(
    built: tuple[dict[str, str], sources.Context],
) -> None:
    pages, context = built
    for name, content in pages.items():
        walk = Walk(content)
        assert walk.loose == [], name
        for ref, attrs, shown in walk.sourced:
            sources.resolve(ref, context)
            if attrs.get("class") == "ref":
                assert shown == ref, name


def test_sb09_the_walk_catches_a_loose_digit() -> None:
    assert Walk("<p>3 leads</p>").loose == ["3 leads"]


@pytest.mark.parametrize(
    "ref",
    [
        "contacts.csv#K04", "contacts.csv#K04.jobtitle", "events.csv#E023", "deals.csv#D04.closedate",
        "model-a#eng-click", "model-a#fit", "run#cutoff", "run#window_days",
        "rule#L-1", "result#K04.score", "result#K04.reasons", "result#backtest.pairs.percent",
        "count:backtest.counts.won", "count:compare.grade_movement.0.count", "count:rows.events.csv",
    ],
)  # fmt: skip
def test_each_reference_kind_resolves(ref: str) -> None:
    sources.resolve(ref, build(DATA, MODEL_A, MODEL_B)[1])


@pytest.mark.parametrize(
    "ref",
    [
        "contacts.csv#K99", "contacts.csv#K04.nothing", "events.csv#E999", "model-a#no-rule",
        "no-model#fit", "run#nothing", "rule#L-9", "result#K99.score", "result#K04.nothing",
        "count:backtest.counts.nothing", "result#backtest.ranked.999.score", "count:rows.x.csv", "plain",
    ],
)  # fmt: skip
def test_an_unknown_reference_fails(ref: str) -> None:
    with pytest.raises(LookupError):
        sources.resolve(ref, build(DATA, MODEL_A, MODEL_B)[1])


def test_ac_r3_backtest_and_compare_pages_equal_their_json(tmp_path: Path) -> None:
    pages, _ = build(DATA, MODEL_A, MODEL_B)
    envelopes = {}
    for name, extra in (("backtest", []), ("compare", ["--model-b", str(MODEL_B)])):
        out = tmp_path / f"{name}.json"
        code, output = cli(
            name, "--data", str(DATA), "--model", str(MODEL_A), *extra, "--cutoff", S, "--json", str(out)
        )
        assert code == 0, output
        envelopes[name] = json.loads(out.read_text(encoding="utf-8"))
    checked = 0
    for page in ("backtest.html", "compare.html"):
        for ref, attrs, shown in Walk(pages[page]).sourced:
            match = re.fullmatch(r"(?:result#|count:)(backtest|compare)\.(.+)", ref)
            if match is None or attrs.get("class") == "ref":
                continue
            value = envelopes[match[1]]
            for part in match[2].split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
            if isinstance(value, list):
                value = len(value)
            expected = f"{value:+d}" if ref.endswith(".delta") else str(value)
            assert shown == expected, f"{page}: {ref}"
            checked += 1
    assert checked > 100
    # and no sourced value on these pages comes from anywhere but the JSON, an input, or a fixed rule
    for page in ("backtest.html", "compare.html"):
        for ref, _, _ in Walk(pages[page]).sourced:
            assert re.match(r"(result#(backtest|compare)\.|count:(backtest|compare)\.|run#|rule#|"
                            r"contacts\.csv#|deals\.csv#)", ref), ref  # fmt: skip


def test_ac_r4_two_runs_and_the_committed_example_are_byte_identical(tmp_path: Path) -> None:
    for out in ("one", "two"):
        assert run_report(tmp_path / out)[0] == 0
    assert folder(tmp_path / "one") == folder(tmp_path / "two")
    assert folder(tmp_path / "one") == folder(EXAMPLE)


def test_ac_r4_accessibility_basics(built: tuple[dict[str, str], sources.Context]) -> None:
    pages, _context = built
    for name, content in pages.items():
        tags = Walk(content).tags
        assert tags[0] == ("html", {"lang": "en"}), name
        levels = [int(t[1]) for t, _ in tags if re.fullmatch(r"h[1-6]", t)]
        assert levels[0] == 1 and levels.count(1) == 1, name
        assert all(b - a <= 1 for a, b in itertools.pairwise(levels)), name
        assert all(a.get("scope") in ("col", "row") for t, a in tags if t == "th"), name
        assert "Synthetic data." in content, name
        for key in ("run#model", "run#cutoff", "run#window_days"):
            assert f'data-source="{key}"' in content, f"{name}: {key}"


def test_ac_r4_palette_contrast() -> None:
    def luminance(colour: str) -> float:
        channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    light = luminance(PALETTE["background"])
    for name in ("text", "muted", "link"):
        assert (light + 0.05) / (luminance(PALETTE[name]) + 0.05) >= 4.5, name


def test_ac_c2_no_page_names_a_winner(built: tuple[dict[str, str], sources.Context]) -> None:
    for name, content in built[0].items():
        assert not re.search(r"\b(better|worse|winner|best|predicts?)\b", content, re.I), name


def test_one_model_writes_no_compare_page(tmp_path: Path) -> None:
    assert run_report(tmp_path / "out", b=None)[0] == 0
    assert not (tmp_path / "out" / "compare.html").exists()


def test_out_must_be_new_or_empty(tmp_path: Path) -> None:
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")
    code, output = run_report(tmp_path)
    assert code == 2 and "empty folder" in output
    assert folder(tmp_path) == {"keep.txt": b"keep"}
    assert run_report(tmp_path / "keep.txt")[0] == 2


def test_data_is_escaped_and_an_id_cannot_leave_the_folder(data_copy: Path, tmp_path: Path) -> None:
    contacts = data_copy / "contacts.csv"
    original = contacts.read_text(encoding="utf-8")
    header, first, *rest = original.splitlines()
    cells = first.split(",")
    cells[header.split(",").index("firstname")] = "<script>x</script>"
    contacts.write_text("\n".join([header, ",".join(cells), *rest]) + "\n", encoding="utf-8")
    pages, _ = build(data_copy, MODEL_A, None)
    assert not any("<script" in p for p in pages.values())

    cells = first.split(",")
    cells[0] = "../escape"
    contacts.write_text("\n".join([header, ",".join(cells), *rest]) + "\n", encoding="utf-8")
    for name in ("deals.csv", "events.csv"):  # drop rows that referenced the renamed contact
        file = data_copy / name
        file.write_text(file.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    code, output = run_report(tmp_path / "out", data=data_copy, b=None)
    assert code == 2 and "cannot be used" in output
    assert not (tmp_path / "out").exists()


def test_every_shown_value_equals_what_its_reference_points_at(
    built: tuple[dict[str, str], sources.Context],
) -> None:
    pages, context = built
    checked = 0
    for name, content in pages.items():
        for ref, _, shown in Walk(content).sourced:
            if shown == ref or ref.endswith((".reasons", ".gaps")):
                continue
            value = sources.resolve(ref, context)
            column = ref.partition("#")[2].partition(".")[2]
            if ref.partition("#")[0].endswith(".csv"):
                if not column or column in ("email", "associatedcompanyid"):
                    continue  # a whole row, or a cell shown in part
                value = getattr(value, column) or "blank"
            elif "#" in ref and ref.partition("#")[0] in context.models:
                continue
            if ref.startswith("rule#") and shown == ref.removeprefix("rule#"):
                continue  # the rule's id beside its sentence
            expected = f"{value:+d}" if ref.endswith(".delta") else str(value)
            assert shown == expected, f"{name}: {ref}"
            checked += 1
    assert checked > 200


def test_contact_pages_show_the_reasons_running_total_and_events(
    built: tuple[dict[str, str], sources.Context],
) -> None:
    pages, context = built
    events = {e.id: e for e in context.dataset.events}
    for cid, result in context.results.items():
        reasons = result["reasons"]
        assert isinstance(reasons, list)
        spans = Walk(pages[f"leads/{cid}.html"]).sourced
        shown = [s for ref, a, s in spans if ref == f"result#{cid}.reasons" and a.get("class") != "ref"]
        points = [r["points"] for r in reasons]
        assert shown[1::4] == [f"{p:+d}" for p in points], cid
        assert shown[2::4] == [str(t) for t in itertools.accumulate(points)], cid
        assert sum(points) == result["score"], cid
        for ref, attrs, text in spans:
            if ref.startswith("events.csv#") and attrs.get("class") != "ref" and " at " in text:
                event = events[ref.partition("#")[2]]
                assert text == f"{event.event_type} at {clock.format_ts(event.occurred)}", cid


def edit(file: Path, old: str, new: str) -> None:
    content = file.read_text(encoding="utf-8")
    assert old in content
    file.write_text(content.replace(old, new), encoding="utf-8")


def test_the_label_line_counts_both_models(data_copy: Path, tmp_path: Path) -> None:
    edit(data_copy / "dataset.yaml", "synthetic: true", "synthetic: false")
    plain = tmp_path / "plain.yaml"
    plain.write_text(MODEL_A.read_text(encoding="utf-8"), encoding="utf-8")
    edit(plain, "illustrative: true", "illustrative: false")
    pages, _ = build(data_copy, plain, MODEL_B)
    assert all("Illustrative model." in p for p in pages.values())


@pytest.mark.parametrize(("file", "old", "new"), [("events.csv", "E013", "E.13"),
                                                  ("companies.csv", "C03", "C.3"),
                                                  ("deals.csv", "D02", "D.2")])  # fmt: skip
def test_an_id_with_a_dot_is_refused(data_copy: Path, tmp_path: Path, file: str, old: str, new: str) -> None:
    for name in ("contacts.csv", "companies.csv", "deals.csv", "events.csv"):
        path = data_copy / name
        path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    code, output = run_report(tmp_path / "out", data=data_copy, b=None)
    assert code == 2 and "cannot be used" in output, file


def test_model_id_refusals(tmp_path: Path) -> None:
    for i, (old, new, message) in enumerate(
        [
            ("id: model-b", "id: Model-A", "differ only by case"),
            ("id: model-b", "id: model-a", "share the id"),
            ("id: model-b", "id: backtest", "cannot be used"),
        ]
    ):
        other = tmp_path / f"b{i}.yaml"
        other.write_text(MODEL_B.read_text(encoding="utf-8"), encoding="utf-8")
        edit(other, old, new)
        code, output = run_report(tmp_path / f"out{i}", b=other)
        assert code == 2 and message in output, output


def test_a_trained_second_model_is_refused_on_another_data_set(tmp_path: Path) -> None:
    code, output = run_report(tmp_path / "out", b=TRAINED)
    assert code == 2 and "synthetic-300" in output
    assert not (tmp_path / "out").exists()


def test_a_company_created_after_the_cutoff_is_not_named(data_copy: Path) -> None:
    path = data_copy / "companies.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    header = lines[0].split(",")
    cells = lines[1].split(",")
    name = cells[header.index("name")]
    cells[header.index("createdate")] = "2026-09-12T00:00:00Z"
    path.write_text("\n".join([lines[0], ",".join(cells), *lines[2:]]) + "\n", encoding="utf-8")
    assert name not in build(data_copy, MODEL_A, None)[0]["leads.html"]


def test_ac_r5_ac_r6_wrappers_landmarks_titles_and_banner(
    built: tuple[dict[str, str], sources.Context],
) -> None:
    """AC-R5 (the wrapper half; the 390px render is checked by hand) and AC-R6."""
    pages, _ = built
    titles = []
    for name, content in pages.items():
        tags = Walk(content).tags
        names = [t for t, _ in tags]
        assert [names.count(t) for t in ("header", "nav", "main")] == [1, 1, 1], name
        focusable = [(t, a) for t, a in tags if t == "a" or "tabindex" in a]
        assert focusable[0] == ("a", {"class": "skip", "href": "#main"}), name
        for i, t in enumerate(names):
            if t == "table":
                assert tags[i - 1][1].get("class") == "scroll" and tags[i - 1][1].get("tabindex") == "0", name
        ids = [a["id"] for _, a in tags if "id" in a]
        assert len(ids) == len(set(ids)), name
        assert content.split("</a>\n", 1)[1].startswith(
            '<header>\n<section aria-label="About this data"><p>'
        ), name
        titles.append(re.findall(r"<title[^>]*>(.*?)</title>", content)[0])
    assert len(titles) == len(set(titles))


def test_a_contact_created_after_the_cutoff_is_named_where_it_is_not_listed() -> None:
    pages, _ = build(DATA, MODEL_A, MODEL_B)
    for name in ("index.html", "leads.html"):
        assert "Not listed, because created after the cut-off: <span" in pages[name], name
        assert ">K08</span>" in pages[name], name


def test_index_names_each_contact_and_number_columns_are_right_aligned(
    built: tuple[dict[str, str], sources.Context],
) -> None:
    """The index's names are sourced to whole rows, which the value walk skips, so check them here."""
    pages, context = built
    for cid in context.results:
        contact = context.dataset.contacts[cid]
        name = f"{contact.firstname} {contact.lastname}".strip() or "(no name)"
        line = next(x for x in pages["index.html"].split("<li>") if f'href="leads/{cid}.html"' in x)
        assert f">{name}</span>, score " in line, cid
    for page, content in pages.items():
        assert 'id="main"' in content, page
        for found in re.findall(r"<table>.*?</table>", content, re.S):
            if '<th scope="row"' not in found:
                continue  # a lead with no reasons: no cells to align
            for head in ("Rank", "Score", "Points", "Running total"):
                assert f'<th scope="col">{head}</th>' not in found, f"{page}: {head}"
