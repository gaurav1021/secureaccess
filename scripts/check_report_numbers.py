"""Check every number in report/report.md against the result files it cites.

Purpose
    CLAUDE.md requires that every number in the report traces to a file in results/. This script
    enforces it in two steps:

    1. The summary tables are derived from the raw CSVs: it re-runs secureaccess.analysis on
       results/raw into a temporary directory and requires every Markdown table in results/tables/
       to be byte-identical to the freshly generated one. So a table number is a CSV number.
    2. Every number in the report is found in a source the report cites for it.

Citation rules (what the report must follow)
    - A citation is written `[source: <path> § <filter>; <path> ...]`. The `§ <filter>` part is
      optional: a comma-separated list of cell values that must all be in the same table row
      (Markdown tables and CSV files) or on the same line (other text files).
    - Units: a paragraph, a list item, a table, a figure caption. A unit's numbers are checked
      against the citations in the unit. A list item without a citation uses the citations of the
      paragraph that introduces the list. A table uses the citations of the paragraph (caption)
      directly above it.
    - A number matches a source value when the source value, rounded to the number of decimals
      written in the report, equals it (so 1.6 matches 1.616, 1,448 matches 1,448).
    - Prose numbers must each match a value in some cited row. Table rows are stricter: all numbers
      of one report row must match within a single source row, and the row's key cells (scale,
      shape, strategy, operation, ratio) must be cells of that same source row.
    - Not checked: code spans and fenced code (identifiers, commands), the References section,
      reference markers like [3], read:write ratio labels like 100:1, and the words
      "Figure N" / "Table N" / "Section N". Headings must not contain numbers.

Usage:  python scripts/check_report_numbers.py [report/report.md] [--results-dir results]
Exit code 0 when every number is traced; 1 otherwise (each failure is printed).

Known limitations
    - A prose number is matched against any value in the cited rows, not a specific column, so a
      citation should be narrowed with a filter wherever a table has many rows.
    - Values in JSON files are matched without filters.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUM = re.compile(r"(?<![\w.\-/#])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w/])")
CITE = re.compile(r"\[source:\s*([^\]]+)\]")
EXEMPT = [re.compile(p) for p in (
    r"`[^`]*`",                         # code spans
    r"\[source:[^\]]*\]",               # the citations themselves
    r"\(\s*[^()\s]+\.(?:png|md|csv|gz|json|py|sql)\s*\)",   # link targets
    r"\[\d+\]",                         # reference markers
    r"\b\d+:1\b",                       # read:write ratio labels
    r"\b(?:Figure|Table|Section|Phase|Phases)\s+\d+(?:\.\d+)*(?:\s*(?:and|to|–|-)\s*\d+(?:\.\d+)*)?",
)]
KEY_VOCAB = {"S", "M", "L", "XL", "shallow_wide", "deep_narrow", "cyclic", "diamond_heavy",
             "rebac_cte", "rebac_closure", "rbac", "reads", "mixed", "check", "lookup", "expand",
             "add_member", "remove_member", "grant_group_folder", "revoke_group_folder",
             "grant_user_document", "revoke_user_document", "move_document",
             "read committed", "repeatable read"}


# --- sources ------------------------------------------------------------------------------

def _numbers(text: str) -> list[Decimal]:
    out = []
    for m in NUM.finditer(text):
        try:
            out.append(Decimal(m.group(1).replace(",", "")))
        except InvalidOperation:
            pass
    return out


@dataclass
class Source:
    path: Path
    rows: list[list[str]] = field(default_factory=list)     # table/CSV rows (cells) or text lines ([line])
    tabular: bool = False


_SOURCES: dict[Path, Source] = {}


def load_source(path: Path) -> Source:
    if path in _SOURCES:
        return _SOURCES[path]
    src = Source(path)
    name = path.name.lower()
    if name.endswith(".csv") or name.endswith(".csv.gz"):
        opener = gzip.open if name.endswith(".gz") else open
        with opener(path, "rt", newline="", encoding="utf-8") as f:     # type: ignore[operator]
            src.rows = [row for row in csv.reader(f)]
        src.tabular = True
    elif name.endswith(".json"):
        def flat(v: object) -> list[str]:
            if isinstance(v, dict):
                return [x for k, w in v.items() for x in flat(w)]
            if isinstance(v, list):
                return [x for w in v for x in flat(w)]
            return [str(v)]
        src.rows = [[x] for x in flat(json.loads(path.read_text(encoding="utf-8")))]
    else:
        text = path.read_text(encoding="utf-8")
        table_rows = [ln for ln in text.splitlines() if ln.startswith("|") and not re.match(r"^\|\s*-", ln)]
        if path.suffix == ".md" and table_rows and path.is_relative_to(ROOT / "results"):
            src.rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in table_rows]
            src.tabular = True
        else:
            src.rows = [[ln] for ln in text.splitlines()]
    _SOURCES[path] = src
    return src


def matching_rows(src: Source, filt: list[str]) -> list[list[str]]:
    if not filt:
        return src.rows
    if src.tabular:
        return [r for r in src.rows if all(f in r for f in filt)]
    return [r for r in src.rows if all(f in r[0] for f in filt)]


def _rounds_to(value: Decimal, written: str) -> bool:
    target = Decimal(written.replace(",", ""))
    exp = Decimal(1).scaleb(target.as_tuple().exponent)       # 0.01 for "1.23", 1 for "123"
    return any(value.quantize(exp, rounding=r) == target for r in (ROUND_HALF_UP, ROUND_HALF_EVEN))


def number_in_rows(written: str, rows: list[list[str]]) -> bool:
    return any(_rounds_to(v, written) for row in rows for cell in row for v in _numbers(cell))


# --- the report -----------------------------------------------------------------------------

@dataclass
class Citation:
    path: Path
    filt: list[str]


@dataclass
class Unit:
    kind: str                 # paragraph | item | table | heading
    line: int
    text: str
    cites: list[Citation]


def parse_citations(text: str) -> list[Citation]:
    out = []
    for m in CITE.finditer(text):
        for entry in m.group(1).split(";"):
            path_part, _, filt = entry.partition("§")
            out.append(Citation(ROOT / path_part.strip(), [f.strip() for f in filt.split(",") if f.strip()]))
    return out


def units(markdown: str) -> list[Unit]:
    lines = markdown.splitlines()
    out: list[Unit] = []
    i, in_refs = 0, False
    lead: list[Citation] = []
    last_cites: list[Citation] = []
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                i += 1
            i += 1
            continue
        if ln.startswith("#"):
            in_refs = ln.lstrip("#").strip().lower().startswith("references")
            out.append(Unit("heading", i + 1, ln, []))
            lead, last_cites = [], []
            i += 1
            continue
        if in_refs or not ln.strip():
            if not ln.strip():
                pass
            i += 1
            continue
        if ln.startswith("|"):
            start = i
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(Unit("table", start + 1, "\n".join(block), list(last_cites)))
            continue
        if re.match(r"^\s*(?:[-*]|\d+\.)\s", ln):
            start = i
            block = [ln]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(?:[-*]|\d+\.)\s", lines[i]) \
                    and not lines[i].startswith(("|", "#")):
                block.append(lines[i])
                i += 1
            text = "\n".join(block)
            own = parse_citations(text)
            out.append(Unit("item", start + 1, text, own or list(lead)))
            continue
        start = i
        block = []
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("|", "#")) \
                and not re.match(r"^\s*(?:[-*]|\d+\.)\s", lines[i]):
            block.append(lines[i])
            i += 1
        text = "\n".join(block)
        cites = parse_citations(text)
        out.append(Unit("paragraph", start + 1, text, cites))
        lead = cites
        last_cites = cites
    return out


def checkable_numbers(text: str) -> list[str]:
    for pat in EXEMPT:
        text = pat.sub(" ", text)
    return [m.group(1) for m in NUM.finditer(text)]


def check_table(u: Unit, problems: list[str]) -> int:
    rows = [ln.strip().strip("|").split("|") for ln in u.text.splitlines()]
    rows = [[c.strip() for c in r] for r in rows if not all(re.fullmatch(r":?-+:?", c.strip()) for c in r)]
    body = rows[1:]
    if not u.cites:
        if any(checkable_numbers(" ".join(r)) for r in body):
            problems.append(f"line {u.line}: table with numbers but no [source: ...] in the caption above it")
        return 0
    n = 0
    for r in body:
        nums = [x for c in r for x in checkable_numbers(c)]
        keys = [c for c in r if c in KEY_VOCAB]
        if not nums:
            continue
        n += len(nums)
        ok = False
        for cite in u.cites:
            src = load_source(cite.path)
            for srow in matching_rows(src, cite.filt):
                if all(k in srow for k in keys) and all(number_in_rows(x, [srow]) for x in nums):
                    ok = True
                    break
            if ok:
                break
        if not ok:
            problems.append(f"line {u.line}: table row {r} not found as one row of {[str(c.path.relative_to(ROOT)) for c in u.cites]}")
    return n


def check(report: Path) -> int:
    problems: list[str] = []
    text = report.read_text(encoding="utf-8")
    n_numbers = n_units = 0
    for u in units(text):
        for c in u.cites:
            if not c.path.exists():
                problems.append(f"line {u.line}: cited file does not exist: {c.path.relative_to(ROOT)}")
        if u.kind == "heading":
            if checkable_numbers(u.text.lstrip("#")):
                problems.append(f"line {u.line}: heading contains a number: {u.text!r}")
            continue
        if u.kind == "table":
            n_numbers += check_table(u, problems)
            n_units += 1
            continue
        nums = checkable_numbers(u.text)
        if not nums:
            continue
        n_units += 1
        n_numbers += len(nums)
        if not u.cites:
            problems.append(f"line {u.line}: numbers {nums} without a [source: ...] citation")
            continue
        for x in nums:
            if not any(number_in_rows(x, matching_rows(load_source(c.path), c.filt)) for c in u.cites if c.path.exists()):
                problems.append(f"line {u.line}: {x} not found in "
                                f"{[str(c.path.relative_to(ROOT)) + (' § ' + ', '.join(c.filt) if c.filt else '') for c in u.cites]}")
    for p in problems:
        print("FAIL", p)
    print(f"{n_numbers} numbers in {n_units} units checked; {len(problems)} problem(s)")
    return 1 if problems else 0


def tables_match_raw(results: Path) -> int:
    """Regenerate the tables from <results>/raw and every other input of secureaccess.analysis
    (env.json, manifest.json, logs/, power_events.csv, investigation/, ...: everything in <results>
    except the generated tables/ and figures/) and compare them with <results>/tables."""
    import shutil
    with tempfile.TemporaryDirectory() as tmp:
        tmp_results = Path(tmp) / "results"
        tmp_results.mkdir()
        for entry in sorted(results.iterdir()):
            if entry.name in ("tables", "figures") or (entry.is_dir() and (entry / "raw").is_dir()):
                continue                       # generated output, or a nested results directory
            if entry.is_dir():
                shutil.copytree(entry, tmp_results / entry.name)
            else:
                shutil.copy2(entry, tmp_results / entry.name)
        subprocess.run([sys.executable, "-m", "secureaccess.analysis", str(tmp_results)], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)
        bad = 0
        fresh_tables = sorted((tmp_results / "tables").glob("*.md"))
        kept_names = {p.name for p in (results / "tables").glob("*.md")}
        for fresh in fresh_tables:
            kept = results / "tables" / fresh.name
            # line endings normalized: a Windows checkout (core.autocrlf) stores the tables with CRLF
            if not kept.exists() or (kept.read_bytes().replace(b"\r\n", b"\n")
                                     != fresh.read_bytes().replace(b"\r\n", b"\n")):
                print(f"FAIL {kept.relative_to(ROOT) if kept.is_relative_to(ROOT) else kept} differs from a "
                      f"regeneration from raw")
                bad += 1
        for extra in sorted(kept_names - {p.name for p in fresh_tables}):
            print(f"FAIL tables/{extra} is not produced by the analysis (stale file)")
            bad += 1
        print(f"{len(fresh_tables)} tables regenerated from raw; {bad} differ")
        return 1 if bad else 0


def main(argv: list[str]) -> int:
    """Usage: check_report_numbers.py [report.md] [--results <results-directory>]"""
    args = list(argv[1:])
    results = ROOT / "results"
    opt = "--results-dir" if "--results-dir" in args else "--results"
    if opt in args:
        i = args.index(opt)
        results = Path(args[i + 1]).resolve()
        del args[i:i + 2]
    report = Path(args[0]) if args else ROOT / "report" / "report.md"
    rc = tables_match_raw(results)
    return check(report) or rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
