# Greek national trade totals — RICardo

Béatrice Dedinger and Paul Girard, RICardo project, [reference dataset](https://doi.org/10.5281/zenodo.1119592). Derived selection from [pinned repository revision](https://github.com/medialab/ricardo_data/tree/67dd2425c4e91eb0e4a4cfcb8cf823383b71b51d). Database: [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/); contents: [DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). Selection and transformations specified in national-totals.json. Values are original strings; no currency conversion, deduplication, or annual summation. Separate database; original source qualifiers and row provenance retained; free-text notes omitted. Some totals may be overlapping or fiscal-year observations. See upstream files for original notes and full contents.

## Port-level transcriptions
Syros, Patras and Piraeus CSVs contain all 408 exact reporter-label matches in the 13 pinned Greek source files, in source order. The original reporter spelling, partner, flow, multiplier, currency and statistical qualifiers remain unchanged. Free-text notes omitted; flags identify numeric/temporal uncertainties. Source blob and one-based CSV data-row identify the original record (see ../../docs/ricardo-inventory.json). The separated port database is under ODbL 1.0; contents DbCL 1.0. No annual or cross-port totals inferred. See ports-manifest.json.

## Complete selected source coverage
national.csv contains all 325 exact national reporter rows. Together with the three port files it partitions all 733 records from the 13 selected files. national-totals.json is a 15-row subset and must not be added to the 733 count. The same attribution, ODbL 1.0 / DbCL 1.0, provenance and transformation rules apply. See full-selection-manifest.json.
