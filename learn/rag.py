"""Retrieval Augmented Generation (RAG) for textbook chapters:
Chunking, Devanagari/Kannada-aware tokenisation, BM25, Gemini embeddings, and Reciprocal Rank Fusion.
"""
import json
import logging
import math
import os
import re
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict

from django.conf import settings

from engine.curriculum import topic_name
from engine.ui import GLOSSARY
from .models import BookChunk, Chapter

log = logging.getLogger(__name__)

TARGET_CHUNK_SIZE = 900
OVERLAP_SIZE = 150
BATCH_EMBED_LIMIT = 50
EMBED_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:batchEmbedContents"

# Regex for sentence and paragraph boundaries including Latin punctuation and Indic dandas
# \u0964 = danda (।), \u0965 = double danda (॥)
BOUNDARY_REGEX = re.compile(r"(\n\s*\n+|[\n\r]+|[.?!।॥]+(?:\s+|$))")


def tokenize(text):
    """Devanagari, Kannada and English word tokeniser.
    Standard Python \\w drops combining vowel marks and viramas, so we group characters
    by unicodedata general categories: Letters (L*), Marks (M*), and Numbers (N*).
    """
    tokens = []
    curr = []
    for c in text:
        cat = unicodedata.category(c)[0]
        if cat in ("L", "M", "N"):
            curr.append(c)
        else:
            if curr:
                tokens.append("".join(curr).lower())
                curr = []
    if curr:
        tokens.append("".join(curr).lower())
    return tokens


def chunk_text(text, target_size=TARGET_CHUNK_SIZE, overlap=OVERLAP_SIZE):
    """Split text into chunks of about target_size at paragraph/sentence boundaries
    with about overlap character overlap.
    """
    text = text.strip()
    if not text:
        return []
    if len(text) <= target_size:
        return [text]

    # Split into units keeping the delimiters attached
    raw_pieces = BOUNDARY_REGEX.split(text)
    pieces = []
    for i in range(0, len(raw_pieces) - 1, 2):
        chunk_part = raw_pieces[i] + raw_pieces[i + 1]
        if chunk_part:
            pieces.append(chunk_part)
    if len(raw_pieces) % 2 == 1 and raw_pieces[-1]:
        pieces.append(raw_pieces[-1])

    if not pieces:
        pieces = [text]

    chunks = []
    i = 0
    n = len(pieces)

    while i < n:
        current_pieces = []
        current_len = 0
        j = i
        while j < n:
            p = pieces[j]
            current_pieces.append(p)
            current_len += len(p)
            j += 1
            if current_len >= target_size:
                break

        chunk_str = "".join(current_pieces).strip()
        if chunk_str:
            chunks.append(chunk_str)

        if j >= n:
            break

        # Calculate overlap by walking backwards from j
        back_len = 0
        next_i = j
        for k in range(j - 1, i, -1):
            back_len += len(pieces[k])
            if back_len >= overlap:
                next_i = k
                break

        # Ensure forward progress
        if next_i <= i:
            next_i = i + 1
        i = next_i

    return chunks


def build_chunks(chapter):
    """Rebuild chunks for a chapter."""
    chapter.chunks.all().delete()
    texts = chunk_text(chapter.text)
    new_chunks = [
        BookChunk(chapter=chapter, order=idx, text=t)
        for idx, t in enumerate(texts)
    ]
    created = BookChunk.objects.bulk_create(new_chunks)
    return created


def ensure_chunks(chapter):
    """Build chunks lazily if they don't exist yet, or rebuild if text changed."""
    existing = list(chapter.chunks.order_by("order"))
    if not chapter.text.strip():
        if existing:
            chapter.chunks.all().delete()
        return []
    if not existing:
        return build_chunks(chapter)
    fresh_chunks = chunk_text(chapter.text)
    if [c.text for c in existing] != fresh_chunks:
        return build_chunks(chapter)
    return existing


