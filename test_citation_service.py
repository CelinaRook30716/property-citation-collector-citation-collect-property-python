from citation_service import ResearchNote, collect_unique


class FakeClient:
    def __init__(self):
        self.saved = []
        self.collections = []

    def ensure_collection(self, collection, dimension):
        self.collections.append((collection, dimension))

    def embedding(self, text):
        return [float(len(text))]

    def query(self, collection, embedding, top_k):
        assert self.collections == [(collection, len(embedding))]
        return [{"score": 0.97, "metadata": {"source_url": "https://example.test/lease"}}] if self.saved else []

    def upsert(self, collection, vector, metadata):
        self.saved.append(metadata)


def test_same_source_is_deduped():
    client = FakeClient()
    notes = [
        ResearchNote("P-7", "maintenance", "Boiler inspection due", "https://example.test/lease"),
        ResearchNote("P-7", "inspection", "Inspection reminder", "https://example.test/lease"),
    ]
    assert collect_unique(notes, client) == [notes[0]]
    assert client.collections == [("property-research", 1)]


def test_empty_notes_do_not_create_collection():
    client = FakeClient()
    assert collect_unique([], client) == []
    assert client.collections == []
