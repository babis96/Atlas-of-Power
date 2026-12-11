# Atlas 0.6 — temporal evidence pilot

The approved strategic direction is to move from catalogue expansion to evidence-led analysis. This pilot queries the already pinned 1941–1974 historical graph (including records outside that interval) by exact source-local identifier and year window. It does not update the data registry or claim a release.

Example:
```sh
python tools/atlas_06_temporal_evidence.py bog2006:bank 1967 1967 --predicate director_of
```

The result preserves each original claim index, predicate, endpoints, date strings, evidence URL, source locator if present and documentary status. A source interval overlapping a year is not proof of continuous activity. Start-only and end-only claims are point/precision-envelope evidence, not open-ended tenures. Unknown or invalid dates are excluded from dated views and counted. Reported claims are excluded by default. No identity joins, ownership inference or influence ranking.

Next: validate CI, provide evidence-linked interactive graph and timeline on the integration frontend, prioritize Greek historical institutions and international influence, expand verified ownership and financial networks, preserve the existing registry counts. All additions must pass provenance and rights gates. No main changes or paid services.
