"""
Converts a Tableau-style markdown file into a runnable Streamlit dashboard script.

Markdown conventions recognised:
  # Title            → st.title()
  ## Heading         → st.header()
  ### Subheading     → st.subheader()
  | table |          → st.dataframe() with sample data from the table
  ![alt](url)        → st.image()
  ```lang … ```      → st.code()
  ---                → st.divider()
  > metric: …        → st.metric()  (blockquote starting with "metric:")
  plain paragraphs   → st.markdown()

  HTML comment annotations (optional, Tableau-export-style):
    <!-- filter: ColumnName [type=select|multi|slider] -->
    <!-- chart: bar|line|area|scatter [x=col] [y=col] [title=…] -->
    <!-- data: path/to/file.csv -->
    <!-- columns: 2|3 -->   (start a column layout)
    <!-- endcolumns -->      (end column layout)

Usage:
  python tableau_to_streamlit.py input.md              # writes input_dashboard.py
  python tableau_to_streamlit.py input.md -o app.py
  python tableau_to_streamlit.py input.md --run        # also launches streamlit
"""

import argparse
import re
import sys
import textwrap
from pathlib import Path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _escape(text: str) -> str:
    """Escape triple-quotes so text is safe inside a Python string literal."""
    return text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')


def _indent(code: str, spaces: int = 4) -> str:
    return textwrap.indent(code, " " * spaces)


# ---------------------------------------------------------------------------
# Markdown tokeniser
# ---------------------------------------------------------------------------

_RE_HEADING    = re.compile(r"^(#{1,6})\s+(.*)")
_RE_HR         = re.compile(r"^(-{3,}|_{3,}|\*{3,})\s*$")
_RE_IMAGE      = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_RE_TABLE_ROW  = re.compile(r"^\|.+\|")
_RE_TABLE_SEP  = re.compile(r"^\|[-| :]+\|")
_RE_BLOCKQUOTE = re.compile(r"^>\s?(.*)")
_RE_FENCE_OPEN = re.compile(r"^```(\w*)")
_RE_FENCE_CLOS = re.compile(r"^```\s*$")
_RE_COMMENT    = re.compile(r"<!--\s*(.*?)\s*-->", re.DOTALL)
_RE_FILTER     = re.compile(r"filter:\s*(\S+)(?:\s+type=(\S+))?", re.I)
_RE_CHART      = re.compile(
    r"chart:\s*(\w+)"
    r"(?:\s+x=(\S+))?"
    r"(?:\s+y=(\S+))?"
    r"(?:\s+title=['\"]?([^'\"]+)['\"]?)?", re.I
)
_RE_DATA       = re.compile(r"data:\s*(.+)", re.I)
_RE_COLUMNS    = re.compile(r"columns:\s*(\d+)", re.I)
_RE_ENDCOLS    = re.compile(r"endcolumns", re.I)


def tokenise(md: str) -> list[dict]:
    """Return a flat list of token dicts from markdown text."""
    tokens = []
    lines  = md.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]

        # ---------- fenced code block ----------
        m = _RE_FENCE_OPEN.match(line)
        if m:
            lang = m.group(1)
            body = []
            i += 1
            while i < len(lines) and not _RE_FENCE_CLOS.match(lines[i]):
                body.append(lines[i])
                i += 1
            tokens.append({"type": "code", "lang": lang, "body": "\n".join(body)})
            i += 1
            continue

        # ---------- HTML comment annotation ----------
        cm = _RE_COMMENT.match(line)
        if cm:
            inner = cm.group(1).strip()
            if _RE_FILTER.match(inner):
                fm = _RE_FILTER.match(inner)
                tokens.append({"type": "filter", "column": fm.group(1),
                                "widget": (fm.group(2) or "select").lower()})
            elif _RE_CHART.match(inner):
                chm = _RE_CHART.match(inner)
                tokens.append({"type": "chart", "kind": chm.group(1).lower(),
                                "x": chm.group(2), "y": chm.group(3),
                                "title": chm.group(4) or ""})
            elif _RE_DATA.match(inner):
                tokens.append({"type": "data", "path": _RE_DATA.match(inner).group(1).strip()})
            elif _RE_COLUMNS.match(inner):
                tokens.append({"type": "columns", "n": int(_RE_COLUMNS.match(inner).group(1))})
            elif _RE_ENDCOLS.match(inner):
                tokens.append({"type": "endcolumns"})
            i += 1
            continue

        # ---------- heading ----------
        m = _RE_HEADING.match(line)
        if m:
            tokens.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2).strip()})
            i += 1
            continue

        # ---------- horizontal rule ----------
        if _RE_HR.match(line):
            tokens.append({"type": "hr"})
            i += 1
            continue

        # ---------- markdown table ----------
        if _RE_TABLE_ROW.match(line):
            rows = []
            while i < len(lines) and _RE_TABLE_ROW.match(lines[i]):
                if not _RE_TABLE_SEP.match(lines[i]):
                    rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            if rows:
                tokens.append({"type": "table", "headers": rows[0], "rows": rows[1:]})
            continue

        # ---------- blockquote ----------
        m = _RE_BLOCKQUOTE.match(line)
        if m:
            content = m.group(1).strip()
            if content.lower().startswith("metric:"):
                # > metric: Label | value | delta (optional)
                parts = [p.strip() for p in content[7:].split("|")]
                tokens.append({
                    "type":  "metric",
                    "label": parts[0] if len(parts) > 0 else "Metric",
                    "value": parts[1] if len(parts) > 1 else "0",
                    "delta": parts[2] if len(parts) > 2 else None,
                })
            else:
                tokens.append({"type": "blockquote", "text": content})
            i += 1
            continue

        # ---------- blank line ----------
        if not line.strip():
            i += 1
            continue

        # ---------- standalone image ----------
        im = _RE_IMAGE.match(line.strip())
        if im:
            tokens.append({"type": "image", "alt": im.group(1), "src": im.group(2)})
            i += 1
            continue

        # ---------- paragraph (accumulate consecutive non-blank lines) ----------
        para = []
        while i < len(lines) and lines[i].strip() and not _RE_HEADING.match(lines[i]) \
              and not _RE_HR.match(lines[i]) and not _RE_TABLE_ROW.match(lines[i]) \
              and not _RE_FENCE_OPEN.match(lines[i]) and not _RE_COMMENT.match(lines[i]):
            para.append(lines[i])
            i += 1
        if para:
            tokens.append({"type": "paragraph", "text": "\n".join(para)})

    return tokens


