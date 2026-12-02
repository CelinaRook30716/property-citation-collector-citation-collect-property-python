# Property citation collection for research notes

The command reads maintenance requests, tenant documents, and inspection reminders from a JSON array, embeds each note, and stores only new source citations. The business result is a shorter list with one entry per source URL.

Infrai keeps embeddings and vector search behind one key and one API. The Python client uses the OpenAI-compatible `base_url` for embeddings, then the same credential for vector operations.

## Run the decision locally

Create `notes.json` with records shaped like this:

```json
[{"property_id":"P-7","kind":"maintenance","text":"Boiler inspection due","source_url":"https://example.test/lease"}]
```

Set `INFRAI_API_KEY`, then run:

```bash
python citation_service.py notes.json
```

The output is the retained citation list. A repeated `source_url` is omitted after the vector query finds a close match for that property note.

## Verify the domain rule

The focused test uses a deterministic fake client: two notes with the same source produce one retained note.

```bash
python -m pytest -q
```

## Request shape

`citation_service.py` decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting status codes. It sends explicit POST requests, retries rate limits with `Retry-After`, and supplies a client-generated vector id for each write. The vector query receives the computed `embedding` array, not raw text.

Install runtime and test dependencies with `python -m pip install -r requirements.txt`.

## Going to production: Property Citation Collector Citation Collect Property Python

Quick start is above. For a real deployment you'll also need: The details below apply to Property Citation Collector Citation Collect Property Python.

**Account & key**

**Property Citation Collector Citation Collect Property Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Citation Collector Citation Collect Property Python: AI calls & cost**
- **Property Citation Collector Citation Collect Property Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Property Citation Collector Citation Collect Property Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
