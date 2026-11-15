"""Build M2 figures and derived commentary from reconciled Drive exports."""
import csv
import json
from pathlib import Path
from IPython.display import Markdown, display
from milestone1.reporting import COLORS, analysis, chart_style, finish_figure, integer, percent, table


def total(rows, key):
    return sum(row[key] for row in rows)


def load_results():
    folder = Path(__file__).parent / 'data'
    data = json.loads((folder / 'reported_results.json').read_text(encoding='utf-8'))
    rows = data['ranges']
    if [r['range'] for r in rows] != list(range(1, 6)):
        raise ValueError('Expected five ordered ranges')
    for r in rows:
        if r['n_versions_total'] != sum(r[k] for k in ('n_versions_parsed', 'n_versions_empty', 'n_versions_partial', 'n_versions_failed')):
            raise ValueError('Version outcomes do not account for every version')
        b = r['benchmark']
        if r['end_to_end_sec'] != b['parser_wall_sec'] or r['peak_rss_bytes'] != b['peak_ram_bytes'] or r['output_bytes'] != b['tables_uncompressed_bytes']:
            raise ValueError('Metrics and benchmark disagree')
        if r['n_publications'] != b['n_publications'] or r['n_publications'] <= 0:
            raise ValueError('Invalid publication denominator')
        if abs(b['avg_sec_per_publication'] - b['parser_wall_sec'] / r['n_publications']) > 1e-9:
            raise ValueError('Average wall time is inconsistent')
    with (folder / 'version_coverage.csv').open(encoding='utf-8', newline='') as stream:
        coverage = list(csv.DictReader(stream))
    if len(coverage) != total(rows, 'n_publications') or len({r['arxiv_id'] for r in coverage}) != len(coverage):
        raise ValueError('Publication coverage IDs are incomplete or overlap')
    mapping = {'n_versions': 'n_versions_total', 'n_parsed': 'n_versions_parsed', 'n_empty': 'n_versions_empty', 'n_partial': 'n_versions_partial', 'n_failed': 'n_versions_failed'}
    for r in rows:
        group = [c for c in coverage if int(c['range']) == r['range']]
        if len(group) != r['n_publications'] or any(sum(int(c[k]) for c in group) != r[field] for k, field in mapping.items()):
            raise ValueError('Coverage CSV does not match range totals')
    return data


def labels(rows):
    return [f"Range {r['range']}" for r in rows]


def annotate(ax, bars, formatter, size=10):
    for bar in bars:
        ax.annotate(formatter(bar.get_height()), (bar.get_x() + bar.get_width() / 2, bar.get_height()), xytext=(0, 5), textcoords='offset points', ha='center', va='bottom', fontsize=size)
    ax.margins(y=0.17)


def coverage_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), gridspec_kw={'width_ratios': [1.3, 1]})
    bottom = [0.0] * len(rows)
    for key, name, color in [('n_versions_parsed', 'Parsed', COLORS['blue']), ('n_versions_empty', 'Empty from M1', COLORS['gray']), ('n_versions_partial', 'Partial', COLORS['orange']), ('n_versions_failed', 'Failed', COLORS['red'])]:
        heights = [100 * r[key] / r['n_versions_total'] for r in rows]
        axes[0].bar(labels(rows), heights, bottom=bottom, label=name, color=color)
        bottom = [a + b for a, b in zip(bottom, heights)]
    axes[0].set(ylabel='Share of recorded versions (%)', ylim=(0, 105), title='All recorded version outcomes')
    axes[0].legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    x = list(range(len(rows)))
    for offset, key, name, color in [(-0.19, 'n_versions_partial', 'Partial', COLORS['orange']), (0.19, 'n_versions_failed', 'Failed', COLORS['red'])]:
        bars = axes[1].bar([p + offset for p in x], [r[key] for r in rows], 0.36, color=color, label=name)
        annotate(axes[1], bars, lambda n: str(int(n)))
    axes[1].set(xticks=x, xticklabels=labels(rows), ylabel='Versions (count)', title='Partial and failed versions')
    axes[1].legend(frameon=False)
    for ax in axes:
        ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-statistics-version-outcomes', 'Recorded M2 version outcome shares and expanded partial/failed counts for five ranges.')


