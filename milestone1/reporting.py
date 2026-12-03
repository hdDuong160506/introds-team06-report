"""Build-time figures and tables from reported M1 aggregates, without API calls."""
from decimal import Decimal
from html import escape
import json
from pathlib import Path


def load_results():
    path = Path(__file__).parent / "data" / "reported_results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    arxiv = data["arxiv"]["ranges"]
    s2 = data["semantic_scholar"]["ranges"]
    if [r["range"] for r in arxiv] != [1, 2, 3, 4, 5]:
        raise ValueError("Expected five ordered arXiv ranges")
    if [r["range"] for r in s2] != [1, 2, 3, 4, 5]:
        raise ValueError("Expected five ordered Semantic Scholar ranges")
    for row in arxiv:
        if sum(row[k] for k in ("ok", "error", "no_tex", "not_found")) != row["assigned"]:
            raise ValueError("arXiv status counts do not cover assigned IDs")
        if row["metadata"] > row["assigned"]:
            raise ValueError("Metadata count exceeds assigned IDs")
        if row["recorded_version_array_entries"] > row["expected_versions"]:
            raise ValueError("Recorded version arrays exceed metadata-expected versions")
    for row in s2:
        if sum(row[k] for k in ("ok", "not_indexed", "failed", "invalid_id")) != row["input_papers"]:
            raise ValueError("Semantic Scholar status counts do not cover inputs")
        if not 0 <= row["cache_hits"] <= row["ok"]:
            raise ValueError("Cache counts are inconsistent")
        if not 0 <= row["refs_with_arxiv"] <= row["refs_total"]:
            raise ValueError("Reference counts are inconsistent")
    versions = data["arxiv"]["version_accounting"]
    expected = total(arxiv, "expected_versions")
    if sum(versions["reconciled_statuses"].values()) != expected:
        raise ValueError("Reconciled version statuses do not cover expected versions")
    if sum(versions["recorded_statuses"].values()) != total(arxiv, "recorded_version_array_entries"):
        raise ValueError("Original version counts do not match publication arrays")
    additions = {status: 0 for status in versions["recorded_statuses"]}
    for evidence in versions["evidence"]:
        for status in evidence["version_files"].values():
            additions[status] += 1
    if any(versions["recorded_statuses"][s] + additions[s] != versions["reconciled_statuses"][s]
           for s in additions):
        raise ValueError("Version reconciliation disagrees with inspected per-version files")
    bench = data["benchmark_100_ids"]
    if sum(bench["final_directory_bytes"].values()) != bench["final_disk_bytes"]:
        raise ValueError("Diagnostic final directory sizes do not sum to the total")
    if abs(sum(p["seconds"] for p in bench["phases"]) - bench["overall_seconds"]) > 0.02:
        raise ValueError("Diagnostic phase times disagree beyond reported rounding")
    if sum(b["input_ids"] for b in bench["batches"]) != bench["input_ids"]:
        raise ValueError("Diagnostic batches do not cover the input window")
    for batch in bench["batches"]:
        if sum(batch[k] for k in ("ok", "no_tex", "discovery_errors")) != batch["input_ids"]:
            raise ValueError("Diagnostic batch outcomes do not cover its inputs")
    bs2 = bench["semantic_scholar"]
    if bs2["input_papers"] != sum(b["ok"] + b["no_tex"] for b in bench["batches"]):
        raise ValueError("Diagnostic S2 workload disagrees with arXiv metadata availability")
    if bs2["ok"] + bs2["failed"] + bs2["not_indexed"] != bs2["input_papers"]:
        raise ValueError("Diagnostic S2 outcomes do not cover its inputs")
    benchmark = data["benchmark_500_ids"]
    if benchmark["batches"] * benchmark["batch_size"] != benchmark["input_ids"]:
        raise ValueError("December benchmark batches do not cover its input window")
    if abs(sum(p["seconds"] for p in benchmark["phases"]) - benchmark["overall_seconds"]) > 0.02:
        raise ValueError("December benchmark phase times disagree beyond rounding")
    for stage, statuses in (
        ("arxiv", ("ok", "no_tex", "error")),
        ("semantic_scholar", ("ok", "failed", "not_indexed")),
    ):
        if sum(benchmark[stage][key] for key in statuses) != benchmark["input_ids"]:
            raise ValueError(f"December benchmark {stage} outcomes do not cover its inputs")
    return data


def total(rows, key):
    return sum(row[key] for row in rows)


def integer(value):
    return f"{value:,}"


def percent(numerator, denominator, places=2):
    if not denominator:
        return "Not available"
    value = Decimal(str(numerator)) * 100 / Decimal(str(denominator))
    return f"{value:.{places}f}%"


def seconds(value):
    h, m, s = map(int, value.split(":"))
    return h * 3600 + m * 60 + s


def hms(value):
    return f"{value // 3600:02d}:{value % 3600 // 60:02d}:{value % 60:02d}"


COLORS = {
    "blue": "#2563A6", "teal": "#008578", "orange": "#D98B00",
    "red": "#BF3F49", "gray": "#94A3B8", "purple": "#7354A6",
}


def chart_style():
    """Use a consistent, readable style for exported scientific figures."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11,
        "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.labelsize": 11, "axes.spines.top": False,
        "axes.spines.right": False, "axes.axisbelow": True,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "svg.fonttype": "none",
    })
    return plt


def finish_figure(fig, name, description):
    """Embed a generated PNG and also export PNG/SVG copies under _build."""
    from io import BytesIO
    import matplotlib.pyplot as plt
    from IPython.display import Image, display

    output = Path(__file__).resolve().parents[1] / "_build" / "report-figures"
    output.mkdir(parents=True, exist_ok=True)
    png = BytesIO()
    fig.savefig(png, format="png", dpi=180, bbox_inches="tight")
    (output / f"{name}.png").write_bytes(png.getvalue())
    fig.savefig(output / f"{name}.svg", bbox_inches="tight",
                metadata={"Title": name.replace("-", " "), "Description": description})
    display(Image(data=png.getvalue(), width=960),
            metadata={"image/png": {"alt": description}})
    plt.close(fig)


def analysis(observation, interpretation, scope=None):
    """Generate result commentary from the same aggregates as each figure."""
    from IPython.display import HTML, display

    paragraphs = []
    for label, value in (("Observation", observation),
                         ("Interpretation", interpretation),
                         ("Scope", scope)):
        if value:
            paragraphs.append(f"<p><strong>{label}.</strong> {escape(value)}</p>")
    display(HTML("\n".join(paragraphs)))


def table(headers, rows):
    """Generate an accessible HTML table as a build-time notebook output."""
    from IPython.display import HTML, display

    th = 'style="padding:0.6em;border:1px solid #94a3b8;text-align:left"'
    td = 'style="padding:0.6em;border:1px solid #94a3b8;text-align:left;vertical-align:top"'
    output = ['<div style="overflow-x:auto;margin:1em 0"><table style="border-collapse:collapse;font:inherit">',
              '<thead><tr>' + ''.join(f'<th scope="col" {th}>{escape(str(h))}</th>' for h in headers) + '</tr></thead><tbody>']
    for row in rows:
        if len(row) != len(headers):
            raise ValueError("Table row has an unexpected number of columns")
        output.append('<tr>' + ''.join(f'<td {td}>{escape(str(value))}</td>' for value in row) + '</tr>')
    output.append('</tbody></table></div>')
    display(HTML(''.join(output)))
