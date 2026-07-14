"""Semantic memory via ChromaDB."""
import uuid, datetime

_client = None
_embed  = None
_collection = None

def _get_collection():
    global _client, _embed, _collection
    if _collection is None:
        import chromadb
        from echo.config import MEMORY_DIR
        from echo.brain.procedural import _get_encoder
        
        _client = chromadb.PersistentClient(path=str(MEMORY_DIR))
        
        # Re-use the SentenceTransformer encoder from the procedural module
        # to avoid loading the model twice on cold start.
        encoder = _get_encoder()
        
        class SharedEmbeddingFunction:
            def __call__(self, input):
                return encoder.encode(list(input), convert_to_numpy=True).tolist()
            def embed_query(self, input):
                return self.__call__(input)
            def name(self):
                return "sentence_transformer"
                
        _embed = SharedEmbeddingFunction()
        _collection = _client.get_or_create_collection("echo_memory", embedding_function=_embed)
    return _collection

def __getattr__(name):
    if name == "collection":
        return _get_collection()
    raise AttributeError(f"module {__name__} has no attribute {name}")

def remember(text, kind="fact"):
    _get_collection().add(
        documents=[text],
        metadatas=[{"kind": kind, "when": datetime.datetime.now().isoformat()}],
        ids=[str(uuid.uuid4())])

def recall(query, n=5):
    coll = _get_collection()
    if coll.count() == 0: return []
    r = coll.query(query_texts=[query], n_results=min(n, coll.count()))
    return r['documents'][0] if r['documents'] else []

def all_memories():
    coll = _get_collection()
    if coll.count() == 0: return []
    d = coll.get()
    return list(zip(d['documents'], d['metadatas']))

def wipe():
    coll = _get_collection()
    for mid in coll.get()['ids']:
        coll.delete(ids=[mid])