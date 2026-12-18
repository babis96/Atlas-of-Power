# Atlas Worker self-improvement proposals
This branch is review only. The analyzer reads an approved worker checkpoint as data, prints a proposal or null, and does not import worker code, execute candidates, contact a model, write a checkpoint, or dispatch jobs. It has no credentials, workflow, or production integration.

```sh
python3 -B -m unittest discover -s atlas_self_improvement
python3 -B atlas_self_improvement/review.py atlas_independent_ai/checkpoint.json
```

The first strategy detects identical QA failures. The historical count is an upper bound, not a measured saving: scope data for enforcement are absent from old events. Its offline comparator knows outcomes retrospectively and cannot justify skipping a check at runtime. To review an implementation, first collect versioned shadow evidence (same run, task, fixture, runtime and candidate digest) while the unmodified QA gate still executes. Require preserved acceptance results and no hidden infrastructure failures, then decide separately whether to apply the change. Never alter tests, quotas, workflow permissions, production, or accepted receipts from this branch.
