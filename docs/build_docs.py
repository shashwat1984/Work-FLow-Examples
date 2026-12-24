"""Builds diagrams, README files and PDFs from patterns.py and the real program output.

    pip install -e ".[docs]"      # also needs Graphviz (the `dot` command)
    python docs/build_docs.py

Change REPO_URL here if the repository moves; every link follows.
"""

import ast
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from deep_dive import DEEP, FOUNDATIONS, PAPERS, PYTHON_FOR_JAVA, SHARED, Snippet
from patterns import ADVANCED, CMR, EXECUTION, FOUNDATION, PATTERNS, Pattern
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    Image,
    KeepTogether,
    ListFlowable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
REPO_URL = "https://github.com/shashwat1984/Work-FLow-Examples"
GUIDE = ROOT / "docs" / "Agentic-AI-Workflow-Patterns-Guide.pdf"

INK, MUTED, RULE, PANEL, ACCENT = (HexColor(c) for c in ("#1B2430", "#5A6675", "#CBD3DC", "#F3F5F8", "#1F5FA8"))
KINDS = {  # fill, border, shape
    "io": ("#FFFFFF", "#5A6675", "box"),
    "llm": ("#DCE9F8", "#1F5FA8", "box"),
    "code": ("#FFF0CF", "#A86A00", "box"),
    "store": ("#E6E9EE", "#5A6675", "cylinder"),
    "human": ("#DDF1E3", "#2B7A46", "box"),
}
LEGEND = "Blue: a model call. Yellow: ordinary code. Green: a person. Grey cylinder: stored data. White: input or output."


def link(p: Pattern) -> str:
    return f"{REPO_URL}/tree/main/{quote(p.folder)}"


def pdf_name(p: Pattern) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", p.name).strip("-") + ".pdf"


# ---------------------------------------------------------------- diagrams

def draw(p: Pattern, folder: Path, compact: bool = False) -> Path:
    """The compact version is packed tighter, so its text stays readable inside the big table."""
    gap, margin = ("0.2", "0.07,0.05") if compact else ("0.42", "0.14,0.08")
    lines = [
        "digraph g {", f'rankdir=LR; nodesep=0.22; ranksep={gap}; pad=0.08; bgcolor="white";',
        f'node [fontname="Carlito,Helvetica", fontsize=15, style="filled,rounded", penwidth=1.3, margin="{margin}", height=0.5, width=0.4];',
        'edge [fontname="Carlito,Helvetica", fontsize=12.5, color="#5A6675", fontcolor="#1B2430", arrowsize=0.7, penwidth=1.2];',
    ]
    for key, (kind, label) in p.nodes.items():
        fill, border, shape = KINDS[kind]
        style = "filled" if shape == "cylinder" else "filled,rounded"
        text = label.replace("\n", "\\n")
        lines.append(f'{key} [label="{text}", shape={shape}, style="{style}", fillcolor="{fill}", color="{border}"];')
    for edge in p.edges:
        source, target, label, kind = (*edge, "", "")[:4] if len(edge) < 4 else edge
        extra = ""
        if kind == "back":
            extra = ', constraint=false, style=dashed'
        elif kind == "both":
            extra = ", dir=both"
        lines.append(f'{source} -> {target} [label="{label}"{extra}];')
    out = folder / f"{'compact-' + p.package if compact else 'diagram'}.png"
    subprocess.run(["dot", "-Tpng", f"-Gdpi={260 if compact else 170}", "-o", str(out)], input="\n".join([*lines, "}"]), text=True, check=True)
    return out


# ---------------------------------------------------------------- facts taken from the code

def program_output(p: Pattern) -> str:
    env = {**os.environ, "LLM_MODE": "offline", "PYTHONIOENCODING": "utf-8"}
    run = subprocess.run([sys.executable, "main.py"], cwd=ROOT / p.folder, env=env, capture_output=True,
                         text=True, encoding="utf-8", check=True)
    return run.stdout.strip()


@dataclass(frozen=True)
class Listing:
    """A function or class read from the real source, with its real line numbers."""

    lines: list[tuple[int, str]]
    notes: list[tuple[int, str, str]]  # line number, code on that line, explanation


