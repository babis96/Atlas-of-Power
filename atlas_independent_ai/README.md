# Atlas Independent AI Engine — IAI-0001 pilot
2026-12-17. Base main SHA: 5a43ed7cd434c112d52d0f7508ba3694e4efb109.
Dedicated branch: atlas-independent-ai-engine. No changes to application/main.
This is a constrained autonomous coding **candidate** worker, not a fully autonomous
production developer. Its current backlog has three synthetic, independent tasks.

## Contract
Atlas 6.0, TB064 historical ontology, TB114 discovery, TB150 unified UI/UX remain
mandatory; this project does not replace them. The canonical full design was not
present in the inspected main docs listing; import verified contract references
before extending the backlog to application integration. Never merge identities
by normalized name, never confuse claim and fact; source/locator/evidence must
be retained. Separate people and organizations; historical and synthetic worlds
remain separate; preserve entity-first Profile, Canvas and Research Desk.
The main README and source policy remain authoritative for scope and licensing.
No raw historical records or personal data go to inference providers.

## Architecture and execution
- Fixed, owner-authored backlog and acceptance tests; machine state in checkpoint.json.
- Each invocation resumes incomplete tasks, at most three inference attempts per
  run. Each provider has a conservative rolling 24-hour cap; 429, payment,
  authentication or service failures open a 24h circuit. No account/key rotation.
- HTTPS fixed endpoints, no redirects, no browsing/tools/paid API fallback.
- Kilo anonymous only: explicit :free model with all catalog prices zero.
  Anonymous access cannot charge an account. Do not select NVIDIA trial endpoints.
- OpenRouter optional: secret, explicit :free model, catalog validation and max_price=0.
- Groq and Z.ai optional: only a confirmed non-billable account, no paid balance or
  billing method, and date-limited operator attestation (renew within 30 days).
  API tier is not machine-verifiable; do not activate on a paid account.
- Candidate source is parsed and constrained, never executed on the host. QA
  runs in a read-only non-root container with network/privileges removed and
  resource/time limits; only candidate and fixed synthetic acceptance file mounted.
  This is defense in depth, not a formal security proof. Candidate source is
  saved as .py.txt, never imported by the application, and requires human review.
- Worker outputs only checkpoint and candidate receipt files; explicit branch
  fast-forward push. No automatic merging. No OpenAI endpoints/keys/ChatGPT.
- Public GitHub standard Ubuntu runner only. No caches, paid runners or artifacts.
  Existing repo workflows are unchanged. Git history stores state across runs.
- The API reservation is saved before inference locally, but persists remotely
  only when the job pushes its result. A canceled or failed push may lose state.
  Provider-enforced caps remain authoritative; do not retry failed runs repeatedly.

## Free-provider audit (official documentation, 2026-12-17)
| Provider | Finding | Pilot decision |
|---|---|---|
| Kilo | Anonymous free models; documented 200 requests/hour/IP, free suffix | Active, max six attempts/rolling day; explicitly exclude trial-only routes |
| OpenRouter | Free variants, 50/day without credit purchase | Optional secret; max six/day |
| Groq | Free plan limits are model/account specific; Qwen 3.8 27B listed 100/day, 200k tokens/day | Optional free-account attestation; six/day |
| Z.ai | GLM-4.5-Flash listed free; newer Flash models may be paid | Optional attestation; three/day |
| Gemini | Free model tier with quota; free prompts may be used for improvements | Deferred: explicitly verify account project, model and limits |
| Cloudflare | Workers Free 10,000 neurons/day; some models require paid billing | Deferred: verify plan and account/model, never paid |
| NVIDIA NIM | Free serverless endpoints for development/trial, not permanent production quota | Deferred |
| OpenCode | Coding agent/console offers free variants but also credit-priced models | Deferred; fixed narrow worker avoids unrestricted shell |
| FreeLLM | Open source router; supports key rotation and many endpoints | Deferred; custom router avoids key rotation/unknown fallback |
| AIHubMix | Usage-based gateway, balance and automatic recharge controls | Deferred pending verified zero-only model/account |
| Google Jules | Free plan documented 15 tasks/rolling day, three concurrent | Manual alternative; no automated session creation without account authorization |

Sources:
- https://kilo.ai/docs/gateway/authentication
- https://kilo.ai/docs/gateway/models-and-providers
- https://kilo.ai/docs/gateway/usage-and-billing
- https://openrouter.ai/collections/free-models
- https://console.groq.com/docs/rate-limits
- https://docs.z.ai/guides/overview/pricing
- https://ai.google.dev/gemini-api/docs/pricing
- https://ai.google.dev/gemini-api/docs/billing
- https://developers.cloudflare.com/workers-ai/platform/pricing/
- https://build.nvidia.com/settings/credits
- https://opencode.ai/docs/console/models/
- https://github.com/shihabshahrier/freelm
- https://docs.aihubmix.com/
- https://jules.google/docs/usage-limits
- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows

## Operating and scheduling
The push workflow starts on this branch when a new commit changes the worker
directory or workflow. Set repository Actions variable ATLAS_AI_PAUSE=1 to pause
inference and pushes. The initial workflow uses Kilo without an account. Optional
keys go ONLY in GitHub Actions secrets, not in the repo or chat. Do not add a
payment method or buy credits. Use ATLAS_GROQ_FREE_UNTIL / ATLAS_ZAI_FREE_UNTIL
ISO dates solely after verifying a hard free-only account.
GitHub schedules and new workflow_dispatch workflows require a default-branch
workflow, so branch-only cron is not possible. GitHub token pushes do not create
another push run. No perpetual loop or scheduling is claimed. To enable recurring
cloud execution without modifying main, an independently authorized public
scheduler repository could send a bounded heartbeat commit to
atlas_independent_ai/heartbeat.txt on this branch using a repo-scoped credential.
That extra repository/credential is not created by this pilot. No IP churn or
retries to circumvent provider quotas. Do not run indefinitely when backlog empty.

