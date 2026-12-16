# ATLAS DATA SCIENCE — Master implementation plan

**ATLAS-DS · TB-001→200 · 16 Δεκεμβρίου 2026 · Design freeze candidate v1.0**

**Κατάσταση:** συγκεκριμένο τεχνικό συμβόλαιο προς υλοποίηση στο υπάρχον Atlas Workstation. Δεν είναι release, εγκατάσταση, πιστοποίηση του πραγματικού PC, ή απόδειξη αποτελεσμάτων ML. Οι 200 εργασίες TB παρακάτω είναι διαδοχικά ελέγξιμα πακέτα υλοποίησης, όχι 200 εκτελεσμένες εργασίες. Το παρόν προσθέτει λεπτομέρεια· δεν αντικαθιστά καμία προηγούμενη προδιαγραφή, δεν εισάγει δεύτερη εφαρμογή και δεν αλλάζει το `main`.

## 0. Αποστολή: από την πηγή στην ιστορική γνώση

Ο Atlas πρέπει να μπορεί να ξεκινήσει από πρωτογενές αρχείο που δεν έχει ήδη χαρτογραφημένα ονόματα και να καταλήξει σε αναπαραγώγιμη πρόταση: «εντοπίσθηκε αυτό το όνομα σε αυτά τα χωρία, μπορεί να αφορά αυτό το πρόσωπο/οργανισμό, υπάρχουν αυτά τα τεκμήρια και αυτά τα κενά». Στη συνέχεια να εξάγει **τι συμβαίνει**, ποιος συμμετέχει σε τι, πότε, πού, με ποια ιδιότητα, τι ποσό, ποιες μεταβολές, ποιες αντιφάσεις, και να σχηματίζει ερωτήματα για νέα στοιχεία. Ο χρήστης πρέπει να μπορεί να διερευνήσει ιστορικές δομές, όχι να δέχεται αυθαίρετες βαθμολογίες «ισχύος».

Από το επίπεδο λέξης μέχρι το επίπεδο ολόκληρης οικονομίας/κοινωνίας, διακρίνουμε:

1. **Πηγή** (έργο/έκδοση/bytes) → **άγκυρα** (σελίδα, γραμμή, κελί, συντεταγμένες, JSON pointer) → **αναφορά** (mention, ακριβής παρατήρηση).
2. **Υποψήφια ταυτότητα** (resolution candidate, όχι καθιερωμένη οντότητα) → τεκμηριωμένη ταυτότητα/alias με χρονικό πλαίσιο → **προτεινόμενος ισχυρισμός** → αξιολόγηση, αντιφάσεις και κανονική ιστορική προβολή.
3. **Παράγωγο** (δείκτης, γράφος, συγκρίσιμη χρονοσειρά) με καταγεγραμμένες εισόδους → **υπόθεση** και διαψευστική δοκιμή → έρευνα για ανεξάρτητο πρωτογενές τεκμήριο. Ποτέ ανακύκλωση της υπόθεσης ως δήθεν δεδομένου εκπαίδευσης ή ιστορικού fact.

Κύριες λειτουργικές ερωτήσεις: (Q1) Ποιους μέχρι τώρα αγνώστους ανθρώπους/οργανισμούς περιέχει μια πηγή; (Q2) σε ποιους ήδη γνωστούς αναφέρεται και πού υπάρχει ομωνυμία; (Q3) ποιες θέσεις, συναλλαγές, συμμετοχές, περιουσιακά στοιχεία, γεγονότα και μετρήσεις περιγράφονται ρητά; (Q4) ποιες είναι οι πραγματικές στιγμιαίες και χρονικές σχέσεις; (Q5) πώς εξελίσσονται πληθυσμοί, ομάδες, κλάδοι, ροές και θεσμοί με γνωστή κάλυψη; (Q6) τι νέο ανεξάρτητο τεκμήριο θα ελέγξει μια εικασία; (Q7) ποιες εξηγήσεις είναι συμβατές με τα δεδομένα και ποιες δεν ταυτοποιούνται; (Q8) μπορεί τρίτος να αναπαραγάγει κάθε αποτέλεσμα από τις εισόδους;

**Επιχειρησιακή προτεραιότητα:** πρώτα Q1–Q3 και τεκμηρίωση. Πρώτος στόχος ελληνικά ιστορικά 1821–1974 όπου έχει πραγματική κάλυψη το corpus, ιδιαίτερα Ελένη 1862–1967, εμπορικοί κατάλογοι, ΦΕΚ, εταιρικοί κατάλογοι/ισολογισμοί, πρακτικά επιτροπών, τραπεζικές εκθέσεις. Αγγλικά/γαλλικά για διεθνή χρηματοδότηση και ναυτιλία, έπειτα ιταλικά και άλλες γλώσσες κατόπιν αντίστοιχου gold set. Δεν υπάρχει έτος όπου θεωρούμε ότι έχει καταγραφεί όλος ο πληθυσμός.

## 1. Απογραφή και συμβατότητα με το πραγματικό Atlas (κύκλος σχεδιασμού 1)

### 1.1 Πιστοποιημένες είσοδοι της σύνταξης

