"""Evaluate RAG retrieval accuracy: reports Hit@3 on chapter titles and topics."""
from django.conf import settings
from django.core.management.base import BaseCommand

from learn import rag
from learn.models import Chapter


class Command(BaseCommand):
    help = "Evaluate RAG retrieval hit@3 on chapter queries"

    def add_arguments(self, parser):
        parser.add_argument(
            "--hybrid",
            action="store_true",
            help="Opt in to hybrid dense+BM25 evaluation (sends chapter text to Google Gemini)",
        )

    def handle(self, *args, **options):
        use_hybrid = bool(options.get("hybrid"))
        if use_hybrid:
            self.stdout.write("Notice: Hybrid retrieval sends chapter text and queries to Google Gemini.")

        self.stdout.write("Note: Title queries are an easy, optimistic test.")

        chapters = list(Chapter.objects.select_related("book__classroom").all())
        if not chapters:
            self.stdout.write("No chapters found in the database to evaluate. Upload a book first.")
            return

        queries = []
        for ch in chapters:
            rag.ensure_chunks(ch)
            classroom = ch.book.classroom
            # Query 1: Chapter title
            if ch.title.strip():
                queries.append((classroom, ch.id, ch.title.strip()))
            # Query 2: Chapter title + topics
            if ch.topics:
                q2 = f"{ch.title} {' '.join(ch.topics)}".strip()
                queries.append((classroom, ch.id, q2))

        if not queries:
            self.stdout.write("No valid queries could be constructed.")
            return

        total_queries = len(queries)

        # 1. Measure BM25 only
        bm25_hits = 0
        for classroom, target_ch_id, query_str in queries:
            results = rag.retrieve_passages(classroom, query=query_str, top_k=3, mode="bm25")
            if any(chunk.chapter_id == target_ch_id for chunk in results):
                bm25_hits += 1

        bm25_hit3 = bm25_hits / total_queries
        self.stdout.write(f"RAG Evaluation ({total_queries} queries):")
        self.stdout.write(f"- BM25 Hit@3: {bm25_hit3:.1%} ({bm25_hits}/{total_queries})")

        # 2. Measure Hybrid only if opted in
        if not use_hybrid:
            self.stdout.write("- Hybrid RRF: not evaluated (use --hybrid to opt in)")
        elif not getattr(settings, "GEMINI_API_KEY", ""):
            self.stdout.write("- Hybrid RRF: not evaluated (no GEMINI_API_KEY configured)")
        else:
            hybrid_hits = 0
            hybrid_failed = False
            for classroom, target_ch_id, query_str in queries:
                try:
                    results = rag.retrieve_passages(classroom, query=query_str, top_k=3, mode="hybrid")
                except Exception as e:
                    hybrid_failed = True
                    break
                if any(chunk.chapter_id == target_ch_id for chunk in results):
                    hybrid_hits += 1

            if hybrid_failed:
                self.stdout.write("- Hybrid RRF: not measured (embeddings failed)")
            else:
                hybrid_hit3 = hybrid_hits / total_queries
                self.stdout.write(f"- Hybrid RRF Hit@3: {hybrid_hit3:.1%} ({hybrid_hits}/{total_queries})")