## QA and roadmap
Run python3 -m unittest discover -s atlas_independent_ai -p test_engine.py -v.
Local tests mock HTTP and container results; real API calls and isolated QA occur
in GitHub Actions only. Inspect workflow receipts before counting live successes.
Next phases: durable reservation before paid-risk calls, pinned container digest,
trusted design contract registry, regression suites for actual application modules,
review/promotion protocol and isolated recurring scheduler.

### IAI-0002 response diagnostics
The first real Kilo request returned a non-stop finish reason that v0.1 did not
record. The original rolling request reservation is preserved. Its locally
imposed blanket cooldown was corrected once because no HTTP rate-limit response
was recorded. The next request uses 4096 output tokens. Any actual HTTP error or
unknown/provider error retains the 24-hour circuit. Explicit token-length stops
are logged with the chosen model and consume the same rolling quota. The real
Docker QA gate is checked with a passing and a failing trusted fixture before
inference. Local regression tests cover truncation and embedded API errors.

### IAI-0003 local CPU fallback
The standard public GitHub runner can execute a small open-weight coding model
without an account or paid inference API. A fallback step runs only for unfinished
tasks, after the remote provider batch. It downloads the official CPU llama.cpp
b13394 release and Qwen2.5-Coder-1.5B-Instruct Q4_K_M GGUF, checking both published
SHA256 digests before running either. Neither model nor runtime is committed or
stored as an Actions artifact. Inference is only against a localhost server
with a minimal child environment, then candidates pass the same isolated tests.
The model is deliberately small (roughly 1.12 GB download); coding quality and
CPU latency require live evaluation. Three local requests per rolling day, at
most 768 output tokens each. ATLAS_AI_LOCAL_PAUSE=1 disables local fallback.
No model download occurs after all backlog entries are accepted.

Official artifacts:
- https://github.com/ggml-org/llama.cpp/releases/tag/b13394
- https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/blob/main/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf

The local route is separate from all cloud quotas. It does not restart the same
provider, change an IP or reuse another account when an API limit is reached.

### Optional independent scheduling
`scheduler-example.yml` is an inert deployment template on the Atlas branch.
It schedules a heartbeat every three hours for incomplete work only, skips
queued/running workers, and writes exclusively to the designated branch.
It requires a separate public GitHub repository and a fine-grained token restricted
to Atlas (Contents read/write and Actions read) held as ATLAS_BRANCH_TOKEN in
that scheduler repository. No token is stored in this repository. Creation and
activation of another repository require the owner's authorization. The
scheduled template does not run until installed in its own default branch.

Run 50079172034 certified the Docker acceptance gate with both positive and
negative controls. All three live completions on z-ai/glm-5.3:free consumed
their output allowance with finish_reason=length, so zero candidates passed and
all three calls were recorded. The next revision filters models that have
truncated twice within 24h (provider-level quota is still retained).

### IAI-0004 quality escalation
Run 50080184943 validated both published checksums, ran the 1.5B model locally
three times and committed all three negative acceptance results (one syntax
failure, two isolated test failures). Zero candidates were accepted.
The next run uses the official 7B Q4_K_M split GGUF (approximately 4.68 GB);
each shard is hash-pinned. Local-only rolling cap increases from three to six
CPU inference calls/day, retaining the original three reservations. This is
a worker CPU budget, not an external provider limit; external quotas are
unchanged. The local model receives the synthetic acceptance fixtures, and
a single Markdown code fence may be extracted by the parser before AST checks.
The longer local HTTP timeout and context allow the larger model to finish.
Source: https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF

### Reviewed pilot integration
The reviewed IAI-001 candidate, SHA256 6aac1545955ef84186c43aa27bee64814901895d059190dad013fb6d3f39431d,
is preserved byte-for-byte in name_normalization.py. Run
`python atlas_independent_ai/search_institutions.py "ΕΘΝΙΚΗ ΤΡΑΠΕΖΑ"`
from repository root for read-only exact normalized-name lookup in the existing
institutional milestones collection. Each match retains its distinct record ID,
verbatim name and source references. Names are search keys, not identity assertions.
Repair diagnostics rerun up to six trusted test selectors after a candidate failure.
For local generation only, a bounded copy of the rejected source and failed selectors
is retained in checkpoint.json for the next eligible attempt. Existing rolling
budgets remain authoritative.

### Work in stages

Approved entries in `trusted_specs.json` can include `"depends_on": ["IAI-101"]`
using IDs from the reconciled backlog. Give every stage a fixed acceptance
fixture and a self-contained spec; the scheduler does not inject artifacts from
one task into another's prompt. References must exist and must not form a cycle.
A stage starts only after all of its prerequisites have an isolated QA pass.
A saved pass can release a child in the same batch if the existing budget allows;
otherwise a later batch resumes from the saved receipts. This does not let the
model create or authorize new tasks.

Run `python3 atlas_independent_ai/productivity.py` for the read-only queue
report. `startable` lists stages whose prerequisites passed; each blocked
stage lists the specific missing receipts under `blocked_by_prerequisites`.
`local_ready` still reports provider capacity, while `local_status` tells
whether the queue is complete, waiting on prerequisites, or waiting on capacity.
