# Calibration version eval-c3 (December 2026)

A calibration version of the release 1.0 prompt, on the `evaluation` branch only. `main` stays at release 1.0.

- **Built from:** eval-c2 (commit b527245), by `build_eval_c3.py` (checked edits).
- **PubMed tools:** from eval-c3 both arms (STIR-L4 and the same model without it) use the date-capped PubMed
  server in `eval/tools/capped_pubmed_mcp.py`, version 2. It adds five tools to search, fetch and MeSH lookup:
  similar articles, references of a record, MeSH expansion (narrower headings and the substances with a
  pharmacological action), term frequencies across a set of records, and a block audit of a string against a test
  set. Every tool is bounded by the review's last search date and blocks the review's own record.
- **Evidence:** group 1 on eval-c2 (0 of 5 passed). A block-by-block test of every string against the reports it
  missed showed the causes below.
- **Testing:** fail fast. eval-c3 is run first on 2 reviews; all 5 are run only if both pass.
- **Generality:** the edits contain no term, condition or study from any review in the evaluation.

| Issue seen in group 1 (eval-c2) | Edit |
|---|---|
| Test sets of 4 to 11 records were taken from STIR-L4's own searches, so every string found its whole test set while finding 6% to 74% of the reports the review's own search finds. | Step 8 (d): the test set is built before the string and independently of it (known studies, included studies of earlier reviews from their reference lists, similar articles), at least 10 records, sources given, confirmed by a member; terms chosen from its most frequent headings and words. |
| A broad population block lost every included report in one review, and an unrequired qualifier (a route of administration) lost 11 in another. | Step 8 (a): AND a concept only if the test-set records name it; broad populations go to screening; no qualifier the criteria do not require. |
| A category block ("medication", "drug") lost 25 of 29 missed reports, because the trials name the drug. | Step 8 (c): use a tool for narrower headings and pharmacological-action members; search a drug class by its pharmacological-action term and its members. |
| Counts and ratios were worked out "by my own arithmetic, not by code". | Step 8 (e): counts and ratios come from a tool, for example the block audit. |

## eval-c3.1: tool fix only (no prompt change)

In the first eval-c3 runs the references tool returned no records in all 11 calls: PubMed links reference lists for
few older records. Version 2.1 of the PubMed server falls back to OpenAlex's list of cited works, mapped to PMIDs and
bounded by the same date. The prompt is unchanged from eval-c3.

## eval-c3.2: tool fix only (no prompt change)

In the eval-c3.1 statins run, NCBI returned intermittent "502 Server Error" pages, which the E-utilities client
passed on as results, so two block audits failed. Version 2.2 retries such pages (up to 7 attempts with growing
pauses). The run was stopped and set aside; the prompt is unchanged from eval-c3.
