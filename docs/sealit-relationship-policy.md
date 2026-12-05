# SeaLiT relationship extraction policy

Source: Athina Kritsotaki, Yannis Marketakis, Pavlos Fafalios (2022), SeaLiT Knowledge Graphs, DOI 10.5281/zenodo.6460841, CC BY 4.0.
Evidence: sealit-semantic-report.json, archive SHA256 2fa5b9e694b0fb93aa0ce27072f5d7e522d16ef9d33fbdd0c26947e28e981786.

Observed legacy namespace: http://www.sealit.gr/ontology/sealit#
Published ontology namespace: http://www.sealitproject.eu/ontology/

| Observed predicate | Statement occurrences |
|---|---:|
| was_constructed_by | 5251 |
| is_registered_by | 1975 |
| has_ownership_phase | 405 |
| ownership_under_name | 405 |

CIDOC CRM P7_took_place_at: 2676; P168_place_is_defined_by: 284.

These counts are not distinct ships or edges. Preserve legacy predicate URIs and named graph provenance. Shared local names are candidate correspondences, not asserted equivalence. Do not infer direct ownership from an ownership phase alone, ownership from registration, or Greek identity from spelling. Do not collapse event nodes or automatically follow owl:sameAs. Separate dated assertions and undated assertions; geographic scope requires explicit source evidence. Preserve source-specific identifiers, and publish aggregate QA before importing selected verified relationships.