def read_listing(folder: Path, snippet: Snippet) -> Listing:
    source = (folder / snippet.file).read_text(encoding="utf-8")
    body, node = ast.parse(source).body, None
    for name in snippet.target.split("."):
        node = next(n for n in body if name in names_of(n))
        body = getattr(node, "body", [])
    first = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))])
    text = source.splitlines()[first - 1 : node.end_lineno]
    indent = min(len(line) - len(line.lstrip()) for line in text if line.strip())
    lines = [(first + i, line[indent:]) for i, line in enumerate(text)]
    notes = []
    for anchor, explanation in snippet.notes:
        found = next(((n, line.strip()) for n, line in lines if anchor in line), None)
        if found is None:
            raise ValueError(f"{snippet.file} {snippet.target}: no line contains {anchor!r}")
        notes.append((*found, explanation))
    return Listing(lines, sorted(notes, key=lambda note: note[0]))


def names_of(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [t.id for t in node.targets if isinstance(t, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def file_rows(p: Pattern) -> list[tuple[str, str]]:
    known = {"models.py": "Typed data passed between steps"}
    rows = [("main.py", "Command line entry point: run this")]
    for path in sorted((ROOT / p.folder / p.package).glob("*.py")):
        if path.name == "__init__.py":
            continue
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
        about = known.get(path.name) if path.name in known else doc.split("\n\n")[0].split("\n")[0]
        if path.name == "workflow.py":
            about = "The workflow itself: start reading here"
        elif path.name == "offline.py":
            about = "Simulated model replies used when there is no API key"
        elif path.name == "prompts.py":
            about = "The prompt for each step"
        rows.append((f"{p.package}/{path.name}", about.rstrip(".")))
    tests = next((ROOT / p.folder / "tests").glob("test_*.py"))
    count = len(re.findall(r"^def test_", tests.read_text(encoding="utf-8"), flags=re.MULTILINE))
    rows += [("data/", "Fictional sample data"), (f"tests/{tests.name}", f"{count} tests, including failure cases")]
    return rows


# ---------------------------------------------------------------- README files

def bullets(items) -> str:
    return "\n".join(f"- {i}" for i in items)


def write_readme(p: Pattern, output: str) -> None:
    numbered = "\n".join(f"{n}. {s}" for n, s in enumerate(p.steps, start=1))
    deep = DEEP[p.package]
    theory = "\n\n".join(f"**{title}.** {text}" for title, text in deep.theory)
    terms = "\n".join(f"| {term} | {meaning} |" for term, meaning in deep.terms)
    numbered_run = "\n".join(f"{n}. {s}" for n, s in enumerate(deep.run, start=1))
    files = "\n".join(f"| `{name}` | {about} |" for name, about in file_rows(p))
    text = f"""# {p.name}

**{p.category}** | [Printable PDF]({quote(pdf_name(p))}) | [All 18 workflows](../README.md)

{p.idea}

![{p.name} diagram](diagram.png)

*{LEGEND}*

## How it works

{numbered}

## When to use it

{bullets(p.use)}

## When not to use it

{bullets(p.avoid)}

## The theory

{theory}

**Cost and time.** {deep.cost}

**Compared with its neighbours.** {deep.neighbours}

| Term | Meaning |
|---|---|
{terms}

## Case study

**In one line:** {p.example}

{p.case}

Design decisions in this example:

{bullets(p.design)}

Common mistakes to avoid:

{bullets(p.mistakes)}

## Run it

The [PDF]({quote(pdf_name(p))}) explains the code line by line.

First do the one-time setup in the [main README](../README.md#quick-start). Then, from this directory:

```bash
python main.py                  # uses Claude if a key is set, otherwise runs offline
python main.py --mode offline   # never calls Claude
python main.py --mode live      # always calls Claude
python main.py --help           # all options
```

Run only this example's tests:

```bash
pytest .
```

## Files

| File | Purpose |
|---|---|
{files}

## Output in offline mode

```text
{output}
```

Offline replies come from `{p.package}/offline.py`. They prove the control flow, not the quality of the
model. Claude's wording and sometimes its path will differ in live mode.

What happens in this run:

{numbered_run}

## Try it yourself

{bullets(deep.exercises)}

All people, companies, amounts and policies here are fictional.
"""
    (ROOT / p.folder / "README.md").write_text(text, encoding="utf-8")


def write_main_readme() -> None:
    sections = []
    for category in (FOUNDATION, ADVANCED, CMR, EXECUTION):
        rows = "\n".join(
            f"| [{p.name}]({quote(p.folder)}/) | {p.idea} | {p.example} |" for p in PATTERNS if p.category == category)
        sections.append(f"### {category}\n\n| Workflow | Idea | Case study |\n|---|---|---|\n{rows}\n")
    text = f"""# Agentic AI Workflow Examples

18 agentic AI workflows, each as a small, tested Python program built around a banking or telecom case study.

**[Read the full guide (PDF)](docs/{quote(GUIDE.name)})**: the theory behind every workflow, the code explained line by line, and the complete comparison table.

## Quick start

You need Python 3.11 or newer.

```bash
git clone {REPO_URL}.git
cd Work-FLow-Examples
python -m venv .venv
.venv\\Scripts\\activate            # Windows
source .venv/bin/activate         # macOS or Linux
pip install -e ".[dev]"

python run_all.py                 # run all 18 examples
pytest                            # run all tests
```

No API key is needed for this. Without a key, each example uses simulated model replies.

## Connect to Claude

1. Create an API key at <https://platform.claude.com>. API usage is billed separately from a Claude app plan.
2. Copy `.env.example` to `.env`.
3. Put the key after `ANTHROPIC_API_KEY=` in `.env`.
4. Run any example with `python main.py --mode live`. The estimated cost is printed at the end.

`.env` is in `.gitignore`. Never commit a key, and never paste one into a chat or an issue.

Models are set in `.env`, not in code:

| Tier | Default | Used for |
|---|---|---|
| fast | `claude-haiku-5-5` | classification, extraction, high volume |
| balanced | `claude-sonnet-5-6` | most writing and tool use |
| deep | `claude-opus-5-6` | planning, judging, diagnosis |

## The workflows

{chr(10).join(sections)}
## How the code is organised

```text
shared/agentkit/        client, tools, search, tracing and settings used by every example
<workflow>/main.py      run this
<workflow>/<package>/   the workflow: workflow.py, models.py, offline.py
<workflow>/data/        fictional sample data
<workflow>/tests/       tests, including failure cases
docs/                   the PDF guide and the script that builds all documentation
run_all.py              run every example
```

Every example follows the same rules:

- **The workflow depends on an interface, not on an SDK.** `LLMClient` has a live and an offline version.
- **Model output is checked before use.** Structured replies are validated with Pydantic.
- **Code does what code is good at:** limits, arithmetic, permissions and policy.
- **User text is data.** It is escaped and wrapped in tags. This lowers the risk of prompt injection but does
  not remove it, so important limits are also enforced in code.
- **Every loop has a limit,** and every failure has a defined result.

## What to add before production

These are teaching examples with production habits, not a finished product. A real deployment also needs
sign-in and access control, a managed database, monitoring, evaluation on your own data, a real embedding model
for the search examples, and a privacy and security review.

## Docker

```bash
docker build -t workflow-examples .
docker run --rm workflow-examples "Foundational-Routing"
```

## Rebuild the documentation

Install Graphviz, then run `pip install -e ".[docs]"` and `python docs/build_docs.py`.

## License

Released under the [MIT License](LICENSE).
"""
    (ROOT / "README.md").write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- PDF

def register_fonts() -> tuple[str, str, str, str]:
    base = Path("/usr/share/fonts/truetype")
    try:
        for name, file in {"Body": "crosextra/Carlito-Regular.ttf", "Body-Bold": "crosextra/Carlito-Bold.ttf",
                           "Body-Italic": "crosextra/Carlito-Italic.ttf",
                           "Mono": "liberation/LiberationMono-Regular.ttf"}.items():
            pdfmetrics.registerFont(TTFont(name, str(base / file)))
        pdfmetrics.registerFontFamily("Body", "Body", "Body-Bold", "Body-Italic", "Body-Bold")
        return "Body", "Body-Bold", "Body-Italic", "Mono"
    except (TTFError, OSError):
        return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Courier"


BODY, BOLD, ITALIC, MONO = register_fonts()


def style(name: str, size: float, leading: float, **options) -> ParagraphStyle:
    options.setdefault("fontName", BODY)
    options.setdefault("textColor", INK)
    return ParagraphStyle(name, fontSize=size, leading=leading, alignment=TA_LEFT, **options)


S = {
    "title": style("title", 30, 35, fontName=BOLD, spaceAfter=8),
    "sub": style("sub", 14, 20, textColor=MUTED, spaceAfter=14),
    "h1": style("h1", 20, 25, fontName=BOLD, spaceAfter=5),
    "h2": style("h2", 13, 17, fontName=BOLD, textColor=ACCENT, spaceBefore=9, spaceAfter=3),
    "body": style("body", 11, 15, spaceAfter=5),
    "lead": style("lead", 13, 18, spaceAfter=6),
    "note": style("note", 9.5, 12.5, textColor=MUTED, spaceAfter=5),
    "cell": style("cell", 8.2, 10),
    "cellb": style("cellb", 8.6, 10.4, fontName=BOLD),
    "head": style("head", 8.8, 10.8, fontName=BOLD, textColor=white),
    "row": style("row", 10, 13),
    "rowb": style("rowb", 10, 13, fontName=BOLD),
    "code": style("code", 8, 10.4, fontName=MONO),
    "small": style("small", 7.4, 9.6, fontName=MONO, textColor=MUTED),
    "h3": style("h3", 11.5, 15, fontName=BOLD, spaceBefore=5, spaceAfter=2),
}


def P(text: str, s: str = "body") -> Paragraph:
    return Paragraph(text, S[s])


def url(target: str, text: str) -> str:
    return f'<link href="{escape(target)}" color="#1F5FA8"><u>{escape(text)}</u></link>'


def points(items, s="body", numbered=False):
    return ListFlowable([P(escape(i), s) for i in items], bulletType="1" if numbered else "bullet",
                        start=1 if numbered else "•", leftIndent=14, bulletFontName=BODY,
                        bulletFontSize=S[s].fontSize, bulletColor=ACCENT, spaceAfter=3)


def picture(path: Path, max_width: float, max_height: float, dpi: int = 170) -> Image:
    width, height = ImageReader(str(path)).getSize()
    natural = 72 / dpi  # text is never enlarged past its designed size
    scale = min(natural, max_width / width, max_height / height)
    return Image(str(path), width * scale, height * scale)


def panel(flowable, width: float):
    return Table([[flowable]], colWidths=[width], style=TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL), ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))


def wrap_code(text: str, limit: int) -> str:
    out = []
    for line in text.splitlines():
        while len(line) > limit:
            cut = line.rfind(" ", 20, limit)
            cut = cut if cut > 0 else limit
            out.append(line[:cut])
            line = "      " + line[cut:].lstrip()
        out.append(line)
    return "\n".join(out)


def explain(folder: Path, snippet: Snippet, width: float, label: str) -> list:
    """One piece of code with real line numbers, followed by an explanation of its key lines."""
    listing = read_listing(folder, snippet)
    noted = {number for number, _, _ in listing.notes}
    rows = []
    for number, line in listing.lines:
        colour = "#1F5FA8" if number in noted else "#9AA5B1"
        for i, part in enumerate(wrap_code(line, 92).split("\n") or [""]):
            mark = f'<font color="{colour}">{number}</font>' if i == 0 else ""
            rows.append([P(mark, "code"), Preformatted(part or " ", S["code"])])
    code = Table(rows, colWidths=[11 * mm, width - 11 * mm], style=TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL), ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0), ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, 0), 5),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 6), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    notes = [[P("Line", "head"), P("Code", "head"), P("What it does and why", "head")]]
    for number, line, text in listing.notes:
        short = line if len(line) <= 60 else line[:57].rstrip() + "..."
        notes.append([P(str(number), "rowb"), P(escape(short), "small"), P(escape(text), "row")])
    title = [P(f"{escape(snippet.target)} <font size='9.5' color='#5A6675'>in {escape(label)}</font>", "h3"),
             P(escape(snippet.intro))]
    height = len(rows) * 10.4 + 60
    lead = [KeepTogether([*title, code])] if height < 560 else [CondPageBreak(70 * mm), *title, code]
    return [*lead, Spacer(1, 5), grid(notes, [12 * mm, 58 * mm, width - 70 * mm]), Spacer(1, 7)]


