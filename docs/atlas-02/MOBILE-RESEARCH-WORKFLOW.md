# Atlas Mobile — research workbench, TB108–157

## Run the portable client
Download the `Atlas-Mobile-Portable` artifact from a successful Atlas mobile QA run. Extract the HTML and open it in a browser with JavaScript and network access. The client fetches the existing public, pinned corpus on demand, one verified collection at a time. It does not need an API token or paid inference service. The browser test uses a local CORS fixture; physical Android and live remote endpoint compatibility remain unverified.

## Research workflow
1. Search a collection with exact Boolean/date criteria, or use Discovery for controlled concept expansion across Greek, English, Italian, French and German.
2. Save evidence, examine its source and pinned snapshot, and inspect metadata completeness in the Evidence tab. A missing year, attribution or status flag is not a verdict on accuracy.
3. Explore source-local institutional relationships and compare bounded networks. No name-based identity merging.
4. Align selected annual series with saved historical records by the record's start year. Missing observations remain missing. Calendar coincidence is not causation.
5. In Study, generate research questions from shared concepts and opposing researcher assessments. These are templates with context links, not automatically verified claims.
6. Review links, write your interpretation, and export the complete project before changing devices.

## Known boundaries
- 86 curated concepts (536 alias entries), not unrestricted translation or neural semantic search.
- Five-language vocabulary, not a fully localized UI (Greek interface).
- Source audit checks supplied metadata, not primary-source content or source independence.
- Date alignment does not identify events, impute values, or establish causal relationships.
- The corpus remains the registered immutable 408-collection snapshot (591,238 index records).
- TB108–157 are grouped implementation milestones, not 30 independently certified runs.
- The release is gated by CI; no main-branch change, hosting configuration change or paid API was introduced.

## TB108–157 additions
- Discovery supports weighted concept coverage with an optional all-recognized-concepts constraint. This is a deterministic vocabulary method, not embedding-based or general semantic inference.
- The worker may retain one verified collection with up to 10,000 rows and a normalized-text index of up to 2,000,000 characters; multi-collection scans do not retain new indexes. The release control clears the retained reference; garbage collection timing is browser-dependent.
- The evidence notebook previews suggested thematic folders before applying them; existing folders and notes are retained. The source clusters show shared concepts, collection counts and source locators, not verified corroboration.
- The overview counts work items and metadata gaps. It is not a measure of historical research completeness.
- No new historical source collections are added in this phase.
