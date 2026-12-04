# Atlas of Power

Public-source historical relationship atlas. Relationships are documented claims, not evidence of wrongdoing.

## Recovery status
Previous local commit `8af60f87a09220ec1fd4920dc0c85f89959eb00b` and its six-source manifest have not been recovered. This repository starts a separately identified recovery baseline; it is not a copy of that commit. Preserve and reconcile it if the original becomes available.

No paid services required. Store only public professional or historical facts, with source attribution, and no private contact details.

## Running the recovery importer
Run `python -m unittest -v` then `python atlas.py --db data/atlas.sqlite`. Requires PyYAML 6.0.2. The public GitHub Actions workflow runs tests, downloads the exact pinned source, checks its Git blob hash and counts, and saves the verified SQLite snapshot. No private contact data or inferred wrongdoing is included. Additional sources are pending recovery and licensing checks.

## Public progress preview
Open [the aggregate progress dashboard](docs/index.html). It is an interactive Greek-language overview of two verified snapshots (49ce774 and 85d2080), with links to the certification runs. It is not a live graph and does not include pending CSV imports.

## Aggregate dashboard refresh
`python aggregate_export.py` creates `docs/aggregate-data.js` from a read-only database. The Refresh aggregate dashboard workflow tests the exporter, verifies the database is unchanged, and commits only this generated aggregate file when data changes. The older snapshot and historical timeline views remain explicitly pinned.
