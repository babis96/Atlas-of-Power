# Snapshot refresh
The integration branch is canonical for the 0.2 UI. Collectors remain independent.

`python tools/atlas_02_snapshot_sync.py` checks local bytes against the exact upstream Git commits; fetch the required commits first (the CI does this). For the three early press manifests, both input blobs are checked, and the search test verifies the derived coverage against QA. No OCR is claimed.

To prepare a new certified historical snapshot, fetch the exact upstream commit, then run `python tools/atlas_02_snapshot_sync.py --stage-history <40-char-sha> --out /tmp/atlas-refresh-new`. The command checks exact successful historical and browser push QA, checks integrity and writes only a new staging directory. Review the diff, apply it on the integration branch, rerun integration QA. It never writes to the collector branches or main. It does not refresh press automatically; use a separately audited press revision. GitHub public API rate limits may block staging; do not bypass QA.

Research results can be imported from explicitly supplied JSON through `python tools/atlas_research_intake.py --input research.json --out staged-research.json`. Use the existing registry schema; conflicts fail closed, and reference-only records do not become historical facts. The six initial entries are from the repository inventory, not a bulk import of prior conversations.