def grid(rows, widths, header=True, valign="TOP", extra=()):
    commands = [("VALIGN", (0, 0), (-1, -1), valign), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5), *extra]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), INK))
    return Table(rows, colWidths=widths, repeatRows=1 if header else 0, style=TableStyle(commands))


class Guide(BaseDocTemplate):
    def __init__(self, path: Path) -> None:
        super().__init__(str(path), pagesize=A4, title="Agentic AI Workflow Patterns",
                         author="Shashwat", subject="18 workflows with case studies and code")
        self.starts: dict[str, int] = {}
        w, h = A4
        self.body_width = w - 36 * mm
        wide_w, wide_h = landscape(A4)
        self.addPageTemplates([
            PageTemplate("tall", [Frame(18 * mm, 17 * mm, self.body_width, h - 33 * mm, 0, 0, 0, 0)],
                         onPage=self._footer, pagesize=A4),
            PageTemplate("wide", [Frame(9 * mm, 14 * mm, wide_w - 18 * mm, wide_h - 23 * mm, 0, 0, 0, 0)],
                         onPage=self._footer, pagesize=landscape(A4)),
        ])

    def _footer(self, canvas, doc) -> None:
        canvas.setFont(BODY, 8.5)
        canvas.setFillColor(MUTED)
        width = canvas._pagesize[0]
        canvas.drawString(18 * mm, 9 * mm, "Agentic AI Workflow Patterns")
        canvas.drawRightString(width - 18 * mm, 9 * mm, str(doc.page))

    def afterFlowable(self, flowable) -> None:
        key = getattr(flowable, "bookmark", None)
        if key:
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(), key, level=0)
            self.starts[key] = self.page
            self.notify("TOCEntry", (0, flowable.getPlainText(), self.page, key))


