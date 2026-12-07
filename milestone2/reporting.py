"""Build M2 figures and tables from the verified benchmark exports."""
import csv
import json
from pathlib import Path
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
        if not 0 < r['parser_wall_sec'] <= r['runner_wall_sec']:
            raise ValueError('Invalid parser or runner interval')
        if r['n_publications'] <= 0:
            raise ValueError('Invalid publication denominator')
        if not r['qa_passed'] or r['hierarchy_edges_checked'] != r['n_hierarchy_edges']:
            raise ValueError('Range validation did not cover the hierarchy output')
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
    for key, name, color in [('n_versions_parsed', 'Parsed', COLORS['blue']), ('n_versions_empty', 'No usable source', COLORS['gray']), ('n_versions_partial', 'Partial', COLORS['orange']), ('n_versions_failed', 'Failed', COLORS['red'])]:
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
    needs_review = sum(r['detailed_statuses'].get('PARSED_NEEDS_REVIEW', 0) for r in rows)
    analysis(
        f"The exports account for {n:,} versions of {publications:,} distinct publications. Parsed versions represent {percent(total(rows, 'n_versions_parsed'), n)} of the recorded versions, including {needs_review:,} versions marked as parsed with a review flag.",
        f"An average publication has {n / publications:.3f} recorded versions. The parsed rate measures processing coverage. Review flags identify content that may need closer inspection.",
    )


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
    output = [[
        f"Range {r['range']}", f"{r['parser_wall_sec']:,.3f}", f"{r['parser_wall_sec']/r['n_publications']:.4f}",
        f"{r['runner_wall_sec']:,.3f}", f"{r['peak_tree_rss_bytes']/2**20:.2f}", f"{r['saved_output_bytes']/2**20:.2f}",
    ] for r in rows]
    table(['Range', 'Parser time (s)', 'Parser time / paper (s)', 'Runner time (s)',
           'Peak tree RSS (MiB)', 'Saved output (MiB)'], output)


def runtime_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, ax = plt.subplots(figsize=(9, 4))
    positions = list(range(len(rows)))
    for offset, key, name, color in [
        (-.18, 'parser_wall_sec', 'Parser', COLORS['blue']),
        (.18, 'runner_wall_sec', 'Runner', COLORS['teal']),
    ]:
        bars = ax.bar([x + offset for x in positions], [r[key]/60 for r in rows], .34, label=name, color=color)
        annotate(ax, bars, lambda n: f'{n:.1f}', size=9)
    ax.set(xticks=positions, xticklabels=labels(rows), ylabel='Wall time (minutes)', title='Wall time for 5,000 publications per range')
    ax.legend(frameon=False)
    ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-performance-runtime', 'Parser and runner wall times for the five independent ranges.')


def resources_chart(data):
    rows = data['ranges']
    plt = chart_style()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, key, unit, title in [
        (axes[0], 'peak_tree_rss_bytes', 'Tree RSS (MiB)', 'Sampled peak process-tree RAM'),
        (axes[1], 'saved_output_bytes', 'Saved output (MiB)', 'Final saved output directories'),
    ]:
        bars = ax.bar(labels(rows), [r[key]/2**20 for r in rows], color=COLORS['blue'], width=0.6)
        annotate(ax, bars, lambda n: f'{n:.1f}')
        ax.set(ylabel=unit, title=title)
        ax.grid(axis='y', alpha=0.2)
    fig.tight_layout()
    finish_figure(fig, 'm2-performance-resources', 'Sampled process-tree RAM peaks and final saved output sizes by range.')


def ram_trace_chart(data):
    folder = Path(__file__).parent / 'data'
    with (folder / 'ram_samples.csv').open(encoding='utf-8', newline='') as stream:
        samples = list(csv.DictReader(stream))
    plt = chart_style()
    fig, axes = plt.subplots(3, 2, figsize=(10, 7.2), sharex=True, sharey=True, layout='constrained')
    for ax, row in zip(axes.flat, data['ranges']):
        points = [p for p in samples if int(p['range']) == row['range']]
        elapsed = [float(p['elapsed_sec'])/60 for p in points]
        rss = [int(p['rss_bytes']) for p in points]
        if len(rss) != row['rss_samples'] or max(rss) != row['peak_tree_rss_bytes'] or sum(rss) != row['sum_sampled_rss_bytes']:
            raise ValueError('RSS samples do not match the recorded range summary')
        ax.plot(elapsed, [value/2**20 for value in rss], color=COLORS['blue'], linewidth=1)
        ax.set(title=f"Range {row['range']}", ylim=(0, 500))
        ax.tick_params(labelbottom=True)
        ax.grid(axis='y', alpha=.2)
    axes.flat[-1].set_visible(False)
    fig.supxlabel('Runner elapsed time (minutes)')
    fig.supylabel('Process-tree RSS (MiB)')
    finish_figure(fig, 'm2-performance-ram-traces', 'Process-tree RSS over runner time on a shared scale for the five ranges.')