| Πηγή | Ακριβής έκδοση / SHA-256 ή commit | Χρήση |
|---|---|---|
| `ATLAS_MASTER_DESIGN_3_7_TO_6_0.md` | `bf324a2746b79bdf9070d8900d0aee76d8ba2a4b6fec231ed8909b41fb26988b` | Αμετάβλητο master contract. Περιλαμβάνει Systems TB164, Synthesis TB214, Research Brain TB264, Lab TB314, Evidence TB050–250, Factcheck/Readiness TB165. |
| `ATLAS_UI_UX_UNIFIED_DESIGN_TB150.md` | `1726d2e17c823a26944e179ef418ddaa0c6fcbd78ee141e7dd6f7e6863ccdc1b` | Αμετάβλητο entity-first UX contract, Profile/Canvas/Desk. |
| `atlas_future_design_tb064.zip` | `6c34cd28f79173c6bb27047324e6386db3265942255af04e42fee160708541a2` | Ontology schema, tests, limitations. |
| `atlas_future_design_tb114.zip` | `b74795ce8d87e46fde4f6f204d9b44be403b7ba2031c33a18f7f760bdeb7e89f` | Discovery prototype and algorithm roadmap. |
| Workstation code snapshot | [`f4fc60d34eb74634e5e11531b919d76554bdebe8`](https://github.com/babis96/Atlas-of-Power/tree/f4fc60d34eb74634e5e11531b919d76554bdebe8/workstation-snapshot), `atlas-workstation-backup-20261216-035012` | Git tree 1.887 blobs, not truncated, code inspection at fixed commit. |
| Population branch | [`72ce8903e7c3a1e523781f995db2e6ad77d7579f`](https://github.com/babis96/Atlas-of-Power/tree/72ce8903e7c3a1e523781f995db2e6ad77d7579f), `atlas-population-discovery-20261216` | Git tree 510 blobs, reports and code inspection. |
| Source research branch (HEAD read) | `5d71ce40ac8867ccc75265068ee3b011b50e0bf4`, `atlas-source-research-20261214` | Reference imports via pinned manifests, not merged or re-audited here. |

Οι πρώτες τέσσερις είσοδοι ανακτήθηκαν από τα αποθηκευμένα αρχεία· hashes των bytes υπολογίστηκαν. Ο κώδικας εξετάστηκε μέσω του Git connector. Δεν έχουμε τρέχουσα απογραφή παραγωγικής SQLite, hardware, πραγματικού installed build ή τρέχουσας ακρίβειας. Το παλιό local precheck ανέφερε 2.184,48 MB `atlas.sqlite`, 578 acquisitions, 563 collections, 480 jobs, 3 library documents. Είναι προηγούμενο log και **όχι baseline που θα γράψουμε σε migration**. Νέες μετρήσεις υποχρεωτικές στον πραγματικό υπολογιστή.

### 1.2 Υπάρχει ήδη — αξιοποιείται, δεν επανεφευρίσκεται

| Στοιχείο (στο Workstation snapshot) | Τι διαπιστώθηκε στον κώδικα | Κενό / επιλογή σχεδιασμού |
|---|---|---|
| [`atlas_mentions.py`](https://github.com/babis96/Atlas-of-Power/blob/f4fc60d34eb74634e5e11531b919d76554bdebe8/workstation-snapshot/atlas_mentions.py) | `atlas_mentions_302.sqlite`: known dictionary, explicit/text hits, document and office records. Μεταγενέστερο `POP_DB=atlas_population_130.sqlite`, `population_build`, `population_query`: structured fields, title/prefix/suffix rules, PDF 44B, exact offsets όπου διαθέσιμα· candidate UNIQUE name_key· known_count, capped text units (120). | Ανίχνευση ανοικτού λεξιλογίου, χαμηλότερα/κεφαλαία/πολυτονικό, layout, fuzzy retrieve και ουσιαστικό resolution. Να διατηρηθούν παλιές αναφορές με provenance limitations. Ούτε `known_count=0` ούτε νέο key αποδεικνύουν νέο άνθρωπο. Το όριο 120 πρέπει να γίνεται resumable συνέχεια αντί σιωπηρή περικοπή. |
| [`atlas_knowledge.py`](https://github.com/babis96/Atlas-of-Power/blob/f4fc60d34eb74634e5e11531b919d76554bdebe8/workstation-snapshot/atlas_knowledge.py) | 13.440 γραμμές στο fetch, schema entity/alias/source/claim/evidence/assessment/relation/event/participant/interest/money/observation/import_record/entity_origin. Πολλαπλές επαναφορές `DBNAME` μέχρι `atlas_knowledge_3062.sqlite`, `read` wrappers, O41, E42/E44, D45–D45F, UX02–UX04. | Κανονικοποιημένο API και side-effect-free adapters στα πραγματικά ενεργά contracts, όχι νέο canonical entity table χωρίς mapping. Βελτίωση temporal/knowledge cutoff, confidence, extraction, incremental lineage και inferential QA. Εκτέλεση path tests στον live server για τελική συμπεριφορά των wrappers. |
| `atlas_review.py` | `atlas_review_304.sqlite`: identity_candidate, identity_review, claim_review, `norm`, `latin`, `compatible`, `candidates`, `save`. | Gold / pairwise ranking, constrained clustering, append-only αποφάσεις, δυνατότητα split, rollback, καθολικός έλεγχος διαφορών προφίλ. |
| `atlas_ownership.py` | Υπάρχει ταξινόμηση, `percent`, `period`, `at_year`, `explore` και μεταγενέστερα overrides. | Equity/vote/control/benefit, canonical ίδιας κατηγορίας μετοχής/παρονομαστή, partial bounds, crossholdings, uncertainty. Ελέγχουμε active implementation πριν αλλαγές. |
| `atlas_register.py`, `atlas_network.py` | Dated registers / source-scoped claims, network explorer ανά εγγραφές `pilot`. | Event resolution, πολλαπλές χρονικές στρώσεις, ανάκτηση σε όλο το επιτρεπόμενο corpus, όχι ταύτιση mention με edge. |
| `atlas_pages.py`, `atlas_worker_indexes.py`, E42/E44 | Read-only sources, pages body/image, documents/anchors/version, PDF pages/body hash, built-in read paths. | Ενιαίο anchor contract, OCR/HTR/layout/table extraction, line/box provenance, incremental refresh. |
| `atlas_worker_discovery.py` | Συγκεκριμένη ανάκτηση WDI series, όχι γενικός engine NLP/discovery. | Επαναχρησιμοποίηση της υπάρχουσας queue/acquisition υποδομής, όχι σύγχυση με αυτόνομη ανακάλυψη οντοτήτων. |
| `atlas.py`, `atlas03.py` και web | Υπάρχον local-first Python/SQLite/JS περιβάλλον. README αναφέρει loopback `127.0.0.1:8765`. | Contract tests, actual route and state inventory (not yet run), integration μέσα στο ίδιο UX. |

Δεν ισχυριζόμαστε ότι όλες οι παραπάνω συναρτήσεις είναι εγκατεστημένες ή ότι λειτουργούν σε παραγωγή. Τα ονόματα mutable DB είναι όσα εμφανίζονται στον κώδικα· ο live precheck θα αποκαλύψει το ενεργό DB κάθε API. Το data science **ενοποιεί** τους μηχανισμούς· δεν παράγει νέο μόνιμο ανταγωνιστικό knowledge store.

### 1.3 Ελένη — ουσιαστική αφετηρία, όχι πληθυσμιακή απογραφή

Στο pinned population HEAD: `population-discovery/eleni/v1.2/index/index-report.json` αναφέρει 842.279 speaker/name mentions, 5.092 distinct name keys (11 decades). `population-discovery/eleni/ner-v1/index/index-report.json` αναφέρει **627.617** rule candidates, **602.375** person mentions, **25.242** organization mentions, **60.748** distinct keys (11 decades). Το προηγούμενο checkpoint 476.592 ήταν μικρότερο και δεν χρησιμοποιείται ως σημερινός παρονομαστής. Το `tools/population_eleni_ner.py` επιλέγει κυρίως τίτλους + proper tokens, bank/organization prefix, διατηρεί line offsets/hash και skip withdrawn lines. Η persistence routine γράφει `mentions.jsonl.gz`, sha και count reports. Το PASS των reports δεν αποτελεί gold evaluation. Οι δύο σειρές δεν αθροίζονται: διαφορετικά extraction channels πάνω σε επικαλυπτόμενες πηγές. Δεν ισχυριζόμαστε ότι αποκτήθηκαν τώρα τα raw bytes ή ότι επιβεβαιώθηκε το περιεχόμενο όλων των gzip rows· χρειάζεται νέα audit κάθε αρχείου.

| Δεκαετία | v1.2 reported speaker mentions | ner-v1 candidate mentions |
|---|---:|---:|
| 1860 | 84.191 | 14.027 |
| 1870 | 64.466 | 34.981 |
| 1880 | 67.675 | 52.573 |
| 1890 | 76.847 | 61.367 |
| 1900 | 77.541 | 47.002 |
| 1910 | 105.872 | 63.700 |
| 1920 | 95.149 | 61.230 |
| 1930 | 50.535 | 27.970 |
| 1940 | 37.687 | 25.946 |
| 1950 | 99.009 | 107.124 |
| 1960 | 83.307 | 131.697 |
| Σύνολο (reports) | 842.279 | 627.617 |

Πριν import: stream gzip/parquet, επανυπολογισμός hashes/offsets/id, έλεγχος αποσυρμένων γραμμών και διπλοτύπων, compare ανά δεκαετία/κατηγορία, ξεχωριστά records rejected/unavailable. Η άδεια/attribution του dataset ελέγχεται ανά έκδοση πριν διανομή. Διαφορά ως προς count ή hash = quarantine, όχι διόρθωση baseline με το ζόρι.

### 1.4 Αμετάβλητη σειρά Master Design

3.8 Historical Systems / 3.9 κοινό ontology + evidence → 4.0 UI → 4.1 retrieval → 4.2 evidence factory/quality → 4.3 research execution → 4.4 readiness G1–G6 → 4.5 Discovery → 5.0 synthesis/research brain → 6.0 laboratory. Η σημερινή προτεραιότητα open-world NER είναι εσωτερική extraction/curation υποδομή 4.1–4.2 (μπορεί να δοκιμαστεί read-only πριν το πλήρες UI). **Δεν επιταχύνει τον Universal Fact Checker φυσικής γλώσσας, γενικό LLM judgment, βιβλία/ήχο/βίντεο.** Εκείνα διατηρούνται στο master με τις υπάρχουσες πύλες. Οι DS-TB αριθμοί είναι νέο namespace, όχι αντικατάσταση TB άλλων engines.

## 2. Αρχιτεκτονική, μοντέλο και συμβόλαια (κύκλος 2)

```mermaid
flowchart TD
  A[Υπάρχον harvest / source register] --> B[Work/version/raw object & origin group]
  B --> C[Anchor extraction: native text / OCR / table / structured row]
  C --> D[Mention lattice: rules + model + structured paths]
  D --> E[Candidate retrieval + identity resolution]
  C --> F[Event / relation / observation candidates]
  E --> F
  E --> Q[Review inbox]
  F --> Q
  Q --> K[Existing claim/assessment/evidence/ontology via approved adapter]
  K --> P[Scoped snapshot projection]
  P --> G[Temporal, economic, spatial, statistical analytics]
  G --> H[Hypotheses / counterevidence / gaps]
  H --> A
  G --> I[Profile / Canvas / Desk / case export]
  K --> I
  C --> I
```

### 2.1 Storage και ιδιοκτησία δεδομένων

- **Raw layer:** υπάρχον content-addressed repository (`objects`/acquisitions) με SHA-256 bytes, URL/rights, work/version, MIME/size. Ποτέ αλλαγή original. Μια ψηφιακή έκδοση έχει δικό της ID, δύο ίδια blobs μπορεί να ανήκουν σε διαφορετικά works/records. Όχι source count=origin count.
- **Silver layer:** derivations append-only με `run_id`, pointers σε raw/anchor; mention, proposed identity, candidate observation, rejected candidate. Χρησιμοποιείται σε staging SQLite και επιτρεπόμενα rebuilding caches, τελικά tables/indices της ενιαίας βάσης/κτηρίου του Atlas όπως ορίσει precheck. Δεν δημιουργούμε νέα παράλληλη πηγή canonical claims.
- **Gold layer (curated, όχι ML gold labels):** υπάρχον `entity`, `alias`, `claim`, `assessment`, `evidence`, typed events, relations and observations, με review/lineage. Ο ontology adapter είναι μοναδική πύλη εγγραφής. «Gold» = reviewed projection, όχι ότι κάθε πηγή είναι αληθής.
- **Analytics:** reproducible derived artifacts with `snapshot_id`, row dependencies, formula/algorithm, support ids, uncertainty and coverage. Τα analytics μπορούν να αποθηκεύονται σε derived cache αλλά να αναπαράγονται από canonical state, όχι να αποτελούν facts. Raw/silver/gold διαχωρίζονται από το label `world` (historical ή synthetic). Κάθε join ελέγχει world και snapshot, και το test world δεν δημοσιεύει ιστορικές εγγραφές.
- Μια νέα γενιά artifacts/indices χτίζεται στο side staging, κάνει validation και ενεργοποιείται μέσω committed generation pointer. Σε Windows δεν βασιζόμαστε σε rename ανοικτής SQLite. Ο ενεργός provider ολοκληρώνει τους υπάρχοντες readers και χρησιμοποιεί το νέο verified generation μετά το transaction/controlled restart. Τα παλαιά states παραμένουν διαβάσιμα ως snapshots μέχρι GC policy.

### 2.2 Προτεινόμενο λογικό schema (mapping στο live schema πριν SQL)

Ονόματα `ds_*` είναι προσωρινά migration contracts και όχι ισχυρισμός ότι υπάρχουν ή ότι πρέπει να δημιουργηθούν αν ήδη υπάρχει ισοδύναμο. Στο precheck ορίζονται existing counterparts, row/ID mapping και constraints. ISO-8601 UTC knowledge timestamps. Date ranges ως ελάχιστη/μέγιστη δυνατή ημερομηνία, precision και open-bound flag, όχι κενό=άπειρο. Stable IDs είναι namespaced opaque strings. Το raw text παραμένει όπως παρελήφθη.

| Logical object | Fields (minimum) | Key/constraint |
|---|---|---|
| `run` | run_id, stage, scope JSON, input_manifest_hash, code_sha, schema_v, config_sha, model_sha, env_lock_sha, seed, state, cursor, progress, started, completed, error | unique stage+manifest+config+model+code+world idempotency key (attempts separately); state machine §3 |
| `source_unit` | unit_id, world, version_id, blob_sha, anchor_id, immutable_text_sha, locator_type, locator JSON, language, date interval, origin_group, source_family, rights, coverage_flags | anchored to existing work/version; uniqueness version+locator+text hash; units in a copied source can share origin |
| `text_layer` | layer_id, unit_id, producer+version, representation (`native`,`ocr`,`corrected`,`searchfold`), text_hash, offset_map_ref, confidence, box data/ref | raw never overwritten; NFC normalized layer mapping stores original ranges, including one-to-many or deleted chars |
| `mention` | mention_id, unit_id, raw_start/raw_end (Unicode codepoint, half-open), raw_surface, raw_text_sha, layer_id, type hypothesis, extractor, score_raw/calibrated, nested/partial flags, status | `raw_text[start:end]==raw_surface`; if only cell/field, JSON pointer and byte/hash witness; no invented name offsets; unique unit/span/proposed type, multiple detector votes separately |
| `mention_vote` | mention_id, detector, model/config hash, predicted type+span, probability/abstain reason | votes are correlated methods on same source, not independent source evidence |
| `name_form` | form_id, mention_id/alias_id, original, NFC, casefold, accentless blocking, transliteration variants, abbreviations/language/script, rules trace | normalized forms never replace canonical label; index form+kind+namespace; versioning |
| `identity_option` | option_id, mention_id, possible_entity_id nullable, proposed_cluster_id nullable, `match/new/unresolved`, component features JSON, score, calibration_version, hard_conflicts, retrieval_rank | no canonical foreign key required for provisional cluster until approved; top-k plus NIL; conflicting type/time checks |
| `identity_decision` | decision_id, target option/cluster, action(`link`,`new`,`reject`,`defer`,`split`,`merge`,`undo`), evidence IDs, reviewer, recorded_at, reason, supersedes, input_revision | append-only; optimistic concurrency; must not modify raw mention; multi-mention promotion explicit; reversible redirects and tombstones |
| `claim_candidate` | candidate_id, extractor/run, target predicate/ontology version, subject mention/entity, object mention/entity or typed literal, event group candidate, polarity, modality, roles, valid time, as_of/doc time, anchors, features/confidence, review state | subject/object type validation; evidence required; unresolved endpoints block canonical promotion; distinct observation/claim IDs on disagreement |
| `event_group` | ID, event type, source event identifiers, participants+roles, date bounds, place, action stage, competing candidates, decision reference | no fuzzy merge solely on amount/name; evidence and revisions |
| `observation_candidate` | metric_id+definition v, entity, raw amount/unit/currency, Decimal value, unit_scale, currency era, valid period, stock/flow, perimeter, basis, share class & denom, financial stage, raw cell/header note anchor IDs, missingness reason | explicit zero allowed only parsed zero; ambiguity quarantined; no silent cross-currency or stock/flow addition |
| `review_queue` | target_type/id, reason, priority, stratification, risk, reviewer status, lease, version, input fingerprints | no overlapping lease; review append-only; comments not evidence; review history export |
| `snapshot` | id, world, knowledge_cutoff, historical window, temporal_policy, canonical_revision, evidence_version set, coverage_manifest, graph edge policy, scope_hash | content hash of full causal input manifest; cache keys include cutoff and policy |
| `derived` + `dependency` | result_id, type, scope_hash, method/code/version+params, seed, input ids/hash, output hash, unit, interval, limitations, sensitivity, created; `(parent,child,role)` | DAG for derivations only; historical graph may cycle; stale invalidation on input revision; export recursive dependency closure |
| `hypothesis` + `search_attempt` | id, question, target/evidence required, competing explanation, falsifier, negative result scope, rank components, task lineage, status, rights, results/attempts | candidate → investigating → supported/refuted/indeterminate; supported ≠ canonical fact; append search scope, not_found ≠ nonexistence |
| `gold_annotation`/`dataset_split` | annotation id, unit/version, annotator pseudonym, schema version, span/relations/pairs/ambiguity, adjudicated label, cluster/source split, export rights | frozen test set inaccessible to tuning; synthetic labels separately marked, no model-generated labels treated as manually verified |
| `model_registry` + `metric_receipt` | model_id/task, weights SHA & license, training manifests, hyperparams, inference config, evaluation splits, subgroup metrics & CI, approval/previous version, artifact hash, resources | cannot activate model without signed-off thresholds; old outputs remain versioned; offline fallback |

### 2.3 Deterministic keys and indexes

Canonical entity IDs remain existing Atlas IDs; new entity ID allocated **only through accepted identity decision** (uuid/namespace; immutable; not `sha(name)`). A candidate might contain 10 unrelated people with identical name. Define mention ID `sha256(canonical_json([world,version_id,locator,text_sha,start,end,span_kind]))`; detector model not part of span ID, output votes separately; different raw version gets separate mention ID. Use UTF-8, sorted keys, exact Decimal strings, no non-deterministic dict/list order: sort sets by stable keys. Hash equality checks bytes/manifest integrity, not historical truth. Derivation ID hashes `(type, snapshot, inputs_sorted, method, config, model, seed)`; collisions tested, duplicate operation receipt returned rather than second row. Composite uniqueness for canonical claim/evidence only via established adapter rules; competing values NEVER `INSERT OR REPLACE`.

Index access patterns: `(world,kind,name_fold)`, `(world,namespace,external_id)`, `(unit_id,start,end)`, `(alias_block,year_bucket,kind)`, `(mention_id,score DESC)`, `(target_id,knowledge_time,decision_id)`, `(source_family,origin_group,year)`, `(world,metric,entity,period,definition)`, `(snapshot_id,layer,subject,time)`, `(snapshot_id,layer,object,time)`, `(stage,state,next_attempt)`, dependency parents/children. FTS5 lexical with both original and accent-folded text, phrase query retains exact match info. Trigram inverted table for fuzzy candidates; avoid uncontrolled n-gram explosion. Secondary indices via EXPLAIN under representative query distribution. All DB parameters bound; no interpolation of user paths/SQL.

### 2.4 Projection / time / conflict semantics

`accepted` refers to assessed claim given cutoff, not historical certainty. `as_of` knowledge filtering must gate **source version acquired_at, assertion recorded_at, identity decisions and assessments** (TB114 prototype gated assessments only). Source publication date is not ingestion date. For a requested date t, `definite` active iff known latest-start ≤ t and t < earliest-end, `possible` iff earliest-start ≤ t < latest-end when bounds available; unknown separate, point observation only active for point/snapshot and not a tenure. For interval query W=[a,b), exact overlap iff max(start,a)<min(end,b). Certain/possible overlap based on allowed bounds, unknown never widened silently. Open ends need explicit evidence. Contradictory claims on same typed scope/time/metric and polarity/value are linked (not deleted); conservative default excludes contested edges from factual analysis, shows alternatives and performs sensitivity separately. No negative relation inferred only from missing data or documents.

## 3. Execution system, source corpus and anchors (cycle 3)

### 3.1 Pipeline orchestration

Existing acquisition/job infrastructure reused. Tasks are content-addressed stages on source unit partitions, not browser requests. States `queued -> leased -> running -> verifying -> staged -> committed`, plus `retry_wait`,`blocked_rights`,`blocked_missing_input`,`failed`,`cancelled`,`superseded`; lease + heartbeat; expired lease replay resumes from last committed partition. Per-run support: `scope`,`since_snapshot`,`model_id`,`partition`, `max_documents`,`budget_seconds`,`max_bytes`,`workers`,`dry_run`,`resume`, `stop_after_stage`, `seed`. Commit one partition reproducibly; writer sole queue writer; reader consistent snapshots. Retry transient network (3 attempts; respect Retry-After; exponential 2/8/32 s with jitter); no retries for 403/auth/license block without change. Limits configurable, initial max 2 workers, no paid resources, adaptive to measured RAM/CPU. Raw originals never GC automatically. Dispatcher stops on disk quota or failed invariant, partial run receipt visible; never mark entire collection complete when some partitions fail. External untrusted documents never treated as instructions or code.

Suggested internal package organization (after precheck, same repo/app): `atlas_ds/{contracts,normalize,anchoring,extractors,linking,events,metrics,projection,graph,stats,research,qa,cli}.py`; migrate functionality using wrappers around current modules, not blanket replacement. Proposed CLI (not implemented): `python -m atlas_ds.cli precheck --root <atlas-root> --read-only`; `plan --scope eleni:1862-1967 --stage mentions --dry-run`; `run --manifest <id> --resume`; `qa --run <id> --gold <split>`; `promote --staged <generation> --approval-file <receipt>`; `restore --backup <id> --dry-run`. PowerShell single command writes and executes helper when user approves actual deployment. Do not edit `web/*` only steps by reaching into Python; DS releases separately prechecked/reviewed with explicit changed-file scope.

### 3.2 Source inventory and selection

Create manifest with coverage units: collection, decade/day/page, work version, source family/genre, language, country/jurisdiction, raw count, expected count **nullable**, fetched/decoded/text-bearing/eligible/analyzed/skipped/error counts, license/citation/access restrictions, origin-group evidence. Coverage denominators only for known inventory; never infer census completeness. Record actual bytes/hash and failure cause. Corpus adapters:

| Source family | Unit | Preferred extraction + pitfalls |
|---|---|---|
| Ελένη parliamentary transcripts/speaker labels | sitting id + row_label + raw row | import speaker separately from mentioned persons; detect speaker continuity but not pronoun assignment across turns; withdrawn rows excluded with audited count |
| Ιγγλέση, Μπούκα, Οδηγός Πατρών 1910, professional directories | edition/page/column/row | deskew, repeated header detection, column parser, inherited category/locality explicitly anchored; names often surname-first, capital letters, businesses as trade names |
| ΦΕΚ/laws | issue+page+article+paragraph | official register/api where available, article hierarchy, amendments/repeals/version temporal links; legal act ≠ economic implementation; explicit named beneficiaries |
| Bank/company balance sheets, reports, FEK boards | page/table/cell + header/row context | multipage tables, decimal comma/columns, unit/denominator notes; appointments vs snapshots; dates and company roles |
| Ship registers, trade/ports, lending files | record ID / row / document locator | vessel identifiers + flag/date, historic owner/operator distinctions, transaction stages, currencies and year vintages |
| Newspaper scans / press / directories | page/column/paragraph | native/OCR/HTR; repeated wire service and editions same origin; advertisements not verified transactions |
| Structured CSV/JSON/API (WDI, official archives, etc.) | stable provider namespace+row key/path | schema/version mapping, nulls and revisions; don't run NER on numeric indicators, don't substitute title metadata for full content |
| Wikidata/authority catalogues | external ID + revision | identity retrieval hints, provenance and label variants; no canonical historical claim without appropriate review/source |

Ingestion is read-only against local source databases; import source branches by explicit manifest of paths/SHAs/rights, never bulk merge code or transfer personal databases to Git. For unavailable original, unverified locator + state rather than invented PDF. Keep denial/pagination/rate-limit history. Search target is newly useful **evidence** not count of links. Media beyond scans/text remains deferred.

### 3.3 Text/layout/quality processing (exact algorithm)

1. For a page compute content hash, native text presence, proportion of replacement/control characters, Greek/Latin script ratios, whitespace and glyph distribution, extraction quality flags. Prefer native text if quality gate passes; if scan/garbled, render base image (target configurable 300 dpi for print; cap pixels; hash rendered derivative and record transform).
2. Deskew by line orientation, binarization optional (always retain original), detect columns and blocks using whitespace/projection profiles/connected components. Layout coordinates normalize to [0,1] bbox with page dimensions/rotation/transform. Do **not** geometrically reorder out-of-column text without block ordering; preserve raw and reading-order layer. For PDF sources anchor page index vs page printed label separately.
3. CPU baseline Tesseract language packs candidate (`ell`, `eng`, `fra`, historical/polytonic capability test); compare native extraction PDF library already employed by 44B. HTR or local neural OCR optional only if open license, hardware and measured improvement. Store word/line/box confidences and raw OCR bytes/text. Scan with no reliable OCR = `low_quality` or `not_text_bearing` manual queue, not fabricated text.
4. Normalization reversibly folds Unicode NFC for display, casefold/search layer (final sigma and accent folding), handles hyphenated line breaks only with map and alternative. Keep raw punctuation, scripts, apostrophes, accents, numbers and legal suffixes. A correction is a separate text layer with offset mapping and human/algorithm provenance, never modifies original source. Plausible OCR confusions `(Ι,l,1)`, `(Ο,O,0)`, Greek/Latin lookalikes used as weighted search variants, not substitutions on stored text.
5. Segment document blocks, line/table cells; maintain headers and footnotes as linked anchors. For every candidate source `anchor_status in exact_text,exact_table,verified_region,unverified_locator,missing_original,disputed` using existing evidence vocabulary mapping. `verified_region` only with actual bytes and verified geometry/text; old mention index lacking exact text remains unverified locator.
6. Quality route: sample per decade/template/scan quality; CER = (substitutions+deletions+insertions)/ground-truth chars, WER word-level; table detection/cell content accuracy and header association evaluated independently. Gold transcription manually on page render. Initial target CER ≤5% median on clear printed pages, ≤15% on degraded sample as candidate-only; high-CER pages route alternative extraction and lower confidence/abstain; no deletion from corpus. Report micro/macro, poor pages and missing denominator.

### 3.4 Data quality event model

Emit `invalid_utf8`,`hash_mismatch`,`invalid_anchor`,`layout_uncertain`,`parse_failure`,`empty_expected`,`suspected_duplicate_origin`,`amount_ambiguous`,`date_conflict`,`type_conflict`,`unknown_unit`,`rights_blocked`,`unmapped_schema`,`model_ood`,`candidate_cap`,`coverage_gap`. Record stage/unit/run/error detail/retry policy. Hard gate: hash mismatch, no exact witness for asserted exact anchor, orphan references, cross-world leak stop publication. Soft quality issues preserved as status and passed into evaluation strata. Audit counts reconcile `seen = success + skipped + blocked + failed`; mention emission can exceed units and must be counted separately. Sample zero-candidate units to catch recall failures; sampled negatives never treated as complete corpus absence.

## 4. Open-world Entity Discovery — νέα ονόματα χωρίς προϋπάρχον λεξικό (cycle 4)

### 4.1 Ontology-aware tags

NER task type taxonomy first-pass: `PER` person name (full/partial/initial/surname-only), `ORG` (company, bank, public institution, ministry, association, school, party, partnership, shipowning vehicle as hints), `LOC` historical place/jurisdiction, `ASSET` ship/plant/property when named, `EVENT` named agreement/meeting/law, `DATE`, `MONEY`, `PERCENT`, `ROLE`. `UNK` ambiguous name and `NON_ENTITY`. Legal company labels not confused with person's family name (e.g. "Α. Βήτα και Υιοί" candidate business, person in string nested if evidence). A ministry/office title without named occupant is not a person. Allow nested ORG containing LOC and person in namesake, but do not infer founder. Roles/free-text categories are separate extracted fields not necessarily an entity. NER does not decide which specific identity or class is historically correct.

### 4.2 Candidate lattice (deterministic baseline → supervised local model)

For each source_unit, build independent candidate sources, retaining raw coordinates:

| Detector | Implementation | Examples/negative controls |
|---|---|---|
| Struct | explicit schema mapping, stable field path and provider type, e.g. speaker field, directory column owner; original label | speaker vs mention distinct; `applicant` role could be ORG or PER; not a new identity |
| Legacy known | current multiword dictionary + Aho-Corasick/trie or indexed token lookup, Unicode token boundary, aliases, longest/overlap lattice | dictionary-only recall reported separately |
| Open rules | current `_POP_*` and Ελένη regex as baseline; tokenize initials, hyphen/apostrophe, genitive case, titles (κ., κα., δρ., πρόεδρος, διευθυντής, βουλευτής), verb patterns, legal form ΑΕ/Α.Ε./Ο.Ε./Αδελφοί/υιοί, uppercase and surname-first row; cross-line candidate only within same block, max span length tested | title alone, generic Τράπεζα, geographical adjective as standalone name, uppercase header, honorific followed by role → negative |
| Lexical proposals | n-grams length 1–8 over valid token boundaries in candidate-bearing units, POS/shape patterns, local name/organization suffix lexica + gazetteer and collocations, stoplist with reason | unseen name from capitalization or capitalized headline; no dictionary membership prerequisite; one-word surname allowed incomplete, not full identity |
| Context model | Stage L0 rules; L1 linear-chain CRF or averaged perceptron over shape+char ngrams+surrounding tokens, BIOES; L2 optionally local multilingual transformer token classifier fine-tuned with Greek historical annotations; overlapping windows 256–512 model tokens, stride 64, merge by raw span, split nested tags through span classifier | modern vs polytonic/monotonic Gutenberg, OCR broken glyphs, English/French company suffixes, no remote AI API |
| Layout row model | infer column headings and category → candidate cell span with page geometry; repeated header and ditto resolution only with linked antecedent and manual confidence | surname-first, capitalized all letters, directory trade name, bank account row; unknown inherited cell not filled silently |

Deduplicate exact spans/types, retain alternative boundaries if conflict or nested. Compare span options by calibrated probability, rule/source type, anchor quality, capitalization reliability. Do not blanket prefer longest: `Εθνική Τράπεζα της Ελλάδος κατέβαλε` ORG boundary must end before verb. Candidate merger uses max/evidence method as feature to train held-out ranker; do NOT combine correlated methods by naïve product probability. Candidate cap by page is a performance guard not logical stop: partition long blocks, checkpoint and continue; report cap/backlog. Unknown forms from all sources remain in discovery inbox; repeated occurrence prioritizes review but not certainty. Train/measure open-world only after **masking known dictionary and external IDs for test entities** and keeping their documents disjoint from training.

Algorithm:

```text
for unit in eligible_units(snapshot):
    ensure_hash_and_anchor(unit)
    layers = text_layers(unit)
    proposals = struct(unit) union known_lexicon(layers) union rules(layers)
    proposals += open_span_proposals(layers, layout)
    if approved_model_for(unit.language, genre): proposals += local_NER(layers)
    for span in merge_exact_keep_ambiguity(proposals):
        raw_ranges = reversible_projection(span, layers)
        if impossible_anchor(raw_ranges): quarantine(span); continue
        save_mention_and_votes(raw_ranges, span.type_hypotheses)
    checkpoint(unit, counts, errors)
```

NER scores record `p_span_type_correct` calibrated on held-out manually labeled historical units by task/genre; if no viable calibration, label `rule_candidate` and show raw score only as ranking, not probability. A candidate may be detected by one channel only; low confidence not necessarily non-entity. Do not silently drop non-title hits, unknown words or underrepresented women/occupations; evaluate per name form, genre, date, OCR quality and population subgroup where ethically available, not inferred sensitive traits. If source lacks names, use no candidate and QA sampling.

### 4.3 Greek historical normalization — multiple views, not one destructive key

`display_raw` exact, `NFC`, `casefold`, `accentless_fold`, `token_key`, `surname_first_candidate`, `initials_key`, `translit_variants`, `ocr_variant_candidates`. Αλέξανδρος vs Αλεξάνδρου can be morphological forms of same given name, also patronymic/surname; mark hypothesis, no automatic lemmatization collapse. `Ἀνδρέας`, `Ανδρέας`, `ANDREAS`, `Andreas` alternate search representations; opposite direction transliteration is ambiguous. `Ι.` might be Ioannis, Iakovos or letter I; retain literal. Distinguish female forms, genitive, maiden/married names only through explicit source or curated alias. Distinguish companies with identical trade names in different cities/years; `Α.Ε.` stripped into a **blocking** form only, not canonical identity. Recognize historical spelling `Ἐθνικὴ Τράπεζα` and shorthand `Ε.Τ.Ε.`; abbreviation may be many entities. No nationality/religion/ethnicity guessed from names. Use Unicode codepoints for text indexing; if JS uses UTF-16 indices, API returns raw range plus validated mapping, renderer uses conversion. Preserve original text and raw offsets on every change.

### 4.4 Provisional identity retrieval and NIL detection

For each mention, retrieve union candidates from existing `entity`+`alias` in active version and provisional clusters (not existing truth). Blocking rules deterministic and indexed: exact external ID (same namespace), exact raw normalized form and kind, rare surname+given initial, ordered/unordered tokens for surname-first, char trigram similarity, translit or edit variant, organization distinctive tokens+jurisdiction/era, nearby observed affiliations/role/place **when explicit and allowed**, optional local dense textual embeddings (vector is retrieval aid not edge). Each block's cap 50, union scored up to 200 prior to final top-20; too-large blocks flagged and subdivided, unknown not dropped. Frequency-weighted names: common Παπαδόπουλος ≠ distinctive rare surname. Compute blocking recall@200 on gold true pairs before classifier; falling below target triggers more blocking or defer. Unseen mention with no retrieved viable candidate goes to `NIL_candidate`, not automatic creation.

Feature vector for pair `(m,e)`: exact/normalized similarity, Jaro-Winkler or normalized edit distance, char trigram Dice, initials agreement, ordered tokens, rare-token IDF, explicit same external ID, consistent type, script translit match, compatible temporal ranges, geo/jurisdiction and organization identifier/corporate legal form, explicitly anchored role/context match, known conflict evidence, anchor quality, mention completeness, source family. Missing features represented as indicators + null, never assignment of zero evidence; negative evidence distinct. Use `s = w0 + Σw_i f_i` logistic model trained on true/false pairs (or learned Fellegi–Sunter `log(m/u)` per comparison with dependence tested). Baseline heuristic ranks but cannot auto-accept. Fit with group cross-validation, hard negatives same surname/initial/place, no class-balanced posterior used without calibration to deployment prior. Evaluate distinct entities, not random mentions. Optional gradient-boosted trees if lift in held-out high-precision region, explain top features and contradictions. Embedding model only optional retrieval/ranking, not required.

Hard constraints: verified different same-namespace unique external IDs where authority semantics justify distinct identity; verified distinct entity types (person vs company); impossible simultaneous legally distinct entities; documented contradictory birth/death dates (role dates after death evidence conflict, not automatic impossibility if retrospective mention); mutually exclusive corporate registration/lineage with distinct legal persons. Uncertain dates or generic titles **soft** not hard. Support historical same name in different years; rebranding vs legal succession; merger event is not identity. Namesake, same address, kinship and co-occurrence don't prove identity. A date printed on retrospective source is not individual's event date. No aggressive mass merge.

Decision policy initial proposed, calibrated on held-out sample before activation:

- `p_link >= .995`, runner-up margin ≥.10, full anchor path, no hard conflicts, documented unique matching ID or ≥2 compatible non-name attributes from evidence: high-priority suggested link. **Human accepts, no automatic canonical merge or new historical claim.** Model can auto-propose, not promote. Existing deterministic source-local ID mapping authorized by ontology adapter may continue under regression/namespace tests.
- `.70 ≤ p_link < .995` or narrow margin → ambiguous review, show top 5 and why; p is model output not historical truth. Lower probabilities: retained other options; `NIL` estimated via separate calibrated/no-match classifier or explicit feature margins.
- `NIL_candidate` if no supported existing entity; create provisional cluster. New entity review needs a verifiable mention, disambiguation evidence (e.g. explicit full name+role/place/time or provider identifier), known-search receipt, and reviewer adjudication. Single partial surname/only initial remains unresolved unless source uniquely identifies; other evidence not required to be independent merely for observing a name, but stronger identity claims need corroboration. One documented unambiguous directory row can establish a source-local entity without falsely claiming comprehensive identity. Multiple unrelated candidate names do not cap count.
- `defer` for ambiguity, source inaccessible or insufficient context; `reject` for non-entity or clearly wrong pair; allow re-evaluate when new source/alias arrives. Review priority cannot auto-assign historical status. Needs independent review if contested or merge/split impacts ≥2 established profiles, and reviewer confirms blast radius. User can approve batches of explicitly equivalent low-risk source-local matches with individual receipts, never blanket approval of candidate name keys.

### 4.5 Constrained clustering and identity graph

Start each unresolved mention as singleton; construct scored pair links using blocks. Build provisional clusters using complete-link conservative agglomeration or constrained correlation clustering on small blocks: strong link plus compatible attributes, check every hard cannot-link before union; reject transitive bridge `A≈B≈C` if `A≠C` or unsupported A–C. Default no union across contradictory identifiers, ambiguous common names and person/organization category. Pair scores alone never produce canonical cluster. Record supporting edge ids, conflicts, alternative cluster assignment, version. For large blocks, shard by kind/date/jurisdiction and maintain cross-block option queue; avoid O(n²). Later compare pairwise and B-cubed cluster precision/recall, entity-level fragmentation and overmerge; conservative metric emphasizes avoiding false fusion. Stable provisional IDs persist via membership revision and supersedes/redirect mapping rather than hash-of-name. Merge is a versioned redirect over old entity IDs (no deletes, new revision); split creates new IDs and remaps only reviewed mentions/claims; earlier as_of queries remain reconstructible. Before promotion compute affected claims, edges, observations, reviews, exports and caches. Rebuild only affected dependencies and report old/new counts. Undo restores interpretation via inverse decision, not raw database overwrite. A claim involving now ambiguous identity becomes contested/unresolved rather than assigned to guessed split entity.

### 4.6 Discovery ranking, review UX and metrics

Prioritize review with score `0.30 * novelty + 0.25 * evidence_quality + 0.20 * expected_information_gain + 0.15 * source_diversity + 0.10 * rarity_or_gap` (each term [0,1], absolute weights proposed; not a probability or power score). Novelty = probability of NIL if calibrated, otherwise explicit unmatched status. Source diversity based on deduplicated known origin groups; unknown origin yields unknown flag not independent. Frequency uses `log1p` capped per origin, don't prioritize celebrities just because press volume. Reserve at least 20% quota for random/error-stratified rare, low-confidence, low-quality, one-off names to avoid feedback loop. Rank by task type and scope, display components. Reviewer sees original/source locator, exact raw text, name forms, entity candidates with differences, timeline, counterevidence, prior decisions, accepted/continue/ambiguous/wrong type controls. Person and organization inboxes separate; ambiguous third filter, no incorporation into canonical home counts. `new_mention`, `unique_name_forms`, `unmatched_form`, `new_entity_proposal`, `accepted_new_entity`, `linked_existing`, `unresolved`, `non_entity`, `rejected`, `split_resolution` distinct counters; report review throughput and yield with denominator/confidence interval. A lower number of entities after removing false merges may be a success.

## 5. Relation, event, numerical and factual extraction (cycle 5)

### 5.1 Typed extraction registry (open information extraction is a suggestion channel)

Ontology predicates mapped to actual versions from TB064 + live. Extraction candidate requires `subject mention/id, predicate candidate, object mention/id or literal, source anchor(s), modality, polarity, time bounds, direction, role qualifier, sentence/table context`. Sentence splitter historical abbreviations, paragraph/layout blocks; relation candidates within shared clause or explicit row schema. Start with deterministic trigger patterns and argument roles + doc genre. Add local dependency parser only if historical gold improves; train span-pair classifier with negative, inverse, no-relation, negated/reported/planned/hypothetical cases. N-ary events represented as event + participant roles (not pairwise clique). Coreference only explicit apposition, anchored same row/list, versioned high-precision suggestions; "ο ίδιος"/pronouns ambiguous across sentences/turns defer. Never coerce generic `related_to` into friendship or control.

| Predicate/event families | Argument contract | Minimal textual evidence and pitfalls |
|---|---|---|
| Birth/death, education, employment | PER, place/ORG/date, event type | biographical sentence with subject; mere residence not birth, retrospective date explicit |
| Appointment/retirement/office/board membership | actor PER/ORG + role + institution + date | distinction election/nomination/appointment/assumption/resignation; board list as snapshot, not inferred uninterrupted term |
| Family | PER×PER, directed typed kinship/marriage, point/interval, source | explicit wording and identities; no shared surname or inferred kinship from business partnership |
| Organization creation, renaming, liquidation, merger, succession | legal entity IDs + event + dates/jurisdiction | predecessor/successor ≠ identity; legal dissolution not absence in catalog |
| Ownership and holdings | holder, issuer, class, as_of, amount/share, denom, legal/beneficial/vote/control scope | explicit share register or report; capital subscription not current holding; board role not ownership |
| Loan/credit/guarantee | borrower, lender, guarantor, facility/transaction refs, stage, amount, dates, terms | requested/proposed, approved, signed, committed, disbursed, outstanding, repaid separate; currency/amount scope; guarantee not loan |
| Procurement/state support/legal instrument | body, contractor/beneficiary, legal reference, award/payment/exemption type, effective date | inclusion in decree may grant eligibility, not prove actual payment or benefit amount |
| Shipping/trade/assets | vessel/asset, owner, operator, seller,buyer, port, voyage, cargo/time | vessel same name not same object; vessel number namespace and period; transfer agreement vs completed registration |
| Geographic/industrial institutions | org/facility/place, role of location, coordinate precision, validity | HQ differs from factory; historical boundary not today's inferred polygon |
| Monetary/statistical observations | subject, metric definition, period, unit,currency, vintage, scope | date and unit headers mandatory; distinguish stock/flow, gross/net, consolidated/company, requested/realized |

Every high-risk claim (family, control/beneficial ownership, official wrongdoing, contentious political relationship) requires explicitly anchored evidence and review; no inference from correlation, proximity or model score. Claims about living/private persons especially restrict data to relevant lawful public historical evidence, minimize addresses/contact details, sensitive attributes, no profiling or hidden surveillance. Source mentions may report allegations: attribute reported claim to the author, preserve denial/counterevidence, never promote as established fact solely due to publication or narrative repetition.

### 5.2 Event linking and data fusion

Event ID is not a document ID. Candidate event blocks `(event_type, time_bucket, canonical_entities, transaction_ref)`, using date intervals and known identifier scope. Score references, participants/roles, amount+stage/currency, place/contract number, explicit relationship; conflicting stages != duplicate event; a loan facility can contain several disbursements. Identical amount and entities on different days may represent different movements. Group multiple sources as evidence of same proposed event with origin group dedup. Preserve distinct source-local claims even after event canonicalization. Event metadata records doc date, effective date, period, observation as_of, ingestion cutoff. Factual graph only from accepted endpoint IDs and claims, include competing versions as contested. Inverse predicates generated as analytic view using ontology inverse (e.g. lender_of vs borrower_of) and not stored as independent evidence. Temporal transitivity only when formally sound with matching scope and intervals; kinship and control never generalized by path without explicit method and label.

### 5.3 Table and numeric pipeline

Detect table by PDF geometry/line boxes or structured row/column extraction; use existing parser candidates then template-specific grid/column heuristics; store each cell coordinates/text, row/column associations, header hierarchy, page links and footnotes as anchors. For merged cells, repeated headers, continuation pages and ditto marks, explicit inherited context pointers. Validate vector/grid match against rendered page. Parser output exact raw token plus deterministic normalization:

- European `1.234,56` = 1234.56 if template locale documented, `1,234.56` opposite; `1,234` without locale/scale potentially ambiguous → alternatives/quarantine. Parentheses are negative only if table convention known; dash = missing unless legend defines zero. `—`, `…`, blank, suppressed, unavailable, not applicable separated. Preserve zero stated, and negative signed figures allowed by metric semantics. Check OCR arithmetic confusion; never auto-correct number to balance. Units `χιλ.`, `εκατ.`, thousands, millions, percentages explicit scale and multiplier. `Decimal` or minor units exact per currency era; no float storage for financial identities.
- Period end vs report publication date; series definition/version, nominal vs real, currency and denomination/reforms, company vs group, accounting basis, vintage/restatement, gross/net, annual/cumulative, stock/flow. Ambiguous metadata (e.g. currency missing) quarantines comparison, not extraction. Exact conversion only with explicitly cited rate definition/date/source/method, preserve original. Deflate base-year `real = nominal * CPI_base/CPI_t` only comparable currency and suitable index. FX conversion separate nominal analytical view; no implied annual exchange rate preference. Percentage numerator and denominator share class/total units tied to as_of and exact context; bps representation when exact or record precision. Use rounding tolerance from displayed precision and number of summed components (`Σ half_unit`), not fixed arbitrary adjustment.
- Reconciliation: accounting `A - (L + E)`, subtotal totals, shares sum ≤100% by class/perimeter, flow vs stock reconciliation where opening/closing and all reconciling adjustments known. `residual` + tolerance + interpretation; `unreported` not redistributed; failures show both original and derived residual, no automatic correction. Duplicate event/flow groups reviewed before aggregation. Numeric conflicts between comparable scope preserved with origin and confidence tiers; outlier detector only proposes inspection.

### 5.4 Extraction risk and confidence

Use chain gates, not a single combined confidence. `anchor_valid`, `span_correctness`, `identity_status`, `predicate_score`, `numeric_parse`, `temporal_scope`, `source_assessment`, `claim_assessment` all separate. Field-level quality flags propagated into publication. Optional learned relation/sequence model output calibrated only by held-out task, source family and date strata. Untrusted LLM/local model proposal if later allowed must output schema JSON with exact spans and `abstain`; verify every source pointer, reject hallucinated argument/number/date, no automatic text synthesis. NLP Fact Checker deferred per master; extraction models may operate locally solely to create evidence-anchored candidates. Artificial/augmented variants marked synthetic and never in historical world.

## 6. Learning, evaluation, benchmark and feedback (cycle 6)

### 6.1 Gold dataset construction, not training on the test set

Manual annotation guidelines v1 before training: raw span boundaries (include surname/initials, exclude titles unless official org name); nested names, unresolved strings, explicit vs inferred roles, quotation/negation, numeric unit/period, source anchor, context, entity linking with NIL and known ambiguity. Annotators read original page/line and can label `uncertain` / `can't_read` rather than guessing. Two independent annotations on 20% (and all contentious identity splits/high-risk claims); adjudicate conflict; record disagreements and annotation guideline revision. No claim independent reviewer existed during this design. If only one reviewer available, report label limitations and don't pass high-risk release.

Initial targets for staged gold collection (proposed minimums, not measured):

| Task | Minimum frozen initial gold | Stratification and test method |
|---|---|---|
| Layout/OCR | 300 pages with exact transcriptions/blocks; ≥50 degraded/polytonic, ≥50 tables/directory pages (overlap allowed) | source family, decade, native vs OCR; CER/WER and cell/row association, human readability |
| NER | ≥3,000 units, ≥8,000 manually annotated entity spans (≥1,500 ORG, ≥300 hard NIL/new; if fewer, extend sampling); include 20% zero-candidate units | train/dev/test grouped by work/version+origin; 60/20/20 target; hold oldest/late period and one entire source family out as separate challenge; unique person/ORG open-world masked set |
| Identity | ≥2,000 pair labels with ≥1,000 difficult negatives (common surnames, variants, adjacent roles), ≥500 mention groups with NIL/known assignment, ≥100 clusters | never split same entity across train/test for entity-level challenge, origin group folds; blocking recall and pair/class metrics, calibration, overmerge/split |
| Relation/events | ≥1,200 positive candidates across key supported predicates and ≥1,200 negative/ambiguous pairs, ≥300 grouped events | annotation from raw source incl. negation/stages/inverse, endpoint accuracy and event-level dedup; predicates with <50 gold positives candidate-only |
| Monetary/table | ≥500 cells incl ≥150 tricky/negatives, ≥100 complete tables (overlap), ≥100 facility stages/flow event groups | exact Decimal/scale/currency/period/header context plus reconciliation and duplicate events, full cell tuple accuracy |
| Retrieval | ≥150 manually authored queries (existing Master G3 ≥100), relevance judgments from original source, counterevidence | source/decade/type mix, phrase/translit and NIL queries; recall@20/100, MRR, nDCG@10, abstentions; qrels incompleteness caveat |
| Network/statistics/lab | synthetic planted small graphs/table cases + independent ≥50 real dossiers/measurements across at least 3 source families if accessible | exact brute-force for small cases, missingness, sensitivity, manually check edges/units and source closure; real validation blocked if source missing |

Random seed fixed by fold config; keep `group_id` based on independent work/origin/edition lineage, entity cluster, duplicate page and template family. Construct components for shared work/entity in disjoint open-world split (may form giant component; report if impossible and create separate leave-family and entity challenge, do not claim independent split). Do not train on annual report extracted twice or future evidence to predict historical cutoff. Temporal cutoffs specify historical time AND knowledge acquired_at. Adapt on dev only; test used for frozen release; once inspected for tuning, new immutable test required. Label provenance rights documented; pseudonymized annotation metadata; no personal private data export. Gold train can use weak labels as separate weights, no weak predictions in test ground truth. Report dataset cards (coverage, prevalence, dates, sources, redaction limits, class distribution).

### 6.2 Recommended baseline-to-model progression

1. Baseline B0 current title/known/structured regex (pinned code), B1 expanded rules+open proposals+layout. Compute exact and relaxed metrics; identify failure by bucket. Freeze manifest+code hash.
2. Local ML B2 train token shape/char-ngram POS features CRF; for resolution logistic/Fellegi–Sunter; relation classifiers logistic/linear; allow class weights review, hard-negative mining train only. Fix seed, optimize span F1 on dev with precision floor; retain B1 union and measure ablation (rules, dictionary, layout, model).
3. B3 optional local transformer multilingual model (candidate architecture XLM-R/Greek models; exact weights/license/memory verified before install). Tokenizer offset alignment tests; experiment fine-tuning with max sequence 256/512, overlap 64, learning rate grid {1e-5,3e-5,5e-5}, batch effective {16,32}, up to 3–10 epochs early stop on dev, seeds {11,23,47}, gradient clipping, layer freeze or CPU/offline fallback. These are experimental search parameters not required hardware commitments. Evaluate older Greek/domain transfer, ORG/PER NIL and OCR subgroups; activate only with measurable lift and budget. Training optional on available local hardware or explicitly authorized free runner with license-safe dataset; **never ship local DB or restricted raw texts to runner**. Model weights external downloaded only after rights/hash/size verification, offline inference. Do not require GPU or cloud billing. Rule/CRF fallback on constrained PC.
4. Model registry every job: source data manifests, license/compliance check, training code git sha/dependency lock, seeds, fold ids, metrics incl. baselines+CI, calibration data, hardware/memory/time, exported weights hash; `draft → evaluated → approved → active → retired`, allow rollback. Dry-run shadow output side-by-side, review disagreement without polluting canonical. Approve with exact version, not latest label.

### 6.3 Metrics, calibration, deployment gates

Report micro/macro F1, precision TP/(TP+FP), recall TP/(TP+FN) (class-specific; undefined denominator reported not 0), exact spans+type before relaxed overlap (overlap diagnostic not canonical success), new-name recall with dictionary masked, per-source and rare-form metrics. Top-k link retrieval recall, pairwise and B-cubed precision/recall, NIL precision/recall, cluster overmerge rate. Calibration: group-separated validation, reliability curves, Brier score `mean((p-y)^2)`, ECE with 10 equal-count bins and min bin support; compare logistic Platt/temperature scaling or isotonic when data suffice, report support. Confidence intervals 95%, bootstrap 2,000 resamples by origin/work cluster (and by identity where appropriate), not individual correlated spans; binomial exact for independently adjudicated risk sample only; include no-data and uncalibrated strata. Select model by threshold and cost, not single global accuracy. Fit per-family calibrator only if enough data (at least 200 calibrated examples including positives/negatives); otherwise pooled calibrated with caveat or score-only and abstain. Cost of false merge > false split: provisional loss `10*false_merge + 1*false_split + 0.2*defer` tuned with reviewer; hard guard remains no automatic promotion. ECE target ≤.05 on overall calibrated holdout, show interval. Use coverage-risk curves; abstention explicitly counted.

Proposed release thresholds (ALL pending live measurements; if gate fails narrow supported scope or continue candidate-only, don't tune test):

| Gate | Target / test |
|---|---|
| DQ-1 integrity | 100% input hashes match receipt; 100% declared exact anchors reproduce; no new orphan IDs, cross-world leak, silent deletions, raw mutation, unresolved endpoints promoted; count reconciliation, deterministic replay |
| NER candidate usable | exact PER precision ≥.90 recall ≥.80; ORG precision ≥.90 recall ≥.75; 95% work-cluster bootstrap lower precision bound ≥.85 for each; unseen-entity recall ≥.70 per supported class. One-family or decade <.65 recall stays labeled weak/unsupported. Report candidate quality even if it fails. |
| Link candidate | blocking recall@200 ≥.98; top-20 recall ≥.95 on known true matches; suggested high-confidence link precision ≥.99 with 95% lower bound ≥.97; NIL precision/recall ≥.85 overall; B-cubed precision ≥.98, recall ≥.80; zero hard constraint violations. No claim of perfect precision from tiny sample. |
| Claim candidate | exact argument+predicate+polarity+qualifier precision ≥.92, recall ≥.70 per supported predicate-family; entity linking error end-to-end included; unresolved or low support → review only. All reviewed promotions exact anchor and scope; high-risk manual double-check. |
| Numeric candidate | exact `(value, unit, currency, period, perimeter, basis)` accuracy ≥.97 on supported templates, ≥.90 degraded, 100% detected mismatch in curated hard examples; financial release requires each included amount reviewed if template gate fails. |
| Retrieval G3 | recall@20 ≥.90 on adjudicated known-evidence set master; nDCG/MRR reported, no-hit and unknown access states; exact provenance link pass. |
| Analytics | exact/optimized equality for small fixtures (exact decimals/rationals; approximate algorithms agreed tolerance); bootstrap/simulation coverage according to preregistered target, no unsupported aggregation; all input locators reachable; independent real review. |
| Operational | target budget set after real PC precheck, no busy UI during jobs, crash/retry/replay/resume/undo tests, snapshot deterministic, previous UI/knowledge regressions pass. |

For a high-precision sample, e.g. 0 errors in 300 independently labeled links does not prove zero population error; report uncertainty. Construct minimum support per subgroup and exact # independent origin groups. Set promotion thresholds on dev then lock; evaluate test once. Low-confidence false-negative audit includes random zero-result units and exhaustive sample; active learning acquisition by uncertainty + diversity + coverage gap, not just model confidence. Prioritize reviewer effort but retain random sample for unbiased accuracy estimates with inverse-probability weights and query budget. Model corrections append gold training labels only after adjudication; never learn from an unreviewed prediction.

## 7. Historical graph, economics and quantitative history (cycle 7)

### 7.1 Snapshot and graph contract

One historical snapshot for all queries. Project canonical reviewed claims with their qualifiers, origin, anchor, valid interval and knowledge cutoff. Layers directed per ontology: `kinship`, `office`, `board`, `equity`, `vote`, `documented_control`, `credit`, `guarantee`, `trade`, `asset_transfer`, `membership`, `legal_event`, `geography`. Mention/co-occurrence layer is mechanically indexed and explicitly non-factual; don't project it onto factual layers or sum degrees of different semantics. Node types include person, organization, public institution, asset, place, event. Parallel events retain IDs; distinct claims supporting same relation are provenance, not additional edge weights. For organization-to-person role, preserve event/as_of rather than accidental interval. Group definitions (`historical_documented`, `query_defined`, `computed_cluster`) versioned and separate; query membership can overlap; count DISTINCT entity IDs; unknown membership not negative membership. Existing D45 outputs reused only after active behavior and input contract verification. Network projection exposes accepted/possible/contested layers separately with user toggles.

**Operations, method and limits:**

| Method | Concrete algorithm | Controls/interpretation |
|---|---|---|
| Ego network | BFS/DFS typed neighbors radius 1–3, stable sorted traversal, cap initially 500 visible nodes, pagination with total and omitted; adjacency CSR for batch; edge details by claim ids | no truncation silently; for temporal paths, each step feasible at date, not just static union |
| Interlocks | join role tenures of same person across distinct orgs; sweep start/end to find exact overlap; point evidence supports only point-overlap; possible vs definite separate | no invented tenure; same board list may give overlap snapshot only; employee/board separate |
| Temporal paths | event sequence with nondecreasing (or strictly increasing for sequential causation search) time using sorted edges, time-respecting BFS label earliest arrival and witnesses; interval uncertainty enumerated/possible bounds with cap | equal date events lack internal order; no causal claim; reverse path only where edge symmetric/declared inverse |
| Metrics | degree/in/out by layer, weighted only meaningful additive measure, harmonic `Σ(1/d)` for reachable others, betweenness Brandes exact for bounded graph; seeded sampled pivots for large graph, PageRank if directed link semantics justify with declared damping, connected/strongly connected components, articulation on appropriate undirected layer | graph coverage, missingness, sensitivity and normalization n explicitly; not authority/power rank, no person-wide composite; isolate components from missing data |
| Communities | baseline connected components and label propagation; optional Leiden (local library/license verified), resolution sweep {0.5,1,1.5,2}, ≥20 seeds, ARI/NMI stability and event/time-window sensitivity | computed partitions != actual social groups; no clandestine group labels; compare known membership as reference, not truth for all data |
| Motifs | enumerate typed two/three-edge patterns with constraints and lag (credit→investment, appointments→subsequent financing); adjacency joins keyed by middle node and date; count distinct event IDs, no duplicated source | use matched time/sector/degree-preserving null, not raw association; pattern is hypothesis, not proof funding flowed through path |
| Link prediction | only suggest verified research tasks: common neighbors (typed time-compatible), Adamic-Adar or resource allocation in suitable layer, logistic feature baseline; optional embeddings for retrieval; holdout by date AND entity/source, hard negatives are unknown vs verified negative distinguished | never promote predicted family, control, or misconduct edges; test precision@K vs reviewer baselines, counterevidence; absent graph edge not true negative |
| Change detection | compare two snapshots with added/persistent/not-observed/conflicting relations; decompose sources vs claimed valid periods vs acquisition changes | disappearance from records ≠ resignation/dissolution; track coverage cohorts and comparable denominator |

For null networks, randomize only permissible comparable directed typed edge endpoints within time/sector blocks while preserving in/out degree, reject impossible self-loop/constraints, report feasible swap mixing diagnostics. At least 1,000 draws for initial descriptive empirical null, `p=(1+#null statistic >= observed)/(B+1)` one-sided preregistered or two-sided rule fixed in advance. If no valid null or weak mixing, no inference. Correct expected false discoveries (BH if independence/appropriate positive dependence defensible; otherwise BY/permutation family-wise/holdout); report q-values, effect size, family definition, multiple-testing count and sensitivity. No statistical evidence about guilt/coordination from motifs or graph structure. Approx algorithms compare exact fixture and seed sweep, report error bar.

### 7.2 Capital, ownership and cashflow (economic invariants)

Direct ordinary equity share fraction `w_ij` holder i → issuer j at exact compatible date/share class. Separate matrix for equity, voting rights, documented beneficial economic interest, actual exercised control (not derived threshold by default), debt and guarantees. If direct share fraction missing, maintain explicit residual unknown. For a known acyclic chain A→B=0.6, B→C=0.4, path interest .24 in this conditional model; sum disjoint valid paths only after checking no class/denominator duplication and shares represent ordinary comparable economic rights. Voting chain outcome cannot be inferred as product of equity shares. Share registers include nominal capital vs paid-up, votes per share, treasury shares, options/special rights and shareholder agreements only when documented; no implicit control inferred from threshold. Never label anonymous residual or boundary entity ultimate beneficial owner.

For cross-holdings choose issuer-oriented system: `C[i,j]` = share of company j held by interior company i (columns issuer); `E[a,j]` external holder a fraction of j. Add unknown external residual per issuer `r_j=1-Σ_i C[i,j]-Σ_a E[a,j]` only if all known fractions same basis with positive residual; otherwise no solver. Desired attributed economic fractions external→interior `X = E + X C`, so solve `X(I-C)=E` (sparse SCC decomposition large; dense exact rational fixture small). Detect closed strongly connected components, singularity or near-singularity/condition number, duplicate path/denominator, >100% shares. Require absorbing structure and meaningful ordinary pro rata assumptions; unknown shares/gaps as separate external nodes/bounds, no invented individual beneficiary. Test column sums reconcile to 1 with residual when full allocated; if normalization uncertain or spectral radius close to 1 show blocked. Example synthetic 2-company cross-holding A↔B with C[A,B]=.20, C[B,A]=.30; external .70 and .80 respectively; det=0.94; solver normalizes each company attribution only under stated ordinary-share assumptions. Explicitly label the results **economic attribution scenario**, not legal ultimate ownership. Alternative for partial rights LP bounds only well-defined linear constraints; product path intervals via exact nonnegative endpoints if no dependence or use constrained optimization; disclose looseness. Do not automatically turn bounds into point estimate.

Capital concentration: HHI `Σ s_i²` within one date/class/perimeter/denominator. For known shares sum c, residual r, partial index lower bound known HHI (arbitrary many unknown holders) and upper ≤ known HHI + r² **if unknown mass belongs to additional distinct holders only**. If it could belong to existing holders, upper allow assign all r to largest known holder; state assumption. With known residual count n, lower additional r²/n under equal allocation. Show coverage c and bounds; no automatic renormalization over known holders. Lorenz/Gini only with justified comparable population weights/full membership or explicit sample/selection, not across incomparable historical currencies. Top-k share ranges conditional unknown/residual. Debt exposures use outstanding and exact period; disbursements flow only count actual distinct movement ID; approvals/commitments analyzed as separate stages. Exposure paths do not imply money movement or share ownership.

Example NIBID/ΕΤΕΒΑ investigation (real research scope, not new verified numbers): loan proposal, approval, signed agreement and actual disbursement must appear in separate columns with document anchors. Existing reporting date for an observed board not installation/tenure. Support contract IDs for stage linking, look for signed documents and drawdown ledger rather than extrapolate from proposal. Compare board interlocks and lending evidence only on definite compatible dates; a statistical pattern remains an inquiry. Use official financial and corporate register sources where available.

### 7.3 Statistical data model and time series

Build fact table/view keyed by entity/system, metric definition version, vintage/as-of period, geography/jurisdiction, source, scope, unit, stock/flow, price basis, accounting standard. Comparability predicate validates every dimension or documented conversion formula. No total if mixing currencies, fiscal/calendar dates, nominal/real, balance sheet stocks across periods, consolidated+subsidiary (double count), loans approved+disbursed. Missing mechanisms explicit: `not_collected`, `inaccessible`, `not_reported`, `not_applicable`, `suppressed`, `not_identified` vs true zero; unknown proportion and vintage differences in all summaries. Descriptive analyses with incomplete sampling labeled observed corpus, not population. Weighted estimates only with known sampling weights or defensible model; no census extrapolation from text frequency. Provide data availability heatmap time×source×genre; changes in OCR/coverage as competing explanation. Record denominator/coverage confidence; intervals by origin or cluster.

- Time series: exact observed points, not interpolate silently; display gaps and optionally separate imputed scenario. Growth `100*(x_t/x_{t-1}-1)` only nonzero comparable denominator and positive-ratio interpretation; negative/zero base abstain or show difference. CAGR `(x_T/x_0)^(1/n)-1` only valid positive values, year interval known, no misleading extrapolation from gaps. Deflated economic series use documented deflator and base. Smoothing moving median/rolling windows with min observations and gap awareness, raw always visible.
- Change point: baseline one-break least squares compare no-break, enumerate min segment length 5 comparable points, cost sum squared errors around segment mean (robust median alternative), penalize by preregistered penalty and avoid overfit. Later PELT objective `min Σ C(segment)+β*m`; gap policy and time weighting; benchmark planted breaks, no-change false alarms, minimum length, location error. Scan changes in source coverage before historical change claim. Bootstrap significance only under appropriate temporal dependence; block bootstrap with declared length and sensitivity.
- Outlier: group by comparable metric/source/era, robust median and MAD (`0.6745*(x-median)/MAD`), if MAD=0 no standardized score; initial abs>3.5 flags review only. For irregular sparse periods show difference + context rather than AR prediction. Missing cannot be imputed as 0. Distinguish parse errors, revisions, genuine large observations; reviewer decision recorded.
- Correlation: Pearson/Spearman within meaningful aligned observations and sufficient sample; temporal dependence, selection, common trends; report N, CI, scatter, lag choice and exclusions. Do not call correlation causation. No association inferred solely from co-mentions. Multiple comparisons registered/family corrections as above. Panel estimates compare shared units and interval coverage; not extrapolate outcomes for unknown populations.

### 7.4 Spatial/temporal historical systems and population

Versioned place identity, multilingual names, jurisdiction geometry validity from documented GIS sources with coords precision, location type (birth/work/HQ/asset/port), exact locator retained. Geocoder search candidates country/time/administrative hierarchy; no guessed point, city centroid only with `precision=city` and visibly approximate; unknown/cannot match not plotted as default zero. Historical boundaries and administrative changes as events; current boundaries not substitute. Compute proximity within uncertainty and valid CRS (distance geographic/appropriate projected) and label approximate. No home addresses of living/private people displayed as default. Aggregate region counts of observed distinct resolved entities and person-years only when coverage and dates support; suppress overly small sensitive groups if needed; never infer census size, demographic characteristics or group membership from surname. Historical social mobility/cohort transitions require explicit linked event records and denominator of eligible observed cohort; left/right censoring and missing careers separate. Survival analysis (Kaplan–Meier baseline) only known entry/event time with defensible censoring, not absence from registers = death or company dissolution. Social reproduction examines documented parental/child roles/institutional careers in cohorts with verified kinship; no prediction of personal traits or family networks from name alone.

### 7.5 Econometrics and computational laboratory (after 4.4→6.0 gates)

A research design is versioned object: question, estimand, unit/treatment/timing, comparison/cohort, outcome, causal DAG (assumptions not learned facts), measured confounders, missingness, identification criteria, pre-specified model and diagnostics, alternative explanation, evidence manifest and statistical protocol. Default `descriptive` until credible design. Examples: policy/credit eligibility change vs documented industrial output, pre/post with comparable untreated units and independent time coverage. Difference-in-differences `Δtreated−Δcontrol` is descriptive until parallel counterfactual trends, overlap, no inappropriate spillovers or anticipation and consistent measurement assumptions addressed. Staggered adoption compare cohort-time estimator not naive TWFE where heterogeneous effects; event-study leads/lags, clustered errors at treatment assignment level, sensitivity to pretrends/composition/types/time; small clusters flag unreliable conventional SE; placebo dates/outcomes, negative controls and alternative confounders. Interrupted time-series baseline compare detrended pre/post with enough comparable observations and sensitivity to concurrent shocks; synthetic control only with usable pre-period fit and plausible untreated donor pool, placebo ratios. If identification fails output `not_identified` / `insufficient_data`, not a causal sentence. Hypothesis comparisons report effect and uncertainty, not binary significance. No recommendation to act against named people.

Historical counterfactuals are scenario models not reconstructed facts. Simulations e.g. input-output Leontief `(I-A)^{-1}d` when coefficients/period/perimeter documented and productive matrix (spectral radius <1); alternative parameter scenarios and sensitivity, no macro result from incomplete micro loans. Monte Carlo propagate uncertainty as model assumptions: choose justified distributions from known error structure or scenario grids; unknown archival totals lack distribution, use bounds/abstain. Synthetic simulations physically separated by world. Reproducible seeds, exact inputs, versions, event IDs, parameters, assumptions, outputs distributions and sensitivity. Benchmark on planted synthetic truth then independent historical case; full dependency closure back to sources. This is expansion of TB314, not a second lab.

## 8. Retrieval, hypothesis generation and research feedback (cycle 8)

Retrieval combines FTS5 lexical exact/phrase (Greek normalized alternatives), structured filters on time/type/place/metric/source, alias-based query expansion with logged variants, optional local embedding retrieval if offline model validated (cosine / approx index candidate pool; exact rerank). Start lexical+structured; union top-100 lexical, top-100 fuzzy/semantic if present; reciprocal rank fusion RRF `Σ1/(60+rank)` for channels, dedup origin/page; re-rank with structured predicate, temporal window, source quality and observed exact anchors; retain opposing evidence. Semantic match != exact quoted text. Qrels with counterevidence and held-out origin group; never invent citations. Query results show `exact`,`variant`,`conceptual`, not interchangeable. Search yield and coverage separate. A no-result search stores query, source(s), dates, status and failure reason.

Research planner inputs: goal typed question, relevant entity/period, current evidence/contradictions, required missing anchors/fields, source inventory and availability. Generate tasks from explicit templates: same-name resolution (find dated role/registry ID), missing cashflow stage (signed/drawdown records), missing ownership denominator (share class/register), mismatch financial number (find original table/revision), time gap (earlier/later official register), restated legal instrument (amendment/repeal), unverified motif (seek independent signed transaction). Hypothesis object states expected confirming AND disconfirming evidence, alternative explanation, selection mechanism and scope. Priority = expected information value / estimated effort under budget (normalized 0–1 by queue type), penalize source dependence and retry failure; user can set goals and priorities. Diversity quota, no celebrity/family bias. Tasks follow existing fetch/source policy; no automatic external action, personal account scraping or paid API. Search only permitted sources and identifiers. Hypothesis state `candidate/investigating/supported/refuted/indeterminate`, no automatic promotion. If new evidence acquired, anchor pipeline reruns and reviewer assesses candidate through existing ontology adapter. Dependencies invalidate affected findings and narratives; previous published versions remain accessible with superseded label. A search `not_found` reports what was searched, not denial of existence. User can pin source without claim, close false-positive case, or request competing hypothesis.

Evidence-first synthesis: build fact table of accepted claim IDs, alternatives, gaps, permitted units, time scope. Deterministic narrative template per profile and question first; show source anchor per sentence. In 5.0 optional constrained local language model with quote/claim plan, every generated sentence checked against selected proposition IDs, numerical scope and contradiction, no external private data. Unsupported text falls back to bullet list/raw records. This is not general language fact-checking; reference Master release gate. `Fact Checker`: when G1–G6 reach production, structured claim interface can request evidence and mutually exclusive assessments; later language understanding separately designed/tested. Keep these functions unimplemented now.

## 9. Product integration, API contract, operations (cycle 9)

### 9.1 API proposal (routes illustrative, mapping to active handlers mandatory)

Prefer extending active `/api` handlers and `atlas_mentions.read`, `atlas_review.read/write`, `atlas_knowledge.read` rather than duplicate routes. Return versioned response with `request_id, schema_version, world, snapshot_id, scope, results, total, next_cursor, coverage, warnings, result_hash`. Cursor signed/local opaque or deterministic seek keys for large pages; page ≤100 metadata, evidence preview lazy. Write requires expected decision revision and explicit review action, locally authenticated/CSRF/origin guard as applicable; GET never mutates canonical history. Error `409 stale_revision` with current revision, `422 invalid_scope`, `503 snapshot_building`, `404 unknown_id`, and `partial` flag with missing dependencies. Unavailable data returns meaning, not empty array conflation.

| Existing / proposed mode | Input | Output/functional test |
|---|---|---|
| population_stats v2 | snapshot/filters (world, collection/decade/type/channel/status) | unit/mention/name-key/proposal/resolved distinct counts; class distribution and incomplete units; reconcile with receipts |
| population_search v2 | q, kind PER/ORG/ambiguous, match state, source/era, cursor | provisional name forms and statuses, no false merged profiles; stable pagination; compatible old population modes |
| discovery candidate detail | id + snapshot | original text/anchors, variants, identity options and explanations/calibration, provenance roots, warnings |
| review decision | target, action, evidence ids, expected revision, reason | append receipt, affected scope; reject invalid/hard constraint, duplicate idempotency, stale revision, undo |
| claim candidates | entity/mention, predicate/event family, period, state | candidate claims with modality/polarity/time/roles, numeric tuple, anchored parts and review queue |
| scoped history projection | world, entity/group, interval/as_of, layer/edge policy | edges/observations/event IDs, period/coverage, conflicts; graph matrix/table/timeline agree |
| analysis execute | method id, scope, params, budget | job_id, status, cancel; after completion result, inputs, formula, error/limitations and export reproducible |
| hypothesis/gaps | goal, scope, data revision | evidence requirement, competing explanation, task ids, search coverage/negative logs, rank components |
| case export | pinned obs/anchors/result IDs, snapshot | manifest/hash, transitive derivation closure and permitted extracts, no cross-world, original pointers and permission flags |

Example synthetic response (does not describe real person/company):

```json
{
  "schema_version":"ds.v1", "world":"synthetic", "snapshot_id":"fixture:S1",
  "candidate":{"id":"fixture:C1","kind_hint":"organization","status":"unresolved","raw":"Εταιρεία Δοκιμή Α.Ε.","name_forms":["εταιρεια δοκιμη α ε"],"options":[{"entity_id":null,"decision":"NIL_candidate","score_kind":"rule_rank","p_link":null}]},
  "evidence":[{"anchor_id":"fixture:A1","locator":{"type":"line","row":"1"},"start":0,"end":20,"status":"exact_text"}],
  "totals":{"mentions":1,"unique_forms":1,"accepted_new_entities":0},"warnings":["candidate_only"]
}
```

Fixture raw line defined as `Εταιρεία Δοκιμή Α.Ε.` (Unicode codepoint offsets 0–20); test must verify exact span and hash in implementation, example omits hash for brevity. Production IDs/status values resolved through existing ontology/evidence enums, not blindly adopted from sample.

### 9.2 UX under TB150

Start at **Πρόσωπα / Οργανισμοί**. Two subviews: `Καταγεγραμμένες οντότητες`, `Προς ταυτοποίηση` (candidate inbox with evidence). Ambiguous name not invented profile. Filter candidate discovery by era/source/type/unknown/review priority, confidence displayed as method'ed score or label, not authority. Entity profile has name variants, aliases provenance, known/unknown timeline, evidence-linked observations and competing identity/claims, only approved new IDs canonical. If rejected/split, history and redirect to review choices. Organization contains type-specific modules (bank balance sheet, industrial facility etc.). Profile shows exact observed names and source coverage separately from canonical aliases.

Canvas L0–L5: domain/system → system/group → cohort/org → node → typed event/claim → anchor. Zoom changes semantics not target; all layers use same `S={mode,world,year,page,entity,collection,facet,level,q,kind,selected,raw}` + history, pins, rawPins, compare, worldSessions. Mode switch changes only mode; candidate ID is typed temporary selection, never canonical entity. Timeline/graph/map/matrix/table share snapshot/time scope and link to same evidence. Show total vs cap, contested and possible edges separate; no inferred link styled as factual. Geographical precision displayed. From graph edge open claim list and exact anchors; source-only pin supported.

Desk: chart/table/inspector coordinated; histogram coverage, unknown vs zero, unit comparability warnings, model/algorithm parameters, result fingerprint, uncertainty and conflicting evidence; reviewer can compare link candidates side by side or select claim scope. Charts label currency/period/basis/denominator/sampling, missing not plotted at zero. Diagnostic model metrics accessible for research, not clutter primary home. Research case can save hypotheses/results+counterevidence/negative searches, export recursive dependencies. All review actions use undo via append-only revisions, not navigation Back. Keyboard navigation, focus restoration, pagination, responsive 360/390/768/1440 tests per TB150. No external CDN or forced cloud subscription.

### 9.3 Operations and cost budget

Precheck actual CPU cores, OS, memory and free disk, Python/SQLite/FTS, current files/versions and active service. Default caps until measured: 1 writer, 2 CPU workers (max min(4, available cores-1)), incremental transactions ~2,000 source units or 10,000 candidates (tune), job working set ≤min(2 GiB, 25% available RAM) for baseline stage; check before start; transformer only if measured budget allows (may require more, explicitly gated). Text/token/page cap expressed in manifests; large source pages chunked rather than silently dropped. Free disk budget reserve max(5 GiB, 2x estimated new staging generations+backup) as initial guard; calculate actual file sizes and WAL, pause if below reserve; do not delete objects to make room. Store token features compact and disk-stream corpora, never all PDFs/records in RAM. Parquet/gzip optional transport/caches, existing SQLite canonical. Derived artifacts outside Git when large/restricted; Git contains code, QA receipts, manifests, license-safe fixtures. No raw personal data / credentials / absolute user paths in public commits. No paid endpoints, no special hardware required for baseline; optional local ML expense known in CPU/disk/time, not promised free machine resources beyond user's environment.

Benchmarks 10k/100k/1M units, mentions, edges; real corpus separate. At least 30 repeats warm/cold retrieval across representative queries, P50/P95/P99, CPU time, peak RSS, disk/indices/WAL, pages processed/s, recall preservation and queue backlog. Proposed service targets after hardware measurement: structured p95 ≤200ms cached warm, evidence cached ≤300ms, uncached ≤2s for bounded item local (inherit Master); first search/result page ≤1s warm excluding asynchronous batch; graph 500 nodes/2,000 edges ≤2s warm or partial paginated; interactive tasks do no full corpus scan; moderate job throughput measured baseline, optimized target ≥1.5x only if no quality regression and identical output. No promise of wall time for full scan or remote source. Report sample sizes/corpus/hardware/threads/cache, not unqualified performance numbers. CI using standard library + license-safe tiny fixtures fast tests; long benchmarks optional/manual free runner and local jobs. Smoke/quality/synthetic/real QA separate. Compare deterministic outputs across restart/worker count (floating numerical tolerances documented), fault injection after checkpoint, rollback and old UI regression.

## 10. Scientific release policy, safeguards and implementation sequence (cycle 10)

| Release Gate | Required evidence before promotion | If not passed |
|---|---|---|
| DS-G0 / Master 3.8 PRECHECK | read-only actual PC schema, versions, `PRAGMA table_xinfo,index_list,foreign_key_list,integrity_check`, route/state inventory, backup API consistent snapshot, exact count+hash+manifest (WAL aware), baseline QA and permissions | Halt migration. A repo backup is not live DB backup. |
| DS-G1 / G1–G2 | mapping to TB064, canonical IDs/source versions/anchors, rollback + all exact anchors verified on published set; raw bytes preserved, cross-world separation, row/claim counts reconciled | keep derived candidate staging, blocked sources visible |
| DS-G2 (NER) | frozen corpus/gold eval, cycle 4/6 precision-recall, unseen names, error/coverage/offset audits, model registry | candidate-only with declared performance; unsupported strata blocked, no manual-review bypass |
| DS-G3 (identity/claims) | blocker/cluster metrics and review/split/undo, typed claim extraction with source exactness, numeric comparability, higher-risk explicit review | no automatic identity or claim promotion; unresolved candidates remain |
| DS-G4 / Master 4.1–4.4 G3–G6 | retrieval benchmark, reproducible queries/negative search, actual fetch queue and case export, full review/evidence path, actual hardware and UX | no general Discovery/Lab/Factchecker activation |
| DS-G5 / 4.5 | canonical scoped graph, numeric/reconciliation QA, held-out patterns and null/sensitivity, evidence closure, independent real dossiers | analytics descriptive candidate mode only |
| DS-G6 / 5.0 | hypothesis/contradiction/research loop, evidence-constrained synthesis, downstream invalidation and locked versions | no unsupported narrative or fact claims |
| DS-G7 / 6.0 | validated simulation/statistical procedures, causal identification review per case, source data and real benchmark, calibration/coverage and assumptions | scenario-only or not_identified; audio/video & generic Fact Checker separate |

Before every actual release: check branch HEAD and working tree, immutable pinned inputs, approved diff/changed files, real baseline counts, no conflicting writer, consistent SQLite backup outside production, copy code/config+manifest, stage additive migration with explicit `user_version` and transaction guard, run old/new QA, independent manual review, dry-run restore in separate path, then require user approval as Master. If schema changes since precheck repeat. Stop existing server safely when migration requires exclusive access; do not arbitrarily kill unrelated processes. Rollback by reverting code and transactional generation pointer; restore database only after preserving new user annotations/decisions with append-only reconciliation, verify raw and audit logs. If deployment fails, no silent fallback to stale unrelated database. Record `PASS/FAIL/BLOCKED/NOT_RUN`, retain failed tests. For every TB receipt include `tb_id, input refs/hash, head_before, head_after, files_changed, dataset/model versions, actual counts, tests and failures, measurements, limitations, next_tb`, plus exact command and exit code. Tiny fixtures prove logic only. No commit to `main`, source research or population discovery branches for DS changes unless separately requested. Local implementation follows one script per install stage, no unnecessary manual downloads. No changes until precheck and explicit decision to implement.

## 11. ATLAS-DS TB-001→200 — εκτελέσιμο backlog

**Κανόνας:** κάθε γραμμή είναι ανεξάρτητο ελεγχόμενο work package με παραδοτέο και acceptance, όχι ισχυρισμός ολοκλήρωσης. Όλες οι εργασίες αρχικά `PLANNED/NOT_RUN`. Το «→» στο acceptance σημαίνει διαπιστωμένο αναμενόμενο αποτέλεσμα δοκιμής. Οι εργασίες μέσα σε κάθε φάση ακολουθούν αριθμητική σειρά εκτός αν αναφέρεται διαφορετικά· μπορεί να γίνει παράλληλη έρευνα/staging χωρίς να παρακαμφθούν οι dependencies. Μικρά commits μετά από πραγματικό αποτέλεσμα, όχι commit μόνο αλλαγής status. Δεν χρειάζεται να ολοκληρωθούν οι 200 για το πρώτο χρήσιμο extraction release. Το MVP-0 είναι η απογραφή, MVP-1 το candidate corpus/NER, MVP-2 η προσεκτική ταυτοποίηση, MVP-3 οι claims/observations. Τα μεταγενέστερα είναι 4.5–6.0 όπως το master.

### Φάση A — TB-001–020 · Precheck / contracts (DS-G0, εξάρτηση Master 3.8 PRECHECK)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 001 | Local precheck root, active PID/port, Python, SQLite/FTS, CPU/RAM/disk & versions | receipt με πραγματικές τιμές και no-write sentinel |
| 002 | Απογραφή όλων των ενεργών DBs, `sqlite_master`, table_xinfo, triggers/views/FKs/indices, WAL | ενεργό DB κάθε provider βεβαιωμένο, schema hashes |
| 003 | Consistent SQLite backup via API + code/config manifest σε safe folder | quick_check, counts και restore στο staging, όχι live copy WAL |
| 004 | Enumerate running routes/read wrappers `atlas_knowledge`, `atlas_mentions`, review, ownership | πραγματικά request/response receipts και effective DBNAME mapping |
| 005 | Replay baseline existing test suites + live entity/profile/anchor queries | logs για pass/fail/preexisting, no regression baseline |
| 006 | Pin Git snapshots (workstation/population/source) & diff installed code | HEAD check, code hash mismatch reported, όχι guessed version |
| 007 | Crosswalk existing ontology TB064/Systems tables to DS logical objects | κάθε field mapping, unresolved schema marked blocked |
| 008 | Source/work/version/blob mapping, origin group vocabulary | one work multiple versions, same blob multiple works tests |
| 009 | Existing ID namespaces + alias/redirect contract | same name distinct IDs, repeated source ID stable within namespace |
| 010 | Claim/assessment/review state mapping + knowledge-time availability | future assessment not visible before recorded time |
| 011 | Temporal bounds contract with source/event/knowledge time | point/interval/unknown strict overlap fixtures |
| 012 | World isolation constraints at storage, adapters and API | synthetic pointers in historical query rejected |
| 013 | Exact Decimal/unit/period vocabulary mapping financial tables | zeros, NULL, signed values, precision and scope round-trip |
| 014 | Migration dry-run plan, version guard/additive SQL | incorrect schema version aborts with no DB change |
| 015 | Dependency DAG, result identity, snapshot fingerprint spec | deterministic hash for reordered set, changed inputs invalidate |
| 016 | Security & rights registry, permitted source export and local-only guards | restricted fixture not exported, path traversal/input rejected |
| 017 | Instrument data counters, error taxonomy and baseline manifest | reconcile seen versus success/skipped/failed/blocked |
| 018 | Define benchmark corpora and human QA instructions, annotation budget | frozen scopes, no claim of measured gold yet |
| 019 | Verify restore/revision reconciliation procedure on disposable copy | restore old views and preserve simulated new review records |
| 020 | DS-G0 review + agreed mapping/changed-files plan for A–C | go/no-go receipt; if blocked report precise missing field or approval |

### Φάση B — TB-021–040 · Source data + exact anchors (DS-G1, after A and Master 3.9/4.2 prerequisites)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 021 | Pinned manifest adapters for atlas.sqlite/objects/source-research branch | all eligible units have immutable refs; no bulk branch merge |
| 022 | Stream Eλένη raw source partitions and v1.2 persisted records | each decade hash/count vs report; mismatch quarantined |
| 023 | Import NER-v1 candidate records with original row, provenance and labels | raw line slice/hash, excluded withdrawn rows; counts not added to speaker records |
| 024 | Adapter for speaker labels; speaker vs cited person channels | same row can bear both distinct annotation roles, no duplicate person entity |
| 025 | Directory adapter (Igglesis/Boukas/Patras sample where obtainable) | real page/row/column anchors or explicit inaccessible state |
| 026 | FEK article/paragraph hierarchy and versioned legal number | two amendment versions distinct; absent effective date unknown |
| 027 | Structured CSV/JSON namespace/record/path parser | schema mismatch and missing fields reported, idempotent imports |
| 028 | Language/date/genre and source eligibility manifest | unknown language/date stays unknown, expected count nullable |
| 029 | Byte/version/source duplicate and origin dependence matcher | copied paragraph across editions grouped only with evidence, not independent votes |
| 030 | Native PDF text extraction and quality flags using active page index | body hashes verified; garbled extraction routed not dropped |
| 031 | Page render/deskew and transform storage | verified anchor bbox maps back to same original page/rotation |
| 032 | Column/block ordering parser with layout fixtures | two newspaper columns not incorrectly concatenated |
| 033 | Optional local OCR baseline and word/line coords | CER/WER manually on seed pages; exact original preserved |
| 034 | Reversible normalization + whitespace/hyphen maps | polytonic, mixed script, supplementary-char, multiline offsets roundtrip |
| 035 | Table extraction skeleton: cells/header/footnote and continuation | merged header and row label association fixtures |
| 036 | Evidence anchor adapter E42/E44 currently active | raw locator opens verified original; no fake crops without bytes |
| 037 | Per-unit quality/rejected-page audit | no silently skipped low-quality unit, counts reconcile |
| 038 | Streaming partition writer/checkpoint/lease/retry/cancel | crash midpartition resume without duplicate commit |
| 039 | Build generation staging, hash manifests, activate read-only index | old active readers stable, failed QA leaves pointer unchanged |
| 040 | DS-G1 exact-anchor and raw-preservation gate | 100% published exact anchor revalidation/no new orphans; blocked units reported |

### Φάση C — TB-041–060 · Open-world mention extraction (MVP-1, after B; candidate-only)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 041 | Freeze legacy baseline rules/tables 302 and POP130 as shadow | same-input legacy output fingerprint or documented mismatch |
| 042 | PER/ORG/LOC/ASSET/ROLE/DATE/MONEY/PERCENT tag guidelines | representative nested name/role/ambiguity cases annotated |
| 043 | Gold sampler by source+decade+quality with negatives/zero-candidate rows | manifest reproducible, sampling probabilities stored |
| 044 | Annotation workflow with double annotation test and adjudication | disagreement log, source/offset integrity, frozen guideline v |
| 045 | Split corpus by origin, entity challenge, chronological challenge | no train/test work leakage; shared-source conflict reported |
| 046 | Exact alias dictionary token matcher, prefix trie/FTS | accented/abbrev/multiword and word-boundary cases |
| 047 | Name candidate normalization, surname-first, initials, variants | exact surface stays identical; partial initials not expanded as facts |
| 048 | Greek historical open PER patterns beyond honorifics | unseen names in uppercase, surname-first, genitive challenge candidates |
| 049 | Open ORG prefixes/suffixes/legal forms/abbr/foreign tokens | generic headers rejected, nested place retained, organization not person |
| 050 | English/French candidate rules and language-routing tests | Greek-to-Latin variants retained; unsupported languages flagged |
| 051 | Directory layout row candidate parser with heading inheritance | entity cell, trade names and profession separated, exact cell witness |
| 052 | N-gram/shape/open-span proposals + rarity features | detects held-out name not in any dictionary, false positives sampled |
| 053 | Merge proposal lattice with overlaps and separate votes | identical span dedup, alternative boundary/type not lost |
| 054 | Remove 120-hits cap as silent truncation; process resumably | long unit all partitions accounted incl boundary candidates |
| 055 | Train local CRF/perceptron baseline if gold support adequate | frozen code/data seed/model hash and dev metrics, no test tuning |
| 056 | Optional shadow transformer benchmark or explicit blocked reason | compare with B0/B1/B2, license/memory receipt, no paid API |
| 057 | Confidence calibration and OOD/abstention routing | ECE/Brier/support, uncalibrated strata not probabilities |
| 058 | Evaluate exact PER/ORG precision/recall, unseen names, corpus drift | group CIs/subgroups/error buckets and DQ checks |
| 059 | Discovery inbox candidate query/sort states, old mode compatibility | separate people/orgs; equal name key doesn't merge; pagination stable |
| 060 | DS-G2 review and MVP-1 staged candidate release | measured gates or candidate-only restricted scope, no new canonical entities |

### Φάση D — TB-061–080 · Identity resolution (MVP-2, after C and existing reviewer mapping)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 061 | Build versioned known index from active entity+alias and namespace | counts/ID crosswalk equal snapshot, no duplicate canonical IDs |
| 062 | Source identifier blocking with namespace and kind | same external identifier in different namespaces not conflated |
| 063 | Fuzzy blocks for trigram, edit, initials, translit, org tokens | recall@200 measured; large-block truncation flagged |
| 064 | Add temporal/place/context block hints with explicit provenance | conflicting role/date not forcibly eliminated, unknown retained |
| 065 | Retrieve candidate union with deterministic ranking/top-k | shuffled inputs yield same candidate IDs/order; gold candidate recall |
| 066 | Pair gold labels incl hard common surname, NIL and org succession | ≥planned minima or report insufficient support; duplicate-origin split check |
| 067 | Pair features and missing indicators, exact ID evidence | features explainable, unknown !== negative, test no future leak |
| 068 | Estimate logistic or Fellegi–Sunter baseline and calibrate | eval gold pairs + proper prior, held-out reliability curves |
| 069 | Detect incompatible confirmed type/namespace/bounds | fixture hard constraints block, retrospective doc not fake conflict |
| 070 | NIL/no-match evaluation distinct from outside-block miss | NIL score/recall, unmatched false-negative audit |
| 071 | Conservative provisional clustering with cannot-link | A-B-C bridge with A≠C not merged; singleton preserved |
| 072 | Cluster split/merge proposal, stable provisional revision IDs | multiple alternatives preserved, prior snapshot reconstructible |
| 073 | Identity review inbox with original evidence, disagreement, priority | accept/reject/defer/new choices use exact target/version |
| 074 | Reviewer decision state machine and append-only receipts | stale revision 409; no raw/canonical write without accepted adapter |
| 075 | Explicit ontology adapter new entity/alias/link promotion | two homonyms remain different IDs; accepted name provenance linked |
| 076 | Impact preview for existing canonical merge/split and redirection | show affected claims/observations/edges; old IDs remain queryable |
| 077 | Undo/supersede decisions and stale dependency invalidation | after undo old graph fingerprint restored for current relevant scope |
| 078 | Link/cluster holdout evaluation with NIL/high-risk stratification | recall/precision/B-cubed and CI, hard violations = zero |
| 079 | Audit new accepted IDs vs forms vs matches and reviewer throughput | sample exact ID accuracy and distinct counter reconciliation |
| 080 | DS-G3 identity checkpoint, actual pilot adjudication | only reviewed IDs passed to subsequent claims, no bulk merge |

### Φάση E — TB-081–100 · Event/relation/observation extraction (MVP-3, after D)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 081 | Predicate registry and ontology constraints mapping | subject/object kinds, inverses, scope and qualifiers test |
| 082 | Split clauses/rows; candidate argument lattice anchored | historical abbreviation, same-sentence vs other clause tests |
| 083 | Person life/education/office extraction rules & reviewed labels | biography date not document time; title alone not occupant |
| 084 | Board/member/election/appointment/resignation extraction | point snapshot not continuous tenure; record role/stage |
| 085 | Family extraction explicit relationships (manual review gate) | same surname/board fellowship generates no kinship claim |
| 086 | Legal entity founding/rename/succession/liquidation extraction | merger/successor stays distinct unless legal continuity verified |
| 087 | Ownership/share/vote/control/benefit candidate extraction | class/denominator missing => incomplete, not inferred control |
| 088 | Credit/loan/guarantee stages and participant roles | proposal not signed/disbursed, guarantee not loan |
| 089 | Public contract/decree/benefit candidate extraction | eligibility/award/payment separate, explicit legal reference |
| 090 | Ship/asset transfer/ownership/operator candidate extraction | same vessel name distinct identifier/time; agreement ≠ registration |
| 091 | Historical place/facility/location roles and precision | HQ not factory, unknown point not mapped |
| 092 | Negation/modality/quotation attribution classifier | reported allegation/denial/proposed/hypothetical preserved |
| 093 | Context/coreference candidates with conservative proof path | ambiguous pronouns abstain; source IDs retained |
| 094 | Train/evaluate relation classifier against no-relation hard negatives | exact predicate/role/arguments/polarity results; co-mention not relation |
| 095 | Event identity candidates and source-local claim dedup | same amount different stage/day distinct; copies same origin not new facts |
| 096 | Review conflicting candidate claims including endpoint option | unresolved endpoint cannot promote; competing sources retained |
| 097 | Numeric extraction raw token+locale/scale/negative/missing rules | decimal/comma/parentheses/dash edge cases exact |
| 098 | Link table values to header/footnote, date, basis, perimeter | tuple exact, ambiguous unit quarantined; no silent inference |
| 099 | Metric + event mappings through canonical adapter with assessment histories | scalar/relation/event provenance closure; existing QA unchanged |
| 100 | DS-G3 claims/numeric release check with sample real dossiers | class metrics, conflicts, no unreviewed/high-risk facts promoted |

### Φάση F — TB-101–120 · Retrieval/research readiness and product integration (Master G1–G6, after B–E)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 101 | FTS schema on original and search-normalized layers | exact phrase returns raw text+source; accent variants don't erase original |
| 102 | Indexed date/type/source/metric filters + query plan tuning | relevant scoped results and EXPLAIN no full scan typical query |
| 103 | Alias expansion and fuzzy query retrieval | initials/translit options labeled, homonym results separate |
| 104 | Optional offline semantic retrieval benchmark vs lexical | improvement on frozen qrels or disable; semantic ≠ exact match |
| 105 | RRF/rerank, duplicate origin and counterevidence diversity | copied pages not top repeated; conflicting claims appear |
| 106 | Query log, structured missing/negative search receipts | not_found vs access denied vs empty scope distinguishable |
| 107 | Qrels ≥150 and benchmark (recall@20, MRR, nDCG) | Master G3 target or documented limitation with per-family metrics |
| 108 | Versioned snapshot API (historical + knowledge time) | past cutoff excludes later acquisition/assessment/identity |
| 109 | Scoped population/candidate endpoints with cursor and coverage | old calls compatible; totals stable for snapshot |
| 110 | Candidate review API with expected revision and idempotency | stale/duplicate write tests, malicious query rejected |
| 111 | Unified entity-first Profiles people/orgs and unresolved inbox | candidate not canonical profile, no cross-world or scope leakage |
| 112 | Canvas/Desk shared TB150 selection state + evidence open | mode switch only mode, IDs/filter/pins stay valid, Back behavior |
| 113 | Timeline/chart/table same projection and missingness cues | point/interval, unknown vs zero, comparable metrics consistent |
| 114 | Exact anchor inspector source-only pin/export | original where available, unverified locator explicit, source-only export |
| 115 | Research goal, task/queue filters and hypothesis stubs | queued action scoped, no auto assertion, duplicate task dedup |
| 116 | Reproducible case export with transitive dependency closure | re-import test exact IDs/hashes and source rights guard |
| 117 | Fault injection, cancel/restart, memory/disk cap | crash/replay and active pointer safe; no raw purge |
| 118 | Real PC warm/cold benchmarks and old UI regression | P50/P95/P99+RSS+scope/QA actual logs, not synthetic proof |
| 119 | Manual usability tasks per TB150 incl evidence/compare/back | recorded task success/source errors, accessibility test |
| 120 | DS-G4 and master G1–G6 review with release approval | no broad Discovery/Fact Checker release if gate blocked |

### Φάση G — TB-121–140 · Temporal networks, systems and spatial history (4.5, after F)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 121 | Canonical factual-layer projection from reviewed claims | contradicted/rejected/unresolved edges excluded in strict policy |
| 122 | Source-only co-occurrence layer with distinct UI semantics | same page names do not form factual edge |
| 123 | Date-bounded projection and point/definite/possible policies | half-open edge and unknown bound fixture |
| 124 | Scope/cutoff consistent graph/matrix/edge list | same IDs and counts across representations |
| 125 | Typed ego graph pagination and traversal witnesses | larger graph cap visible, no uncapped UI overload |
| 126 | Temporal board interlock sweep exact and uncertainty intervals | disjoint tenures no definite interlock; date snapshot only |
| 127 | Time-respecting reachability with event ordering | out-of-order/static false paths rejected |
| 128 | Degree/in/out/harmonic measures by layer with normalization | exact small graph expected values and disconnected behavior |
| 129 | Betweenness/components/articulation exact + approximation benchmark | planted graphs agreement and approximation deviation receipt |
| 130 | Multiplex constraints and no composite person power score | office/debt/kinship metrics kept separate |
| 131 | Community baseline and optional Leiden validation | seed/resolution stability, labeled computed not documented group |
| 132 | Group/system definition versioning, overlapping memberships | DISTINCT counts and intersection/union no double count |
| 133 | Historical snapshots change comparison and coverage attribution | missing source not real exit/termination |
| 134 | Motif algorithm date/role/lag/dedup and explicit witnesses | small planted motif exact brute force count |
| 135 | Typed time/degree/sector preserving null model and tests | permutations retain declared invariant, failed mixing abstain |
| 136 | Empirical p/q, effect size and test-family registry | planted/no-signal simulation and dependency caveat |
| 137 | Link prediction candidates with temporal/identity holdouts | precision@K vs baseline, no predicted edge publication |
| 138 | Versioned gazetteer and candidate place join | historical name ambiguity and precision/CRS tests |
| 139 | Spatial/cohort aggregates with unknown location/denominator | no guessed coordinates or population rate from corpus counts |
| 140 | DS-G5 graph/system checkpoint | exact witness/evidence closure, real reviewed subset, sensitivity |

### Φάση H — TB-141–160 · Capital, finance, history statistics (4.5–6.0, after G and typed numeric E)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 141 | Financial comparability cube and versioned metric catalog | no aggregation across mixed unit/scope/stock-flow/date |
| 142 | Balance sheet and table arithmetic reconciliation | rounding tolerance derived from printed precision, mismatch flagged |
| 143 | Share class/denominator/residual and as-of interest snapshots | over-allocation rejected, unexplained residual visible |
| 144 | Acyclic economic path product with duplicate-path guard | .6×.4=.24 synthetic; no vote/control conflation |
| 145 | SCC cross-holding absorbing solver dense exact fixture | column conservation, singular/closed component blocked |
| 146 | Sparse SCC implementation and conditional/error benchmarks | small vs exact equality/tolerance, condition sensitivity |
| 147 | Distinguish legal voting/control and cashflow rights in UI | 60% equity with differentiated vote doesn't establish control |
| 148 | HHI/Top-k bounds with unknown residual assignments | synthetic bound cases including residual to known holder |
| 149 | Loan facility and distinct financial movement event IDs | commitments vs disbursements, repeated source one event group |
| 150 | Outstanding exposures/guarantees and stock/flow stage views | no approved+disbursed sum; date/basis explicit |
| 151 | Currency/reform/FX and deflator registry sourced conversions | ambiguous or absent rate blocks conversion; original preserved |
| 152 | Time-series growth/revision/gap display | zero/negative base, mixed vintages and missing values guarded |
| 153 | Coverage heatmap source family×time and known denominator | declared inventory needed for rates; missing ≠ zero |
| 154 | Cohort/person-year/censoring descriptive summaries | only explicit intervals/eligible denominator, no population overclaim |
| 155 | Robust MAD outlier and reconciliation review queue | MAD=0 abstain, OCR error only candidate |
| 156 | One-break baseline and PELT candidate segmentation | planted change/no-change and coverage break diagnostics |
| 157 | Correlation/lag and block bootstrap uncertainty | time dependence and N/CI/exclusion receipts; no causal claim |
| 158 | Financial real case NIBID staged commitments/holdings audit | original anchors verified, unknown amounts not estimated |
| 159 | Shipping/industry/FEK real comparative dossier | same subject/date/definition before totals, scope-specific evidence |
| 160 | DS-G5 numeric/statistics checkpoint | exact Decimal/interval/solver QA and independent real review |

### Φάση I — TB-161–180 · Research Brain, predictive suggestions, synthesis (5.0, after DS-G4/G5)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 161 | Gap detector for unresolved aliases and missing dated identity evidence | targeted search task, no new canonical identity |
| 162 | Ownership denominator/credit stage/document gap templates | missing signed/disbursed evidence task, no assumed payment |
| 163 | Claim conflict search and independent origin evidence plan | competing claim not erased or vote-counted from duplicated origin |
| 164 | Hypothesis object with testable question, alternative/falsifier | reject missing falsifier/refs; candidate vs supported separate |
| 165 | Expected-information/effort research task priority with diversity | user priority + random/underrepresented quota; reasons reproducible |
| 166 | Connect to permitted harvest queue and task status receipts | retry/rate limit/rights/checkpoint; no paid or unsupported source |
| 167 | New evidence triggers selective units/candidate refresh | unaffected dependency fingerprints unchanged |
| 168 | Downstream invalidation of hypotheses/metrics/narratives | amended claim marks only dependent findings stale |
| 169 | Negative search registry and source coverage display | no-hit doesn't assert absence, alternative query visible |
| 170 | Predictive candidate comparison typed motifs vs sampled negatives | holdout by time+origin, unknown not labeled definite false |
| 171 | Active-learning disagreement/uncertainty review selector | query budget and random holdout retained; reviewer corrections logged |
| 172 | Period/genre/model drift monitor | shift thresholds on source mix and calibration; block unsupported strata |
| 173 | Deterministic evidence-first short profile narrative | each sentence active claim/anchor, counterevidence and unknowns |
| 174 | Synthesis question plan, scope/terms/claim selection | no conflicting units/time in same answer; source-only raw allowed |
| 175 | Optional local constrained text generation pilot or explicit defer | JSON claim plan trace and no unsupported sentences, no remote data |
| 176 | Narrative contradiction/scope/stale-version validator | generated unsupported claim/number fails with fallback |
| 177 | Evidence completeness vs claim confidence report | separate dimensions, missing originals explicit, no authority score |
| 178 | Research case reopen, compare old/new findings and audit | revisions reproducible as of their cutoff, pin behavior preserved |
| 179 | Real investigator task review end-to-end (new name→evidence→hypothesis) | independent review task results/errors and export closure |
| 180 | DS-G6 synthesis/research gate | release candidate narrative only supported scope, outstanding issues blocked |

### Φάση J — TB-181–200 · Historical Laboratory / maintenance (6.0, after I and readiness)

| DS-TB | Συγκεκριμένη υλοποίηση / παραδοτέο | Acceptance test |
|---|---|---|
| 181 | Versioned research protocol/estimand/DAG/assumption schema | no causal result without stated identification and source scope |
| 182 | Comparable longitudinal/panel data extraction | left/right censoring, repeated/vintage/missingness explicit |
| 183 | Selection and missingness sensitivity (complete-case/scenario bounds) | no arbitrary imputation; results labeled conditional |
| 184 | Difference-in-differences descriptive baseline & synthetic tests | planted effect recovered, bad pretrend diagnostic |
| 185 | Staggered adoption cohort-time estimator design/benchmark | heterogeneous effect synthetic checks, unsupported cases abstain |
| 186 | Interrupted time-series and concurrent-event diagnostics | insufficient pre/post data => not_identified |
| 187 | Synthetic control with fit/overlap/placebo diagnostics | poor donor/pre-fit blocks causal claim |
| 188 | Cluster-level uncertainty and placebo/negative control registry | known simulation coverage and small-cluster warnings |
| 189 | Confounder/counterfactual sensitivity scenarios | effect ranges conditional, incompatible designs not combined |
| 190 | Monte Carlo scenario engine seeded distributions/uncertainty | exact small fixture, seed repeat, unknown distributions remain bounds |
| 191 | Input-output scenario using documented coefficient matrix | nonproductive/singular system rejected; units/perimeter checked |
| 192 | Documented social mobility/cohort transitions and survival | explicit censoring, missing records not event occurrence, kinship verified |
| 193 | Lab result manifest: code/data/params/seed/inputs/dependencies | reproduce offline on approved snapshot, historical/synthetic separated |
| 194 | Scientific pre-registration and multiplicity audit | hypothesis family fixed, show corrected/uncorrected effect+CI |
| 195 | Comparative real history case and independent methodological review | evidence authenticity separate, identification review or not_identified |
| 196 | Full-system scalability 10k/100k/1M and resource dashboard in Desk | measured latency/peak memory/QA; no synthetic SLA claim |
| 197 | Model/dependency drift, registry approval and rollback test | old model/generation selectable, stale downstream artifacts identified |
| 198 | Re-run all gates G0–G7, rights/security and prior Master regressions | consolidated PASS/FAIL/BLOCKED/NOT_RUN receipts, no new data loss |
| 199 | Release artifact/installer plan via user-approved single PowerShell helper | executable only after approved diff+restore+actual-PC QA, no unintended files |
| 200 | Final audit + maintenance protocol/new TB backlog | actual measured baseline vs acceptance, hashes/head/limits/next tasks; no false 6.0 certificate |

## 12. First implementation sequence and measurable deliverables (not executed here)

**A. First execution:** only DS-TB-001–006, single PowerShell entry point for the actual workstation after explicit request. Discover root and active service, obtain coherent backup/staging and read-only inventory. Do not prescribe hardcoded installed DBNAME from snapshot. Header expected `ATLAS DS PRECHECK`; report table schemas/indexes/raw counts/versions/hash/available hardware plus active route output with sanitized local metadata, not copies of raw content. If no approved backup space/access, output `BLOCKED` and exit nonzero. Stop after receipt and design mapping (007–020), not after arbitrary single commit; do not install. The user's ordinary preferred single-command workflow can write a Python helper and execute it locally; provide exact script only as next implementation task using actual schema.

**B. MVP-1 demonstration on real data:** pinned `Ελένη` two pilot decades (one early polytonic and one late), at least one actual directory layout sample from Ιγγλέση/Μπούκα/Πάτρα if available, one company/FEK table. Per dataset capture `raw units eligible/analyzed/failed`, mention distribution, unique name forms, known candidates, OOD, verified anchors and exact recall sample. Run legacy and proposed open extraction side by side, compare channels, audit at least 200 unseen mentions and 100 zero-candidate units initially before full frozen gold target. Expand to all decades only after QA and capacity; no fabricated directory content if inaccessible. Output actual evidence-backed candidates for new people and organizations in separate inboxes, not fake canonical names. Full corpus at least all manifest-backed eligible units; report residual unread/blocked. Test costs/time locally.

**C. MVP-2 demonstration:** reviewer selects one genuinely new source-local person, one organization, one known ambiguous alias, one homonym pair that must remain distinct and one reject/undo. For each trace exact anchor→raw span→candidate options→decision→entity ID and dependencies. Include partial surname that remains unresolved. Test earlier cutoff pre-decision still reports historical candidate state. Verify no count loss and duplicate re-run produces no new IDs. This is the first point where the Atlas can responsibly add new identity records based on review. Do not promise N names before checking.

**D. MVP-3 demonstration:** one board list with as-of date, one FEK named decision with explicit modality and one bank financial table/loan stage. Extract exact person/org role, claim qualifications, value+unit+period+denom, preserve disagreement; no invented tenure/disbursement. Demonstrate two origins reporting same event/same origin copies, and two distinct amounts with comparable scope flagged. Profile/Desk/Canvas use same selected entity, date and source. Later 4.5 run typed network path and capital calculations, 5.0 evaluate ensuing hypothesis by searching independent source, 6.0 scenario and sensitivity. No rushed statistical/causal conclusions.

### 12.1 Data quality dashboard diagnostics (within Research Desk, not primary UX)

Actual run receipt should expose at least: `units_expected(nullable), raw_versions, distinct_origin_known, unknown_origin_units, analyzed, failed, rights_blocked, empty_text, no_candidate, exact_anchor_pass, detector_votes, mentions_PER, mentions_ORG, other_mentions, unique_name_forms_by_kind, known_options, NIL_proposals, ambiguous, reviewed, accepted_new, linked_existing, rejected_nonentity, claims_proposed, claims_accepted, claims_contested, numeric_parse_errors, run_duration, peak_RSS, model_id, snapshot_id`. Each denominator and status inspectable by source. Review correction rate/throughput and gold error strata not historical truth count. No decorative dashboard at home; useful for controlling studies and diagnosing corpus.

## 13. Review cycles record, references and limitations

Design was iterated in bounded editorial/technical cycles: (1) fixed-commit repo inspection and original design retrieval/hashes; (2) model and integration compatibility; (3) source data/anchors and operational failures; (4) open-world detection/identity; (5) actions/events/financial extraction; (6) gold/calibration/metrics; (7) networks/economic/statistical analysis; (8) retrieval/hypotheses/feedback; (9) UX/API/operational contract; (10) release gates, 200-TB dependencies, consistency review. These are cycles of **specification and review performed in this work**, not simulated independent scientists, autonomous research jobs, or implemented algorithms. The document incorporates current repository evidence rather than claiming upgrades beyond checked-in sources. No current live PC, historical corpus accuracy benchmark or production migration was run in this work. Targets/resources/ML configurations are choices proposed here, subject to physical precheck, user approval and measured baselines. Future empirical testing required: actual samples of source content/NIL/overmerge, corpus rights, trained model evaluation, comprehensive QA, graph and economics on real inputs. No source fact or private local data added by the design.

Scientific design references inherited from the verified original design documents (not newly revalidated as external pages in this work): CIDOC CRM/CRMinf, factoid prosopography, W3C PROV-O, SKOS, OWL-Time, SHACL, Web Annotation, RDF Data Cube, IIIF, RiC-O, SQLite FTS5, EDTF, Open Ownership data model and GLEIF. Applicable method families: Fellegi–Sunter probabilistic record linkage; sequence labeling/CRF with exact spans; B-cubed cluster metrics; BM25/RRF retrieval; Brandes betweenness; Leiden communities; PELT change-point; BH and dependence-aware multiple testing; cohort-time DiD and negative controls. These are candidate scientific approaches requiring evaluation for Atlas's historical Greek data, not claims about installed package versions or performance. The original TB064/TB114 references, source register, limitations and Master appendix remain authoritative. Useful primary design links: [PROV-O](https://www.w3.org/TR/prov-o/), [Web Annotation](https://www.w3.org/TR/annotation-model/), [IIIF](https://iiif.io/api/), [OWL-Time](https://www.w3.org/TR/owl-time/), [SQLite FTS5](https://www.sqlite.org/fts5.html), [CIDOC CRM](https://www.cidoc-crm.org/). For current library/model/API choices verify official documentation and licensing before installing. Repository paths/SHAs in §1 are pinned evidence for actual code/reports; not proof of running production.

**Final rule:** discovery does not end at a graph or a name. Atlas is successful when it can propose the next historically answerable question, produce the original evidence with exact scope, explicitly abstain when insufficient, revise its understanding without losing history, and let the user reproduce and challenge the entire path.

## 14. Design QA receipt — actually executed before publication

- SHA-256 computed for all four original design inputs; fixed-commit Git trees not truncated; inspected code and reports as listed in §1. Reconciled all 11 decade subtotals and category totals in both pinned Ελένη index reports. This does **not** substitute a full candidate row/anchor or live DB audit.
- Replayed **copies** of original TB064 and TB114 prototypes using `python test_model.py`, `python test_historical_case.py`, `python run.py` in disposable directories; original archives unmodified. TB064 synthetic 32/32, historical inherited-case consistency 7/7, TB114 59/59 (runner separately reexecutes the same 32+7 baseline; not new independent historical validation). No model training or production functions run. In TB114 synthetic temporal trial, 446 valid ordered paths and 554 invalid static paths over 1,000 trials illustrate why time-respecting validation is necessary. Synthetic 25% independent edge deletion → motif detection 414/1,000, not historical archival-loss estimate. Historical inherited NIBID fixture verifies that no disbursement is inferred, not proof actual ledger was obtained.
- Sanity checked §7.2 crossholding example with rational arithmetic: external attribution rows `[35/47, 7/47]`, `[12/47, 40/47]`, columns sum exactly 1 under ordinary pro-rata assumptions. For synthetic known shares .50 and .20, unknown .30: partial HHI .29, upper .38 if residual belongs only to new distinct holders, upper .68 if residual all belongs to largest existing holder. These are mathematical checks, not observed historical values.
- Document QA: sequential and unique TB-001→200, 10 phases with deliverable+acceptance on every row, balanced code fences, valid sample JSON with correct Unicode character span, exact SHA-256 for four reference files and report sums. Initial draft had an off-by-one example offset and a mistyped Master SHA-256; corrected using exact string length and original bytes, then revalidated. These were document issues, not discovered historical data errors. New DS algorithm/production accuracy and performance gates remain NOT_RUN.
