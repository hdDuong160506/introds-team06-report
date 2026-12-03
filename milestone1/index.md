# Milestone 1: Data Crawling

## Objective and Workflow

Milestone 1 focuses on collecting paper metadata, source files,
and reference metadata from arXiv and Semantic Scholar.

The arXiv stage identifies assigned publications and their versions, downloads
the sources, retains `.tex`/`.bib`, and writes resumable checkpoints. The
Semantic Scholar stage reads publication metadata from those checkpoints and
retrieves the references cited by each publication. Matching references against
BibTeX entries is a later milestone.

```text
Assigned arXiv IDs
    -> arXiv metadata + versioned .tex/.bib sources + checkpoints
    -> Semantic Scholar reference metadata + per-publication cache
    -> papers / references working tables + validation and measurements
```

A publication is identified by its base arXiv ID; `v1`, `v2`, and subsequent
revisions are versions of that publication. References are associated with the
citing publication's base ID. The cited publication may be outside the group's
assigned ranges.

## Reading the Results

The results address three questions: how much of the assigned corpus was
collected, what the reference pool contains, and where execution time and
storage were spent. The methods pages explain the code responsible for those
results; the analysis connects numerical observations to their interpretation and counting units.

- A **publication** is a base arXiv ID. Its revisions are **versions**; a
  publication marked `ok` does not by itself prove that every version has TeX.
- A **reference occurrence** belongs to a citing publication. The same work
  cited by two publications contributes two relations.
- A **cache hit** reuses a saved reference list. A successful rerun status can
  therefore include results that were not fetched anew in that run.
- The five assigned ranges are groups of inputs, not independent repeated
  benchmark trials or a random sample of all arXiv.

## Report Structure

This milestone report includes:

- [arXiv Crawler Implementation](implementation.md): discovery, source extraction,
  request handling, checkpoints and recovery.
- [Semantic Scholar References](semantic_scholar.md): API requests, local records,
  cache, table construction and validation.
- [Statistics](statistics.ipynb): publication and version outcomes, source sizes
  before/after filtering, reference coverage and validation across five ranges.
- [Performance](performance.ipynb): historical crawl/recovery measurements and
  the 500-ID, empty-cache pipeline benchmark, including RAM and disk.

## Data Sources and Reproducible Figures

The reference analysis reconciles 25,000 crawl records with the corresponding
metrics and export validation counts across the five ranges. Version counts
are reconciled using publication metadata, M2 exports, and per-version status
files in two arXiv checkpoints.

The analysis distinguishes measurements of the 25,000-ID corpus, cache-heavy
reference reruns, and a 500-ID benchmark with empty caches. Each measurement
specifies its counting units, cache conditions, and scope.

The notebooks generate charts, supporting tables, totals, and ratios from the
[analysis data](data/reported_results.json) during book compilation.