def performance_analysis(data):
    rows = data['ranges']
    parser = total(rows, 'parser_wall_sec')
    runner = total(rows, 'runner_wall_sec')
    papers = total(rows, 'n_publications')
    analysis(
        f"Parser wall time sums to {parser:,.3f} seconds ({parser/3600:.3f} hours), or {parser/papers:.4f} seconds per input publication. Runner wall time sums to {runner:,.3f} seconds ({runner/3600:.3f} hours), or {runner/papers:.4f} seconds per input publication.",
        'Each total adds five separately measured intervals for the same stage. Range workloads differ in source size and structure.',
    )


def resource_analysis(data):
    rows = data['ranges']
    peak = max(r['peak_tree_rss_bytes'] for r in rows) / 2**20
    avg = total(rows, 'sum_sampled_rss_bytes') / total(rows, 'rss_samples') / 2**20
    analysis(
        f"The largest sampled process-tree RSS is {peak:.2f} MiB. Mean RSS across {total(rows, 'rss_samples'):,} samples is {avg:.2f} MiB.",
        f"Final saved directories total {total(rows, 'saved_output_bytes')/2**30:.3f} GiB. ZIP bundles total {total(rows, 'zip_bytes')/2**30:.3f} GiB, and the three uncompressed tables total {total(rows, 'output_bytes')/2**30:.3f} GiB.",
        'The directory and ZIP totals describe separate storage representations of the outputs. RSS is sampled during the runner interval and may miss brief peaks.',
    )


def issue_table(data):
    descriptions = {
        'html_saved_as_tex': 'Checkpoint main.tex contained HTML',
        'tex_without_documentclass': 'Checkpoint TeX had no documentclass declaration',
    }
    table(['Publication', 'Version', 'Checkpoint finding'], [
        [r['arxiv_id'], r['version'], descriptions[r['checkpoint_finding']]]
        for r in data['unparseable_versions']
    ])


def transition_analysis(data):
    changes = data['outcome_transitions']
    analysis(
        f"The same publication and version IDs were present in both exports. Of the previously partial versions, {changes['partial_to_parsed']} became parsed, while {changes['parsed_to_partial']} previously parsed versions became partial.",
        f"The rerun classified {changes['failed_to_empty']} previously failed versions as having no usable M1 source. Their source directories were still absent.",
    )


def include_cases_table(data):
    table(['Publication', 'Inspected versions', 'Earlier observation', 'Rerun result'], [
        [r['arxiv_id'], ', '.join(map(str, r['versions'])), r['earlier_finding'], r['rerun_result']]
        for r in data['checked_include_cases']
    ])


def quality_table(data):
    rows = data['ranges']
    reasons = data['review_reasons']
    categories = {
        'bibliography_metadata_review': 'Bibliography metadata',
        'unresolved_citation_keys': 'Unresolved citation keys',
        'unrepresented_headings': 'Unrepresented source headings',
        'missing_includes': 'Unresolved includes',
        'root_coverage_review': 'Root coverage',
        'very_short_source': 'Very short source',
    }
    ordered = sorted(reasons, key=reasons.get, reverse=True)
    table(['Review flag', 'Counting unit', 'Count'], [
        [categories[key], 'Publication' if key == 'unresolved_citation_keys' else 'Version', integer(reasons[key])]
        for key in ordered
    ])
    analysis(
        f"All {len(rows)} ranges passed structural validation, with {total(rows, 'hierarchy_edges_checked'):,} hierarchy edges checked. The content audit produced {total(rows, 'semantic_review_count'):,} review records.",
        'Citation-key flags are counted once per publication. Other flags are counted per version. A record can carry several flags, so the reason counts can overlap.',
    )