# ---------------------------------------------------------------------------
# Code generator
# ---------------------------------------------------------------------------

def _table_code(token: dict) -> str:
    """Emit code that builds a DataFrame from the markdown table and shows it."""
    headers = token["headers"]
    rows    = token["rows"]
    lines   = []
    lines.append("_df = pd.DataFrame(")
    if rows:
        data_rows = "[" + ", ".join(
            "[" + ", ".join(f'"{c}"' for c in r) + "]" for r in rows
        ) + "]"
        lines.append(f"    {data_rows},")
    else:
        lines.append("    [],")
    col_str = "[" + ", ".join(f'"{h}"' for h in headers) + "]"
    lines.append(f"    columns={col_str},")
    lines.append(")")
    lines.append("st.dataframe(_df, use_container_width=True)")
    return "\n".join(lines)


def _chart_code(token: dict) -> str:
    """Emit chart code; falls back to sample data when no data source is set."""
    kind  = token["kind"]
    x     = token.get("x") or "x"
    y     = token.get("y") or "y"
    title = token.get("title") or f"{kind.title()} Chart"
    lines = []
    lines.append(f'st.subheader("{_escape(title)}")')
    # Use _data if previously loaded, else generate sample
    lines.append("_chart_df = _data if _data is not None else pd.DataFrame(")
    lines.append('    {"x": range(10), "y": [i**2 for i in range(10)]}')
    lines.append(")")
    if kind in ("bar",):
        lines.append(f'st.bar_chart(_chart_df, x="{x}" if "{x}" in _chart_df.columns else None, '
                     f'y="{y}" if "{y}" in _chart_df.columns else None)')
    elif kind in ("line",):
        lines.append(f'st.line_chart(_chart_df, x="{x}" if "{x}" in _chart_df.columns else None, '
                     f'y="{y}" if "{y}" in _chart_df.columns else None)')
    elif kind in ("area",):
        lines.append(f'st.area_chart(_chart_df, x="{x}" if "{x}" in _chart_df.columns else None, '
                     f'y="{y}" if "{y}" in _chart_df.columns else None)')
    elif kind in ("scatter",):
        lines.append("import plotly.express as px")
        lines.append(f'_fig = px.scatter(_chart_df, x="{x}", y="{y}", title="{_escape(title)}")')
        lines.append("st.plotly_chart(_fig, use_container_width=True)")
    else:
        lines.append("st.line_chart(_chart_df)")
    return "\n".join(lines)