def get_embed_model():
    return getattr(settings, "EMBED_MODEL", None) or os.environ.get("EMBED_MODEL", "gemini-embedding-2")


def fetch_embeddings(texts, is_query=False, titles=None, timeout=15):
    """Call Google Gemini batchEmbedContents API.
    Model takes no taskType, so queries are prefixed with 'task: search result | query: '
    and documents with 'title: {title} | text: {text}'.
    """
    key = getattr(settings, "GEMINI_API_KEY", "")
    if not key or not texts:
        return None

    model = get_embed_model()
    url = f"{EMBED_URL.format(model)}"

    requests = []
    for idx, t in enumerate(texts):
        if is_query:
            prefixed = f"task: search result | query: {t}"
        else:
            title = titles[idx] if titles and idx < len(titles) else "Document"
            prefixed = f"title: {title} | text: {t}"
        requests.append({
            "model": f"models/{model}",
            "content": {"parts": [{"text": prefixed}]},
            "output_dimensionality": 768,
        })

    all_embeddings = []
    # Batch in at most BATCH_EMBED_LIMIT
    for start in range(0, len(requests), BATCH_EMBED_LIMIT):
        batch = requests[start:start + BATCH_EMBED_LIMIT]
        body = json.dumps({"requests": batch}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
                raw_embeds = data.get("embeddings", [])
                for item in raw_embeds:
                    all_embeddings.append(item.get("values", []))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            log.warning("Embedding request failed: %s", e)
            return None

    return all_embeddings


def cosine_similarity(v1, v2):
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a, b in zip(v1, v2)))
    norm2 = math.sqrt(sum(b * b for a, b in zip(v1, v2)))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


class BM25Index:
    """Pure Python BM25 index."""
    def __init__(self, corpus_chunks, k1=1.5, b=0.75):
        self.chunks = corpus_chunks
        self.k1 = k1
        self.b = b
        self.doc_tokens = [tokenize(c.text) for c in corpus_chunks]
        self.doc_lens = [len(toks) for toks in self.doc_tokens]
        self.N = len(corpus_chunks)
        self.avgdl = sum(self.doc_lens) / self.N if self.N > 0 else 1.0

        self.df = Counter()
        self.tf = []
        for toks in self.doc_tokens:
            counts = Counter(toks)
            self.tf.append(counts)
            for t in counts:
                self.df[t] += 1

    def idf(self, term):
        df_t = self.df.get(term, 0)
        return math.log(1.0 + (self.N - df_t + 0.5) / (df_t + 0.5))

    def score(self, query_tokens):
        scores = [0.0] * self.N
        for term in query_tokens:
            idf_val = self.idf(term)
            for i in range(self.N):
                tf_val = self.tf[i].get(term, 0)
                if tf_val > 0:
                    numerator = tf_val * (self.k1 + 1.0)
                    denominator = tf_val + self.k1 * (1.0 - self.b + self.b * (self.doc_lens[i] / self.avgdl))
                    scores[i] += idf_val * (numerator / denominator)
        return scores


def expand_query(topics=None, query=""):
    """Expand topic queries with topic names and engine.ui.GLOSSARY terms in en, hi, kn."""
    parts = []
    if query:
        parts.append(str(query).strip())

    if topics:
        for t in topics:
            parts.append(t)
            for lang in ("en", "hi", "kn"):
                try:
                    name = topic_name(t, lang)
                    if name:
                        parts.append(name)
                except Exception:
                    pass
            for triple in GLOSSARY.get(t, []):
                parts.extend(triple)

    return " ".join(parts)


