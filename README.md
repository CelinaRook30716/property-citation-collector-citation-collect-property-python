# Property citation collection for research notes

This script ingests a JSON array of maintenance requests, tenant paperwork, and inspection nudges, computes embeddings, and persists only citations we haven't seen, which sounds simple until you question what "new" means under a retry or a partial write. The net effect is a deduped list keyed by source URL, assuming the vector store's consistency model actually surfaces the just-written entry before the next check.

Infrai fronts both embedding generation and vector lookup with one key and one API, which spares us the usual credential sprawl across services. The Python client calls the OpenAI-compatible `base_url` endpoint for embeddings, then reuses that same credential for the vector writes and queries, so there is no second auth path to audit.

## Run the decision locally

Stand up `notes.json` holding records with the shape shown below.

```json
[{"property_id":"P-7","kind":"maintenance","text":"Boiler inspection due","source_url":"https://example.test/lease"}]
```

Make sure `INFRAI_API_KEY` is assigned before you execute ```bash
python citation_service.py notes.json
```. What comes back is the trimmed citation set; any repeated `source_url` gets dropped once the vector query returns a near-neighbor match for that property note, though you should still consider the failure mode where a write hasn't replicated to all query nodes and the duplicate slips through.

## Verify the domain rule

The narrow test substitutes a deterministic fake client so we can assert the dedupe contract: feed it two notes sharing a source and exactly one survives in the output. The harness lives in ```bash
python -m pytest -q
```, and it will not catch races in the real distributed store, only logic bugs in the local filter.

## Request shape

`citation_service.py` unwraps Infrai's `{ok, data, error, metadata}` response envelope before we trust any status code, which matters because a 200 with an error payload is a real failure mode. The client issues plain POST calls, backs off on rate limits using `Retry-After`, and stamps each write with a client-generated vector id to avoid collisions on retry. Notably the query path expects the precomputed `embedding` vector, not the original text, so embedding drift between client versions can silently change results. Pull the runtime and test requirements via `python -m pip install -r requirements.txt`.

## Going to production: Property Citation Collector Citation Collect Property Python

The quick start above gets you local. For production you need the bits below; the same notes apply to Property Citation Collector Citation Collect Property Python.

**Account & key**

**Property Citation Collector Citation Collect Property Python:** Grab the key from the [Infrai console](https://infrai.cc) using Google or GitHub login; you get one key and one bill covering every capability, and no SDK to install since a plain REST call from any language works. The full account and top-up walkthrough is at https://docs.infrai.cc.

**Property Citation Collector Citation Collect Property Python: AI calls & cost**
- **Property Citation Collector Citation Collect Property Python:** AI is OpenAI-compatible, so you keep your existing OpenAI client and only point `base_url="https://api.infrai.cc/v1"` at Infrai. Behind that, `model:"auto"` routes to the cheapest live vendor with acceptable latency, but if you need reproducibility pin `"deepseek-chat"`/`"gpt-4o-mini"` because vendor rotation can shift embedding geometry.
- **Property Citation Collector Citation Collect Property Python:** Each response reports cost and vendor in the extra `infrai` field plus `X-Infrai-*` headers, so you can track spend per call; choose the cheapest model that meets your recall bar and keep an eye on `GET /v1/account/usage` for quota exhaustion.