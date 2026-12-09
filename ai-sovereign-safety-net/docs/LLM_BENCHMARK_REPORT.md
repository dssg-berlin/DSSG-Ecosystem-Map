# Free OpenRouter model benchmark

> Historical snapshot from 2026-11-29. The project later configured ERNIE; this report did not compare successful model responses and does not establish a model ranking. The original generated results file is not included.

**Assessment date:** 2026-11-29
**Execution status:** benchmark harness and evidence prepared; model inference could not run because the runtime could not resolve OpenRouter hosts.

## Outcome

No model responses were obtained, so this run cannot rank the candidates or recommend a primary model and fallback. The saved results contain nine initial failure records, one for each model and scenario. Each failed before inference because fresh catalog verification could not reach `openrouter.ai`; the error was `URLError: [Errno 8] nodename nor servname provided, or not known`. No requests reached the inference endpoint, so there are no response latencies, token counts, or provider-reported costs. Inference spend for this execution was **$0** because no inference requests were made.

The benchmark code will make up to three attempts per model/scenario after it can verify a fresh zero-price catalog entry. It stops retrying a combination after the first API, timeout, catalog, or rate-limit failure. It never names paid alternatives and sets provider fallbacks off.

## Candidate models

The current OpenRouter catalog was inspected on 2026-11-29 through its public models API. All three candidate IDs below appeared as separate `:free` entries with prompt and completion prices of zero. The catalog lists text input/output, a 1M-token context and reasoning support for Nemotron and ERNIE, and a 262,144-token context plus reasoning and structured-output support for Gemma. OpenRouter documents that `:free` variants have separate prices and can have tighter rate limits; paid fallback models can incur charges, so the harness uses only pinned free IDs and disables provider fallback. [OpenRouter model catalog](https://openrouter.ai/api/v1/models), [free variant routing documentation](https://openrouter.ai/docs/guides/routing/model-variants/free).

| Candidate | Verified ID | Context | Zero-price entry | Relevant catalog evidence |
|---|---|---:|---|---|
| NVIDIA Nemotron 3 Ultra | `nvidia/nemotron-3-ultra-550b-a55b:free` | 1,000,000 | Yes | Reasoning and structured outputs listed; catalog Artificial Analysis Legal Index 22.6 |
| Baidu ERNIE 5.5 Flash Preview | `baidu/ernie-5.5-flash-preview:free` | 1,024,000 | Yes | Reasoning and JSON structured outputs listed; OpenRouter reports one serving provider |
| Google Gemma 4 31B | `google/gemma-4-31b-it:free` | 262,144 | Yes | Reasoning and structured outputs listed; catalog Artificial Analysis Legal Index 7.3 |

The two Legal Index figures are third-party catalog evidence, not results from this benchmark. They helped identify candidates but do not justify a winner. [Nemotron catalog entry](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free), [ERNIE catalog entry](https://openrouter.ai/baidu/ernie-5.5-flash-preview:free), [Gemma catalog entry](https://openrouter.ai/google/gemma-4-31b-it:free).

## Method

The harness calls the project’s NetworkX regulatory graph and BM25 retrieval pipeline for each synthetic finding. It uses the supplied `REGULATORY_IRAC.md`, identical system instructions, facts, retrieved evidence, JSON schema and assessment date for every candidate. The scenarios cover unmasked email logging, a potentially incompatible secondary use of support email addresses, and data minimization with missing facts. Synthetic code is passed as inert text; the harness does not execute it.

Each request pins one candidate’s `:free` model ID, uses no model fallback, and requests JSON. A fresh catalog lookup must confirm the exact ID and zero prompt/completion prices before inference is allowed. The script records raw responses, latency, token usage and any cost returned by OpenRouter. It validates JSON parsing and required fields, rule and chunk IDs, rule/chunk source association, exact quotation matches, and stated temporal status.

The prepared retrieval set contains 9 regulatory rules across the three scenarios and 27 retrieved chunks. On 2026-11-29, EU GDPR entries are marked `In force`; the supplied Indian DPDP Act and Rules entries are marked `Not yet in force`. For example, `IN-DPDP-8-5` and `IN-DPDP-RULE-6` are future obligations in the PII logging scenario. The benchmark checks those metadata values; it does not independently validate the legal status of the source mappings.

## Results

| Measure | Result |
|---|---|
| Initial combinations attempted | 9 |
| Successful model responses | 0 |
| Catalog verification at runtime | Failed due DNS resolution |
| JSON validation | Not applicable, no model output |
| Rule/chunk and quote validation | Not applicable, no model output |
| Temporal accuracy | Not applicable, no model output |
| Response latency | Not available |
| Prompt/completion tokens | Not available |
| Provider-reported cost | Not available |
| Inference spend in this execution | $0, because no inference calls were made |

There are no individual or aggregate model scores. Regulatory correctness and IRAC adherence require qualitative review and are not inferred from matching quotations. Citation checks, if responses become available, will measure whether IDs, source associations and quotations match the supplied retrieval set; exact quotation matches do not establish correct interpretation.

## Failures and manual review

The environment failed to resolve `openrouter.ai` during the fresh catalog lookup. The harness therefore correctly withheld all inference requests. These are environment/provider-access failures, not model reasoning failures. A later successful run will replace the results file with per-attempt outputs, up to three attempts per combination.

Representative model responses: none. Manual legal review cannot begin until outputs exist. The harness stores raw model response text for review when requests succeed.

## Recommendation

**Primary model:** not selected. **Fallback candidate:** not selected. Naming either now would contradict the requirement to choose from empirical benchmark results. Nemotron is a reasonable first candidate to evaluate because the inspected catalog reported a higher Legal Index than Gemma, but that external index is not a substitute for these scenarios. ERNIE and Gemma remain in the evaluation set.

Run `.venv/bin/python tests/benchmark_llms.py` again from the project directory when outbound DNS and API access are available. Review successful outputs and qualitative legal scores before changing `OPENROUTER_MODEL`.

## Limitations

- Three synthetic scenarios and a small number of retrieved chunks do not establish general legal reasoning performance.
- The benchmark assumes the project’s rule mappings, temporal metadata and source extraction are correct. Retrieval recall and legal coverage were not independently audited.
- Free model availability and rate limits can change. The runtime script rechecks exact catalog IDs and prices before each run; the report’s catalog facts are a dated snapshot.
- A provider can still change the serving endpoint behind a free model ID. The script records the model ID returned in response metadata where available.
- No model output was available for the requested reasoning, citation, JSON, temporal, latency or token-cost comparison.