def retrieve_passages(classroom, topics=None, chapter=None, query="", top_k=5, mode="auto"):
    """Retrieve relevant textbook passages for a classroom.
    Never retrieves outside the requesting teacher's own class books.
    Modes:
      - 'auto': hybrid (BM25 + dense RRF) if key is present, falling back to BM25.
      - 'bm25': purely BM25 ranking (no embeddings or network calls).
      - 'hybrid': strictly hybrid (BM25 + dense RRF); raises RuntimeError if embeddings fail.
    """
    if chapter:
        if chapter.book.classroom_id != classroom.id:
            return []
        ensure_chunks(chapter)
        chunks = list(chapter.chunks.all().order_by("order"))
    else:
        # Collect all chapters for this classroom's books
        from .models import Book
        books = classroom.books.prefetch_related("chapters__chunks").all()
        chunks = []
        for b in books:
            for ch in b.chapters.all():
                ensure_chunks(ch)
                chunks.extend(list(ch.chunks.all().order_by("order")))

    if not chunks:
        return []

    expanded_query = expand_query(topics=topics, query=query)
    query_tokens = tokenize(expanded_query)

    # 1. BM25 scoring
    bm25 = BM25Index(chunks)
    bm25_scores = bm25.score(query_tokens) if query_tokens else [0.0] * len(chunks)

    # Rank by BM25 descending
    bm25_ranked = sorted(range(len(chunks)), key=lambda idx: bm25_scores[idx], reverse=True)
    if mode == "bm25":
        return [chunks[idx] for idx in bm25_ranked[:top_k]]

    bm25_ranks = {doc_idx: rank + 1 for rank, doc_idx in enumerate(bm25_ranked)}

    # 2. Embedding scoring (if key configured and embeddings available)
    current_model = get_embed_model()
    dense_ranks = {}
    key = getattr(settings, "GEMINI_API_KEY", "")

    if mode == "hybrid" and not key:
        raise RuntimeError("No GEMINI_API_KEY configured for hybrid retrieval.")

    if (key and expanded_query) or mode == "hybrid":
        # Check if any chunk needs embedding
        unembedded = [c for c in chunks if not c.embedding or c.embed_model != current_model]
        if unembedded:
            titles = [c.chapter.title for c in unembedded]
            texts = [c.text for c in unembedded]
            embeds = fetch_embeddings(texts, is_query=False, titles=titles)
            if embeds and len(embeds) == len(unembedded):
                for c, emb in zip(unembedded, embeds):
                    c.embedding = emb
                    c.embed_model = current_model
                    c.save(update_fields=["embedding", "embed_model"])
            elif mode == "hybrid":
                raise RuntimeError("Failed to compute embeddings for textbook chunks.")

        # Fetch query embedding
        query_embeds = fetch_embeddings([expanded_query], is_query=True)
        if query_embeds and len(query_embeds) > 0 and query_embeds[0]:
            q_vec = query_embeds[0]
            dense_scores = []
            valid_dense = False
            for c in chunks:
                if c.embedding and c.embed_model == current_model:
                    sim = cosine_similarity(q_vec, c.embedding)
                    dense_scores.append(sim)
                    valid_dense = True
                else:
                    dense_scores.append(-1.0)

            if valid_dense:
                dense_ranked = sorted(range(len(chunks)), key=lambda idx: dense_scores[idx], reverse=True)
                dense_ranks = {doc_idx: rank + 1 for rank, doc_idx in enumerate(dense_ranked)}
            elif mode == "hybrid":
                raise RuntimeError("No valid embeddings found for dense ranking.")
        elif mode == "hybrid":
            raise RuntimeError("Failed to compute embedding for query.")

    if mode == "hybrid" and not dense_ranks:
        raise RuntimeError("Hybrid ranking could not compute dense embeddings.")

    # 3. Reciprocal Rank Fusion (RRF k = 60)
    rrf_k = 60
    rrf_scores = []
    for idx in range(len(chunks)):
        score = 1.0 / (rrf_k + bm25_ranks[idx])
        if idx in dense_ranks:
            score += 1.0 / (rrf_k + dense_ranks[idx])
        rrf_scores.append((score, chunks[idx]))

    rrf_scores.sort(key=lambda x: x[0], reverse=True)
    results = [chunk for score, chunk in rrf_scores[:top_k]]
    return results
