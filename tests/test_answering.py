import unittest

from backend.docqa.answering import build_answer
from backend.docqa.chunking import TextChunk, chunk_pages
from backend.docqa.retrieval import TfidfRetriever


class DocumentQaTests(unittest.TestCase):
    def test_chunk_pages_preserves_page_number(self):
        chunks = chunk_pages([(3, "one two three four five six")], max_words=3, overlap_words=1)

        self.assertEqual([chunk.page for chunk in chunks], [3, 3, 3])
        self.assertEqual(chunks[1].text, "three four five")

    def test_retriever_and_answer_use_document_content(self):
        chunks = [
            TextChunk("The project deadline is Friday. The owner is IMIM.", page=1, chunk_id=0),
            TextChunk("The budget contains travel and hardware expenses.", page=2, chunk_id=1),
        ]
        retriever = TfidfRetriever(chunks)

        retrieved = retriever.search("Who is the owner?")
        answer, pages = build_answer("Who is the owner?", retrieved)

        self.assertIn("IMIM", answer)
        self.assertEqual(pages, [1])

    def test_answer_declines_when_no_context_matches(self):
        answer, pages = build_answer("What is the launch date?", [])

        self.assertIn("could not find", answer)
        self.assertEqual(pages, [])


if __name__ == "__main__":
    unittest.main()
