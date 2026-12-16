# Eleni candidate review, version 1

Use the pinned extraction and the sample manifest produced by freeze_eleni_sample.py.
The sampling unit is one legacy candidate mention. Ten candidates per family and decade
give 220 assignments across eleven decades. Each assignment carries its inclusion
probability. Use inverse-probability weights when estimating results across strata.

## Review procedure

1. Recover the cited source record from the matching parquet version. Check the source
   file hash, the withdrawal flag and the exact line digest. Record unavailable,
   withdrawn and hash-mismatched units separately. Keep the original offsets.
2. Present the line and immediate context to two reviewers independently. Hide the
   extraction label during review. Record entity type, exact span and uncertainty.
   Keep the source-local mention distinct from any proposed canonical identity.
3. Budget 440 initial judgements. A third reviewer adjudicates disagreements with a
   written reason and a reference to the source. Keep both original decisions.
4. Calculate agreement and weighted candidate precision only after annotation.
   Recall requires an independently sampled raw-unit population, including at least
   100 units with zero proposed candidates in the pilot. Demonstrating unseen-name
   performance also requires comparing names with the frozen dictionary.
5. Keep all records from the same sitting and duplicate-source group on the same
   side of a train/test split. A review sample used for tuning is ineligible as
   a held-out test. Apply the source licence before sharing excerpts.