def _filter_code(token: dict) -> str:
    col    = token["column"]
    widget = token.get("widget", "select")
    safe   = col.replace('"', '\\"')
    lines  = []
    lines.append(f'if _data is not None and "{safe}" in _data.columns:')
    if widget == "multi":
        lines.append(f'    _opts = _data["{safe}"].dropna().unique().tolist()')
        lines.append(f'    _sel  = st.multiselect("{_escape(col)}", _opts, default=_opts)')
        lines.append(f'    _data = _data[_data["{safe}"].isin(_sel)]')
    elif widget == "slider":
        lines.append(f'    _min, _max = float(_data["{safe}"].min()), float(_data["{safe}"].max())')
        lines.append(f'    _range = st.slider("{_escape(col)}", _min, _max, (_min, _max))')
        lines.append(f'    _data = _data[_data["{safe}"].between(*_range)]')
    else:  # select
        lines.append(f'    _opts = ["(All)"] + _data["{safe}"].dropna().unique().tolist()')
        lines.append(f'    _sel  = st.selectbox("{_escape(col)}", _opts)')
        lines.append(f'    if _sel != "(All)":')
        lines.append(f'        _data = _data[_data["{safe}"] == _sel]')
    lines.append("else:")
    lines.append(f'    st.warning("Filter column \\"{safe}\\" not found in data.")')
    return "\n".join(lines)


def generate(tokens: list[dict], title: str = "Dashboard") -> str:
    """Build the full Streamlit script as a string."""
    body_lines: list[str] = []

    col_vars: list[str] = []   # active column variable names
    col_idx  = 0               # which column we're currently writing into

    def emit(code: str) -> None:
        """Append code, indented into the current column if applicable."""
        if col_vars:
            indented = _indent(code)
            body_lines.append(f"with {col_vars[col_idx]}:")
            body_lines.append(indented)
        else:
            body_lines.append(code)

    for token in tokens:
        t = token["type"]

        if t == "heading":
            lvl  = token["level"]
            text = _escape(token["text"])
            fn   = {1: "st.title", 2: "st.header", 3: "st.subheader"}.get(lvl, "st.subheader")
            emit(f'{fn}("{text}")')

        elif t == "hr":
            emit("st.divider()")

        elif t == "paragraph":
            text = _escape(token["text"])
            emit(f'st.markdown("""{text}""")')

        elif t == "blockquote":
            text = _escape(token["text"])
            emit(f'st.info("""{text}""")')

        elif t == "code":
            lang = token["lang"] or "python"
            body = _escape(token["body"])
            emit(f'st.code("""{body}""", language="{lang}")')

        elif t == "image":
            src = _escape(token["src"])
            alt = _escape(token["alt"])
            emit(f'st.image("{src}", caption="{alt}")')

        elif t == "table":
            emit(_table_code(token))

        elif t == "metric":
            label = _escape(token["label"])
            value = _escape(token["value"])
            delta = token.get("delta")
            if delta is not None:
                emit(f'st.metric("{label}", "{value}", "{_escape(delta)}")')
            else:
                emit(f'st.metric("{label}", "{value}")')

        elif t == "data":
            path = _escape(token["path"])
            body_lines.append(f'_data = pd.read_csv("{path}")')

        elif t == "filter":
            emit(_filter_code(token))

        elif t == "chart":
            emit(_chart_code(token))

        elif t == "columns":
            n = token["n"]
            col_vars = [f"_col{i}" for i in range(n)]
            col_idx  = 0
            body_lines.append(f'{", ".join(col_vars)} = st.columns({n})')

        elif t == "endcolumns":
            col_vars = []
            col_idx  = 0

        # Advance column index after each emit so content alternates across columns
        if col_vars and t not in ("columns", "endcolumns", "data"):
            col_idx = (col_idx + 1) % len(col_vars)

    script = textwrap.dedent(f"""\
        # Auto-generated Streamlit dashboard
        # Source: tableau_to_streamlit.py
        import streamlit as st
        import pandas as pd

        st.set_page_config(page_title="{_escape(title)}", layout="wide")

        _data = None  # populated by <!-- data: path --> annotations

        """)
    script += "\n".join(body_lines) + "\n"
    return script


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def convert(input_path: Path, output_path: Path) -> None:
    md_text = input_path.read_text(encoding="utf-8")
    tokens  = tokenise(md_text)

    # Use first H1 as dashboard title, fall back to filename
    title = next(
        (t["text"] for t in tokens if t["type"] == "heading" and t["level"] == 1),
        input_path.stem.replace("_", " ").title()
    )

    script = generate(tokens, title)
    output_path.write_text(script, encoding="utf-8")
    print(f"Written: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a Tableau-style markdown file to a Streamlit dashboard script."
    )
    parser.add_argument("input", type=Path, help="Path to the input .md file")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="Output .py file (default: <input>_dashboard.py)")
    parser.add_argument("--run", action="store_true",
                        help="Launch the generated dashboard with `streamlit run` after conversion")
    args = parser.parse_args()

    if not args.input.exists():
        sys.exit(f"Error: file not found: {args.input}")

    output = args.output or args.input.with_name(args.input.stem + "_dashboard.py")
    convert(args.input, output)

    if args.run:
        import subprocess
        subprocess.run(["streamlit", "run", str(output)], check=True)


if __name__ == "__main__":
    main()