def statistics_table(data):
    rows = data['ranges']
    keys = ('n_publications', 'n_versions_total', 'n_versions_parsed', 'n_versions_empty', 'n_versions_partial', 'n_versions_failed')
    output = [[f"Range {r['range']}", *[integer(r[k]) for k in keys], percent(r['n_versions_parsed'], r['n_versions_total'])] for r in rows]
    output.append(['Overall', *[integer(total(rows, k)) for k in keys], percent(total(rows, 'n_versions_parsed'), total(rows, 'n_versions_total'))])
    table(['Range', 'Publications', 'Versions', 'Parsed', 'Empty', 'Partial', 'Failed', 'Parsed / all versions'], output)


def statistics_analysis(data):
    rows = data['ranges']
    n = total(rows, 'n_versions_total')
    publications = total(rows, 'n_publications')
    analysis(f"The exports account for {n:,} versions of {publications:,} distinct publications: {total(rows, 'n_versions_parsed'):,} parsed, {total(rows, 'n_versions_empty'):,} empty, {total(rows, 'n_versions_partial'):,} partial, and {total(rows, 'n_versions_failed'):,} failed. Parsed versions represent {percent(total(rows, 'n_versions_parsed'), n)} of all recorded versions.", f"An average publication has {n / publications:.3f} recorded versions. {total(rows, 'publications_without_recorded_failed_or_partial'):,} publications have no recorded failed or partial version; that category can include expected empty M1 versions.", 'These are recorded processing outcomes, not an estimate of semantic extraction accuracy. Partial/failed reasons remain separate from expected no-TeX records.')


def versions_chart(data):
    values = data['publication_version_histogram']
    plt = chart_style()
    fig, ax = plt.subplots(figsize=(10, 4))
    bars = ax.bar([str(r['versions']) for r in values], [r['publications'] for r in values], color=COLORS['blue'])
    ax.set_yscale('log')
    ax.set(xlabel='Recorded versions per publication', ylabel='Publications (log scale)', title='Version coverage across publications')
    for bar in bars:
        ax.annotate(f'{int(bar.get_height()):,}', (bar.get_x() + bar.get_width()/2, bar.get_height()), xytext=(0, 5), textcoords='offset points', ha='center', fontsize=10)
    ax.set_ylim(0.7, max(r['publications'] for r in values) * 4)
    ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-statistics-versions-per-publication', 'Publication counts by number of recorded versions, with a logarithmic count axis.')


def reduction_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    x = list(range(len(rows)))
    specs = [('n_elements_before_dedup', 'n_elements_after_dedup', 1e6, 'Elements (millions)', 'Elements before and after processing'), ('n_bib_before', 'n_bib_after', 1e3, 'Entries (thousands)', 'Reference consolidation')]
    for ax, (before, after, scale, unit, title) in zip(axes, specs):
        for offset, key, label, color in [(-0.19, before, 'Before', COLORS['blue']), (0.19, after, 'After', COLORS['teal'])]:
            bars = ax.bar([p + offset for p in x], [r[key] / scale for r in rows], 0.36, color=color, label=label)
            annotate(ax, bars, lambda n: f'{n:.1f}', size=9)
        ax.set(xticks=x, xticklabels=labels(rows), ylabel=unit, title=title)
        ax.legend(frameon=False)
        ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-statistics-before-after', 'Element counts before/after cleanup and sharing, and reference counts before/after consolidation.')


def reduction_analysis(data):
    rows = data['ranges']
    eb, ea, bb, ba = [total(rows, k) for k in ('n_elements_before_dedup', 'n_elements_after_dedup', 'n_bib_before', 'n_bib_after')]
    table(['Component', 'Before', 'After', 'Difference', 'Reduction / before'], [['Elements', integer(eb), integer(ea), integer(eb-ea), percent(eb-ea, eb)], ['Reference entries', integer(bb), integer(ba), integer(bb-ba), percent(bb-ba, bb)]])
    analysis(f"The recorded element count changes from {eb:,} to {ea:,}; reference entries change from {bb:,} to {ba:,}.", 'Shared element storage and consolidated bibliography rows reduce repeated records, while cleanup also removes empty nodes. These measurements describe the output of the recorded processing runs.', 'The element difference combines multiple transformations; it is not an isolated cross-version deduplication rate. Reference consolidation counts do not quantify false merges or missed duplicates.')


