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

The team's December report, `M1_superultraFINAL.docx`, supplies the source-size
estimates and the **3 December 2026** benchmark on 500 IDs. Semantic Scholar
corpus results use the **23-24 November 2026** metrics and crawl-record CSVs
from the [M1 Drive folder](https://drive.google.com/drive/folders/1mvBEsxER4aSZtKlflo4jcaH7stw5iQEJ).
All 25,000 records were reconciled with their metrics. Validation counts also
agree across the five ranges. Range 3 has a separate validation run identifier.
Version accounting uses the supplied M2 counts and the per-version status files
in two inspected arXiv checkpoints.

The arXiv crawler description follows
[code revision 99299b8](https://github.com/tuandatedu/arXir_project/tree/99299b8cd1d071214133c8878b7a60b77ef853a5).
The [Semantic Scholar chapter](semantic_scholar.md) documents the later export
format. The 25,000-ID corpus, cache-heavy reference reruns and 500-ID benchmark
each have their own measurements and workload.

Notebook code reads the [reported data and provenance](data/reported_results.json) and generates the
charts, supporting tables, totals and ratios during book compilation. The
analysis retains each stage's counting units, cache state and measurement scope.
