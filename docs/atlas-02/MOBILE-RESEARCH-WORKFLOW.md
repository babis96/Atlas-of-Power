# Atlas Mobile — research workbench, TB078–107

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
- 24 curated concepts, not unrestricted translation or neural semantic search.
- Five-language vocabulary, not a fully localized UI (Greek interface).
- Source audit checks supplied metadata, not primary-source content or source independence.
- Date alignment does not identify events, impute values, or establish causal relationships.
- The corpus remains the registered immutable 408-collection snapshot (591,238 index records).
- TB078–107 are grouped implementation milestones, not 30 independently certified runs.
- The release is gated by CI; no main-branch change, hosting configuration change or paid API was introduced.