def heading(text: str, key: str) -> Paragraph:
    p = P(escape(text), "h1")
    p.bookmark = key
    return p


CHOOSER = [
    ("The steps are fixed and in order", "Prompt Chaining"),
    ("Different inputs need different handling", "Routing"),
    ("Independent parts can run at the same time", "Parallelization"),
    ("Subtasks are known only after reading the request", "Orchestrator-Worker"),
    ("A draft gets better with specific feedback", "Evaluator-Optimizer"),
    ("You need live data or a real action", "Tool Calling"),
    ("Each step depends on the last finding", "ReAct (Reason+Act)"),
    ("The output can be tested, such as code or SQL", "Reflection/Self-Correction"),
    ("Different interests must be weighed", "Multi Agent Collaboration"),
    ("The job needs teams and sub-teams", "Hierarchical Agent Workflow"),
    ("An action needs a person's approval", "Human In the Loop"),
    ("Answers must come from your documents", "RAG Workflow"),
    ("One search is not enough", "Agentic RAG"),
    ("Users do not use the documents' words", "Query Transformation"),
    ("Users return and expect to be remembered", "Memory Augmented Workflow"),
    ("Many people ask the same thing", "Semantic Caching"),
    ("Too many documents for one prompt", "Map Reduce"),
    ("The process branches, waits and resumes", "State Machine/ Graph Workflow"),
]