def performance_table(data):
    rows = data['ranges']
    output = [[f"Range {r['range']}", f"{r['end_to_end_sec']:,.3f}", f"{r['end_to_end_sec']/r['n_publications']:.4f}", f"{r['peak_rss_bytes']/2**20:.1f}", f"{r['output_bytes']/2**30:.3f}"] for r in rows]
    table(['Range', 'Parser wall time (s)', 'Wall time/publication (s)', 'Peak RAM (MiB)', 'Current tables (GiB)'], output)


def runtime_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.bar(labels(rows), [r['end_to_end_sec']/60 for r in rows], color=COLORS['blue'], width=0.6)
    annotate(ax, bars, lambda n: f'{n:.2f} min')
    ax.set(ylabel='Parser wall time (minutes)', title='Full-range parser runtime: 5,000 publications per range')
    ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-performance-runtime', 'Original full-range parser wall time for the five independently measured ranges.')


def resources_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, key, divisor, unit, title, fmt in [(axes[0], 'peak_rss_bytes', 2**20, 'Reported peak RAM (MiB)', 'Original full-range peak RAM', lambda n: f'{n:.1f}'), (axes[1], 'output_bytes', 2**30, 'Current tables (GiB)', 'Current uncompressed output size', lambda n: f'{n:.3f}')]:
        bars = ax.bar(labels(rows), [r[key]/divisor for r in rows], color=COLORS['blue'], width=0.6)
        annotate(ax, bars, fmt)
        ax.set(ylabel=unit, title=title)
        ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-performance-resources', 'Reported original-run peak RAM and current three-table output sizes by range; output sizes include retry merges for ranges 1-2.')


def performance_analysis(data):
    rows = data['ranges']
    wall = total(rows, 'end_to_end_sec')
    analysis(f"The five measured range intervals sum to {wall:,.3f} seconds ({wall/3600:.3f} hours), or {wall/total(rows, 'n_publications'):.4f} seconds per input publication when weighted by input count. The largest reported range peak is {max(r['peak_rss_bytes'] for r in rows)/2**20:.1f} MiB. Current uncompressed outputs total {total(rows, 'output_bytes')/2**30:.3f} GiB.", 'These aggregates summarize independent full-range runs. Peak memory is the maximum of the reported peaks, rather than their sum.', 'The summed intervals do not measure one uninterrupted run across all ranges and exclude subsequent targeted retries. The ranges have different source workloads, so runtime differences do not isolate an optimization effect.')


def show_sources(data):
    lines = []
    for row in data['ranges']:
        files = [f for f in data['sources']['files'] if f['range'] == row['range']]
        links = {f['name']: f['url'] for f in files}
        lines.append(f"- Range {row['range']}: [metrics]({links['metrics_m2.json']}), [benchmark]({links['benchmark_summary.json']}), [retry report]({links['retry_report.json']}).")
    display(Markdown('\n'.join(lines)))


def source_audit_table(data):
    review = data['source_review']
    findings = review['failed_findings']
    if sum(findings.values()) != total(data['ranges'], 'n_versions_failed'):
        raise ValueError('Source audit does not account for the recorded failed versions')
    descriptions = {
        'm1_extraction_file_size_limit': 'M1 version records report an oversized TeX/BibTeX file; the retained source directory is absent.',
        'publication_zip_error_no_version_source': 'The supplied publication checkpoint reports BadZipFile; the requested version source directory is absent.',
        'html_saved_as_tex': 'The retained main.tex contains HTML rather than a LaTeX document.',
        'tex_without_documentclass': 'The retained TeX uses no documentclass declaration; the root detector does not accept it.',
    }
    table(['Finding in supplied checkpoint', 'Recorded failed versions'], [[descriptions[key], count] for key, count in findings.items()])


def followup_audit_table(data):
    followup = data['source_review']['follow_up']
    if len(followup['cases']) != followup['scope']['publications']:
        raise ValueError('Follow-up scope does not match case records')
    table(['Publication', 'Inspected versions', 'Finding', 'Evidence and scope'], [[r['arxiv_id'], ', '.join(map(str, r['versions'])), r['finding'], r['evidence']] for r in followup['cases']])
