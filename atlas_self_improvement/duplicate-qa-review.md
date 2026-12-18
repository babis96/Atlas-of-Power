# Review: duplicate isolated QA within one run

**Disposition: low priority; do not implement on this evidence.**

- Baseline worker checkpoint: `4992f70f7d82e1fff4d39eb5cb94f4fb27af3b16`.
- Matched 865 fingerprinted isolated failures uniquely to one of the first 545 GitHub Actions run windows by UTC event time, using `created_at <= event_at < updated_at + 1 second`.
- Grouping by run number, task and full candidate digest produced 865 unique groups: **0 known repeats within a run**. Dropping run number reproduced **597 repeat failures between runs**.
- 492 legacy failures had no usable digest. Time-window attribution is inferred, not a native run identifier; no QA-time savings or future behavior are proven.

This supersedes the first proposal's priority, not the historical count. Leave QA, the active worker, and its receipts untouched. Revisit only with new scoped evidence; a cross-run strategy would need a separate safety and effectiveness comparison.