def pattern_pages(p: Pattern, output: str, width: float) -> list:
    half = width / 2 - 2 * mm
    compare = Table([[
        [P("When to use it", "h2"), points(p.use)],
        [P("When not to use it", "h2"), points(p.avoid)],
    ]], colWidths=[half + 2 * mm, half + 2 * mm], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 10), ("LEFTPADDING", (1, 0), (1, 0), 6),
        ("RIGHTPADDING", (1, 0), (1, 0), 0), ("TOPPADDING", (0, 0), (-1, -1), 0)]))
    lines = output.splitlines()
    shown = lines[:26]
    if len(lines) > 26:
        shown.append("... (the full output is in the README)")
    output_panel = panel(Preformatted(wrap_code("\n".join(shown), 98), S["code"]), width)
    files = [[P("File", "head"), P("Purpose", "head")]] + [
        [P(escape(n), "row"), P(escape(a), "row")] for n, a in file_rows(p)]
    deep = DEEP[p.package]
    terms = [[P("Term", "head"), P("Meaning", "head")]] + [
        [P(escape(t), "rowb"), P(escape(m), "row")] for t, m in deep.terms]
    package = ROOT / p.folder / p.package
    code_pages = [part for s in deep.snippets for part in explain(package, s, width, f"{p.package}/{s.file}")]
    return [
        PageBreak(),
        P(escape(p.category), "note"), heading(p.name, p.package), P(escape(p.idea), "lead"),
        Spacer(1, 4), picture(ROOT / p.folder / "diagram.png", width, 88 * mm), Spacer(1, 3),
        P(LEGEND, "note"),
        KeepTogether([P("How it works", "h2"), points(p.steps, numbered=True)]),
        Spacer(1, 6), compare,
        CondPageBreak(50 * mm), P("The theory", "h2"),
        *[KeepTogether([P(escape(title), "h3"), P(escape(text))]) for title, text in deep.theory],
        KeepTogether([P("Cost and time", "h3"), P(escape(deep.cost))]),
        KeepTogether([P("Compared with its neighbours", "h3"), P(escape(deep.neighbours))]),
        KeepTogether([P("Key terms", "h2"), grid(terms, [48 * mm, width - 48 * mm])]), Spacer(1, 4),
        KeepTogether([P("Case study", "h2"), P("<b>In one line:</b> " + escape(p.example)), P(escape(p.case))]),
        KeepTogether([P("Design decisions", "h2"), points(p.design)]),
        KeepTogether([P("Common mistakes", "h2"), points(p.mistakes)]),
        CondPageBreak(90 * mm), P("The code explained", "h2"),
        P("The line numbers are those of the real file, so you can follow along in your editor. Blue numbers are "
          "explained below the code.", "note"),
        *code_pages,
        KeepTogether([P("Program output in offline mode", "h2"), output_panel]),
        KeepTogether([P("What happened in this run", "h2"), points(deep.run, numbered=True)]),
        KeepTogether([P("Try it yourself", "h2"), points(deep.exercises)]),
        KeepTogether([P("Executable code", "h2"), P(url(link(p), link(p))),
                      P(f'Run it: <font name="{MONO}" size="9">python main.py</font> in this directory.'),
                      grid(files, [70 * mm, width - 70 * mm])]),
        *([KeepTogether([P("Read more", "h2"), *[P(url(PAPERS[k][1], PAPERS[k][0])) for k in deep.papers]])]
          if deep.papers else []),
    ]


