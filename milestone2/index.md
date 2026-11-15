# Milestone 2: Hierarchical Parsing and Standardization

Milestone 2 transforms the LaTeX sources collected in Milestone 1 into a structured representation for each publication and its versions. The implementation gathers the files on the compilation path, constructs a document hierarchy, normalizes element content, and consolidates references and repeated elements across versions.

The implementation described here is the `main` branch of the [group's code repository, pinned at commit `21240c2`](https://github.com/tuandatedu/arXir_project/tree/21240c2c4c5f9d682a9df937cc75ff19720817d6/src/m2_parsing). This branch includes the earlier hierarchy implementation and the subsequent standardization and output pipeline.

## Processing workflow

1. Enumerate the local versions of each publication and inspect their M1 status.
2. Identify the root source and recursively expand its included files.
3. Parse the expanded source into headings, paragraphs, lists, sentences, formulas, and figures.
4. Extract bibliography entries, consolidate duplicate references, and rewrite citation keys.
5. Normalize element content, remove empty nodes, and share identifiers for matching content.
6. Write the publication's elements, version-specific parent relations, and unified bibliography.

The [hierarchical parsing chapter](hierarchical_parsing.md) explains source gathering and tree construction. The [standardization chapter](standardization.md) explains cleanup, reference handling, deduplication, and the output schemas.

The [statistics](statistics.ipynb) and [performance](performance.ipynb) chapters present the exported results of five runs covering 25,000 publication IDs. Their figures and tables are generated from reconciled per-range exports during book compilation. The team confirms that two operators used the same M2 codebase, with ranges 1-2 and 3-5 run separately. Original revision labels remain in the source metadata and are not used to infer different implementations.

## Output and downstream use

The working output consists of three JSONL tables: `elements`, `hierarchy`, and `bibtex`. A shared element store reduces repeated content, while version-specific edges retain the parent relations of each version. The bibliography contains references extracted from the publication's own source; Semantic Scholar references collected in M1 remain a separate input for reference matching in M3.

The [M2 statement](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/parsing/) defines these tables and the parsing and standardization requirements.
