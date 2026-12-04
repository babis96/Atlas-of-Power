# Atlas of Power

Public-source historical relationship atlas. Relationships are documented claims, not evidence of wrongdoing.

## Current scope — Modern Greece, 1821–present
The former 100,000-identity target is retired. The primary goal is historical coverage of publicly documented institutions, officeholders and organizational leadership connected to modern Greece, measured against identified source inventories rather than a global entity count. Pre-1821 expansion and general international expansion are deferred; existing records are preserved. International material is relevant when it provides documented Greek historical context. See [the scope and coverage protocol](docs/greece-first-scope.md).

## Recovery status
Previous local commit `8af60f87a09220ec1fd4920dc0c85f89959eb00b` and its six-source manifest have not been recovered. This repository starts a separately identified recovery baseline; it is not a copy of that commit. Preserve and reconcile it if the original becomes available.

No paid services required. Store only public professional or historical facts, with source attribution, and no private contact details.

## Running the recovery importer
Run `python -m unittest -v` then `python atlas.py --db data/atlas.sqlite`. Requires PyYAML 6.0.2. The public GitHub Actions workflow runs tests, downloads the exact pinned source, checks its Git blob hash and counts, and saves the verified SQLite snapshot. No private contact data or inferred wrongdoing is included. Additional sources are pending recovery and licensing checks.

## Public progress preview
Open [the aggregate progress dashboard](docs/index.html). It is an interactive Greek-language overview of two verified snapshots (49ce774 and 85d2080), with links to the certification runs. It is not a live graph and does not include pending CSV imports.

## Aggregate dashboard refresh
`python aggregate_export.py` creates `docs/aggregate-data.js` from a read-only database. The Refresh aggregate dashboard workflow tests the exporter, verifies the database is unchanged, and commits only this generated aggregate file when data changes. The older snapshot and historical timeline views remain explicitly pinned.

## Public preview deployment (free GitHub Pages)
The frontend is static and needs no server, API key, paid service or build step. An administrator can open repository Settings → Pages, select Deploy from a branch, main and /docs, and save. Use the URL reported by GitHub once deployment succeeds. Pages is not enabled at the time of this note. Browser QA is available under Actions → Browser dashboard QA. The preview is an aggregate historical dashboard, not yet the complete atlas.

## Historical source gaps
[Modern Greek economic and institutional source inventory](docs/historical-gap-inventory.md) records candidate sources and license restrictions separately from published data.