def contents_page() -> list:
    toc = TableOfContents()
    toc.levelStyles = [style("toc", 11.5, 17.5)]
    toc.dotsMinLevel = 0
    return [PageBreak(), P("Contents", "h1"), Spacer(1, 4), toc]


def foundation_pages(width: float) -> list:
    rate = [[P(t, "head") for t in ("Steps in a row", "All right, if each step is right 95% of the time",
                                    "All right, if each step is right 99% of the time")]]
    rate += [[P(str(n), "rowb"), P(f"{0.95 ** n:.0%}", "row"), P(f"{0.99 ** n:.0%}", "row")] for n in (1, 3, 5, 10, 20)]
    java = [[P("Python in this repository", "head"), P("Meaning", "head"), P("In Java", "head")]]
    java += [[P(escape(a), "small"), P(escape(b), "row"), P(escape(c), "row")] for a, b, c in PYTHON_FOR_JAVA]
    parts = [PageBreak(), heading("Foundations: the ideas behind every workflow", "foundations")]
    for title, paragraphs in FOUNDATIONS:
        parts.append(KeepTogether([P(escape(title), "h2"), *[P(escape(t)) for t in paragraphs]]))
    parts += [
        KeepTogether([
            P("Why errors add up", "h2"),
            P("When every step depends on the one before, the chances multiply. The table assumes that mistakes are "
              "independent of each other. Real ones often are not, but the direction is the same: long chains need checks."),
            grid(rate, [32 * mm, (width - 32 * mm) / 2, (width - 32 * mm) / 2])]),
        KeepTogether([
            P("Time and cost", "h2"),
            points(["Calls in sequence: the total time is the sum of all calls.",
                    "Calls in parallel: the total time is about that of the slowest call.",
                    "Cost is the same in both cases, because it depends on tokens and not on time.",
                    "In a loop, the prompt usually grows with each turn, so later turns cost more."])]),
        PageBreak(), heading("Reading the Python code", "python"),
        P("You need only a small part of Python to read these examples. This table shows the parts that appear most, "
          "with the closest match in Java."),
        grid(java, [66 * mm, width - 120 * mm, 54 * mm]),
        KeepTogether([
            P("Where to start in each example", "h2"),
            points(["Run python main.py and read the output.",
                    "Open workflow.py and find the main method, usually called run, ask or handle. Read it from top to bottom.",
                    "Look at models.py to see the data that moves between the steps.",
                    "Read the tests. Each test name states one promise that the code keeps.",
                    "Leave offline.py for last. It only simulates the model."], numbered=True)]),
    ]
    return parts


