# Greek historical source registry

- Hellenic Parliament Digital Library: https://digitallibrary.parliament.gr/
- Rights and access guidance: https://digitallibrary.parliament.gr/help
- Collections: parliamentary proceedings, election results, constitutional texts, General Gazette 1825–1832, National Gazette 1832–1833.
- Status: official source, public access verified; blanket redistribution license not verified.
- Import policy: do not copy protected scans or extensive text. Record independently verified factual claims with document-level citations and review applicable rights before bulk ingestion.
- Wikidata structured data: CC0, https://www.wikidata.org/wiki/Wikidata:Licensing
- EveryPolitician historical snapshot: redistribution license pending.

## Greek Parliament Proceedings dataset (Zenodo v2)
- DOI: https://doi.org/10.5281/zenodo.7005201
- Creator attribution: consult the citation metadata of the exact DOI above; the verification log below does not include creator metadata.
- License: CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (verified on Zenodo record).
- Exact four verified CSVs are listed below. The combined all_members_activity.csv is not covered by this verification.
- Archive MD5: 81b2db432707334f85bd6feb44caac79. Archive approximately 1.4 GB; prefer individual upstream support files after verifying provenance and license. No need to import speech text.
- Do not infer cabinet membership merely from overlapping dates or a government being in power during a parliamentary speech. Do not merge people by name alone. Imported and published in commit 79a55f6f500f702f69e001a4c84c4ce22c8c0d71; 6,330 normalized and 9 retained for review. See greek-import-report.json.

## Verification record — 4 December 2026
Read-only [workflow 47373202539](https://github.com/babis96/Atlas-of-Power/actions/runs/47373202539) reported CC BY 4.0, four exact Git blob matches, 11 passing tests and 79,136 bytes transferred.

| CSV | Git blob SHA | Rows |
|---|---|---:|
| governments_1989onwards.csv | `359b881b5cc3fd4a666aa2ca65cc37c09099441a` | 18 |
| formatted_roles_gov_members_data.csv | `8429847f9c9eaf07f7e1592703b666b522e58708` | 1189 |
| parl_members_activity_1989onwards_with_gender.csv | `4b9913ba28f68d1a429ad8e0d5b37fc719dac05a` | 4962 |
| extra_roles_manually_collected.csv | `e8c56988c6603be554c383072a95ed514875d702` | 170 |

Total: 6,339 source rows, not unique people. The subsequent publication workflow 47467904359 certified the additive database import.
