from __future__ import annotations

from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlparse
import uuid

from backend.docqa.answering import build_answer
from backend.docqa.chunking import chunk_pages
from backend.docqa.pdf_loader import load_pdf_pages
from backend.docqa.retrieval import RetrievedChunk, TfidfRetriever


HOST = "127.0.0.1"
PORT = 8000
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@dataclass
class IndexedDocument:
    filename: str
    retriever: TfidfRetriever


DOCUMENTS: dict[str, IndexedDocument] = {}


def index_pdf(file_bytes: bytes, filename: str) -> TfidfRetriever:
    suffix = Path(filename).suffix or ".pdf"
    with NamedTemporaryFile(delete=False, suffix=suffix) as handle:
        handle.write(file_bytes)
        temp_path = Path(handle.name)

    try:
        pages = load_pdf_pages(temp_path)
        chunks = chunk_pages(pages)
        return TfidfRetriever(chunks)
    finally:
        temp_path.unlink(missing_ok=True)


class ApiHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed_path = urlparse(self.path).path
        if parsed_path == "/api/health":
            self._send_json({"status": "ok"})
            return
        self._serve_frontend(parsed_path)

    def do_POST(self) -> None:
        parsed_path = urlparse(self.path).path
        if parsed_path == "/api/upload":
            self._handle_upload()
            return
        if parsed_path == "/api/ask":
            self._handle_question()
            return
        self._send_json({"error": "Route not found"}, status=404)

    def _handle_upload(self) -> None:
        content_type = self.headers.get("Content-Type", "")
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))

        if "multipart/form-data" not in content_type:
            self._send_json({"error": "Expected multipart PDF upload."}, status=400)
            return

        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + content_type.encode() + b"\n\n" + body
        )
        file_part = next(
            (
                part
                for part in message.iter_parts()
                if part.get_param("name", header="content-disposition") == "pdf"
            ),
            None,
        )

        if file_part is None or not file_part.get_filename():
            self._send_json({"error": "Choose a PDF file first."}, status=400)
            return

        filename = file_part.get_filename()
        try:
            retriever = index_pdf(file_part.get_payload(decode=True) or b"", filename)
        except Exception as exc:
            self._send_json({"error": f"Could not index PDF: {exc}"}, status=400)
            return

        document_id = uuid.uuid4().hex
        DOCUMENTS[document_id] = IndexedDocument(filename=filename, retriever=retriever)
        self._send_json(
            {
                "document_id": document_id,
                "filename": filename,
                "chunks": len(retriever.chunks),
            }
        )

    def _handle_question(self) -> None:
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        except json.JSONDecodeError:
            self._send_json({"error": "Expected JSON request body."}, status=400)
            return

        document_id = str(payload.get("document_id", ""))
        question = str(payload.get("question", "")).strip()
        document = DOCUMENTS.get(document_id)

        if document is None:
            self._send_json({"error": "Upload a PDF before asking a question."}, status=400)
            return
        if not question:
            self._send_json({"error": "Enter a question."}, status=400)
            return

        retrieved = document.retriever.search(question)
        answer, pages = build_answer(question, retrieved)
        self._send_json(
            {
                "answer": answer,
                "pages": pages,
                "context": [_serialize_context(item) for item in retrieved],
            }
        )

    def _serve_frontend(self, request_path: str) -> None:
        relative_path = "index.html" if request_path == "/" else request_path.lstrip("/")
        file_path = (FRONTEND_DIR / relative_path).resolve()

        if not file_path.is_file() or FRONTEND_DIR.resolve() not in file_path.parents:
            self._send_json({"error": "Page not found"}, status=404)
            return

        content_type = _content_type(file_path)
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def _serialize_context(item: RetrievedChunk) -> dict:
    return {
        "page": item.chunk.page,
        "score": round(item.score, 3),
        "text": item.chunk.text,
    }


def _content_type(path: Path) -> str:
    return {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
    }.get(path.suffix, "application/octet-stream")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), ApiHandler)
    print(f"Backend API and frontend running at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()