def library_pages(width: float) -> list:
    folder = ROOT / "shared" / "agentkit"
    return [
        PageBreak(), heading("The shared library: agentkit", "library"),
        P("All 18 examples use the same small library in shared/agentkit. It holds what they have in common, so each "
          "example contains only its own workflow. You can read the examples without it. Come back here when you want "
          "to know what happens behind a call such as self.llm.json."),
        *[part for s in SHARED for part in explain(folder, s, width, f"agentkit/{s.file}")],
    ]


def breakable(name: str) -> str:
    """Break long names after a hyphen or slash instead of in the middle of a word."""
    return re.sub(r"([-/]) ?(?=\w{4})", r"\1<br/>", escape(name))


def big_table(images: Path) -> list:
    """The table from the original worksheet, with every column filled."""
    widths = [w * mm for w in (24, 25, 84, 44, 44, 31, 27)]
    rows = [[P(t, "head") for t in (
        "Foundation/ Advanced/ CMR/ Advanced EnC Workflows", "Workflow Type",
        "Visual Documentation on how the workflow is", "When To Use it", "When Not to use it",
        "Examples (in words)", "Examples (full case study with executable code): Git link")]]
    for p in PATTERNS:
        rows.append([
            P(escape(p.category), "cell"), P(breakable(p.name), "cellb"),
            [picture(draw(p, images, compact=True), 81 * mm, 34 * mm, dpi=260), Spacer(1, 3), P(escape(p.flow), "cell")],
            points(p.use, "cell"), points(p.avoid, "cell"), P(escape(p.example), "cell"),
            P(f'<link href="{link(p)}" color="#1F5FA8"><u>{breakable(p.folder)}</u></link>', "cell")])
    return [NextPageTemplate("wide"), PageBreak(), heading("The complete workflow table", "table"),
            P("This is your worksheet with every column filled. Later pages explain each row in full.", "note"),
            grid(rows, widths)]


def front(width: float) -> list:
    chooser = [[P("If this is your situation", "head"), P("Use", "head")]] + [
        [P(escape(a), "row"), P(f'<link href="#{next(p.package for p in PATTERNS if p.name == b)}">{escape(b)}</link>', "rowb")]
        for a, b in CHOOSER]
    contents = [[P("Group", "head"), P("Workflows", "head")]]
    for category in (FOUNDATION, ADVANCED, CMR, EXECUTION):
        names = ", ".join(p.name for p in PATTERNS if p.category == category)
        contents.append([P(escape(category), "rowb"), P(escape(names), "row")])
    return [
        Spacer(1, 26 * mm), P("Agentic AI Workflow Patterns", "title"),
        P("18 workflows explained, compared and built as working code with banking and telecom case studies", "sub"),
        grid(contents, [62 * mm, width - 62 * mm]), Spacer(1, 10),
        P("Two words to know first", "h2"),
        P("A <b>workflow</b> follows a path that you design in code. An <b>agent</b> lets the model choose the next "
          "step. Agents handle open problems better, but they cost more and are harder to predict."),
        P("How to choose", "h2"),
        P("Start with one good prompt. Add a workflow only when you can show that the single prompt fails, and "
          "choose the simplest workflow that fixes the failure. Real systems combine several: a router can send a "
          "case to a state machine, which uses RAG in one step and a human approval in another."),
        P("Where the code is", "h2"),
        P(f"{url(REPO_URL, REPO_URL)}<br/>Each workflow has its own directory with a runnable case study, tests, "
          "a README and its own PDF."),
        *contents_page(),
        PageBreak(), heading("Choose a workflow", "choose"), grid(chooser, [105 * mm, width - 105 * mm]),
    ]


