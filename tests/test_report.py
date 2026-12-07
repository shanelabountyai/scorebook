"""The static HTML report: AC-R1 to AC-R4 and SB-09 (PRD 10)."""

from __future__ import annotations

import itertools
import json
import re
import socket
from html.parser import HTMLParser
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scorebook import report, sources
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
    assert code == 2 and "cannot name a page" in output
    assert not (tmp_path / "out").exists()