def back(width: float) -> list:
    code = lambda text: panel(Preformatted(text, S["code"]), width)  # noqa: E731
    clone = (f"git clone {REPO_URL}.git\ncd Work-FLow-Examples\npython -m venv .venv\n"
             ".venv\\Scripts\\activate          # Windows\nsource .venv/bin/activate       # macOS or Linux\n"
             "pip install -e \".[dev]\"\npython run_all.py               # run all 18 examples\n"
             "pytest                          # run all tests")
    refs = [
        ("Anthropic: Building effective agents", "https://www.anthropic.com/engineering/building-effective-agents"),
        ("Claude Platform Docs: API usage primer", "https://platform.claude.com/docs/en/claude_api_primer"),
        ("Claude Platform Docs: Structured outputs", "https://platform.claude.com/docs/en/build-with-claude/structured-outputs"),
        ("Claude Platform Docs: Models overview", "https://platform.claude.com/docs/en/models/overview"),
        ("Claude Platform Docs: Pricing", "https://platform.claude.com/docs/en/about-claude/pricing"),
        ("Claude Platform Docs: Embeddings", "https://platform.claude.com/docs/en/build-with-claude/embeddings"),
    ]
    return [
        PageBreak(), heading("Run the code", "run"),
        P("You need Python 3.11 or newer. No API key is needed for a first run."), code(clone),
        P("Connect to Claude", "h2"),
        points(["Create an API key at platform.claude.com. API usage is billed separately from a Claude app plan.",
                "Copy .env.example to .env and put the key after ANTHROPIC_API_KEY=.",
                "Run any example with: python main.py --mode live. The estimated cost is printed at the end.",
                "Never commit the .env file, and never paste a key into a chat. Git already ignores .env."], numbered=True),
        P("What offline mode proves, and what it does not", "h2"),
        P("Without a key, each example uses simulated replies. These prove that the gates, loops, limits and error "
          "handling work. They say nothing about how well Claude does the task. Test that in live mode, with your own "
          "cases."),
        P("Before production", "h2"),
        P("Add sign-in and access control, a managed database, monitoring, evaluation on your own data, a real "
          "embedding model for the search examples, and a privacy and security review. All policies and limits in the "
          "examples are invented for training."),
        P("About the names", "h2"),
        points(["Tool Calling is listed under Advanced in the worksheet, but its directory starts with Foundational. "
                "Both are kept as given.",
                "A slash cannot be part of a directory name, so Reflection/Self-Correction and State Machine/ Graph "
                "Workflow use a hyphen instead.",
                "GitHub does not allow spaces in a repository name, so Work FLow Examples becomes Work-FLow-Examples."]),
        CondPageBreak(60 * mm), P("References", "h2"),
        P("The definitions of the first five workflows follow Anthropic's article. The case studies and code are original."),
        *[P(url(target, name), "body") for name, target in [*refs, *(PAPERS[k] for k in PAPERS if k != "agents")]],
    ]


def build_pdf(outputs: dict[str, str], images: Path) -> None:
    doc = Guide(GUIDE)
    story = front(doc.body_width) + big_table(images) + [NextPageTemplate("tall")] + foundation_pages(doc.body_width)
    for p in PATTERNS:
        story += pattern_pages(p, outputs[p.package], doc.body_width)
    doc.multiBuild(story + library_pages(doc.body_width) + back(doc.body_width))

    # Give each directory its own pages of the same document.
    reader = PdfReader(str(GUIDE))
    order = [*(p.package for p in PATTERNS), "library"]
    for p, following in zip(PATTERNS, order[1:], strict=True):
        writer = PdfWriter()
        for number in range(doc.starts[p.package] - 1, doc.starts[following] - 1):
            writer.add_page(reader.pages[number])
        writer.add_metadata({"/Title": p.name, "/Author": "Shashwat"})
        writer.write(str(ROOT / p.folder / pdf_name(p)))
    print(f"{GUIDE.name}: {len(reader.pages)} pages")


def main() -> None:
    outputs = {}
    for p in PATTERNS:
        draw(p, ROOT / p.folder)
        outputs[p.package] = program_output(p)
        write_readme(p, outputs[p.package])
    write_main_readme()
    with tempfile.TemporaryDirectory() as folder:
        build_pdf(outputs, Path(folder))


if __name__ == "__main__":
    main()
