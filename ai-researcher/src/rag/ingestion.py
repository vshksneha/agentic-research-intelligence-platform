"""
RAG Document Ingestion Pipeline
Handles fetching, parsing, and preprocessing of research papers.
"""

import io
import requests
import PyPDF2
from typing import List, Optional, Dict, Any
from urllib.parse import urlparse
from src.core import (
    DocumentMetadata,
    DocumentIngestionError,
    get_settings,
)
from src.observability.logging import get_logger
from src.reliability import retry_with_backoff

logger = get_logger(__name__)


class DocumentIngestionService:
    """Service for ingesting and processing research documents."""

    def __init__(self):
        self.settings = get_settings()
        self.logger = get_logger(__name__)
        self.timeout = self.settings.PDF_EXTRACTION_TIMEOUT
        self.max_size_mb = self.settings.MAX_PDF_SIZE_MB

    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def fetch_pdf_from_url(self, url: str) -> bytes:
        """
        Fetch PDF from URL with retry logic.

        Args:
            url: URL of the PDF

        Returns:
            PDF content as bytes

        Raises:
            DocumentIngestionError: If PDF cannot be fetched
        """
        try:
            self.logger.info(f"Fetching PDF from {url}")

            response = requests.get(
                url,
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            response.raise_for_status()

            # Check file size
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > self.max_size_mb * 1024 * 1024:
                raise DocumentIngestionError(
                    f"PDF size exceeds {self.max_size_mb}MB limit"
                )

            self.logger.info(f"Successfully fetched PDF from {url}")
            return response.content

        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch PDF from {url}", exception=e)
            raise DocumentIngestionError(
                f"Failed to fetch PDF from {url}: {str(e)}")

    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """
        Extract text from PDF content.

        Args:
            pdf_content: PDF file content as bytes

        Returns:
            Extracted text

        Raises:
            DocumentIngestionError: If text extraction fails
        """
        try:
            pdf_file = io.BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            text_parts = []
            total_pages = len(pdf_reader.pages)

            self.logger.info(f"Extracting text from {total_pages} pages")

            for page_num, page in enumerate(pdf_reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                except Exception as e:
                    self.logger.warning(
                        f"Failed to extract text from page {page_num}",
                        exception=e,
                    )

            extracted_text = "\n".join(text_parts)
            self.logger.info(
                f"Successfully extracted {len(extracted_text)} characters from PDF"
            )

            return extracted_text

        except Exception as e:
            self.logger.error("Failed to extract text from PDF", exception=e)
            raise DocumentIngestionError(
                f"Failed to extract text from PDF: {str(e)}")

    def ingest_from_url(self, url: str, metadata: DocumentMetadata) -> str:
        """
        Ingest PDF from URL and extract text.

        Args:
            url: URL of the PDF
            metadata: Document metadata

        Returns:
            Extracted text content

        Raises:
            DocumentIngestionError: If ingestion fails
        """
        try:
            pdf_content = self.fetch_pdf_from_url(url)
            text = self.extract_text_from_pdf(pdf_content)

            self.logger.info(
                "Document ingestion successful",
                title=metadata.title,
                source_url=url,
                text_length=len(text),
            )

            return text

        except Exception as e:
            self.logger.error(
                "Document ingestion failed",
                exception=e,
                title=metadata.title,
            )
            raise

    def parse_arxiv_metadata(self, entry: Dict[str, Any]) -> DocumentMetadata:
        """
        Parse arXiv API entry into DocumentMetadata.

        Args:
            entry: arXiv API entry dict

        Returns:
            DocumentMetadata instance
        """
        # Extract arXiv ID from URL or entry
        arxiv_id = None
        if "arxiv_id" in entry:
            arxiv_id = entry["arxiv_id"]
        elif "pdf" in entry and entry["pdf"]:
            # Extract from PDF URL: https://arxiv.org/pdf/2401.12345v1
            arxiv_id = entry["pdf"].split(
                "/")[-1].replace("v", "").split(".")[0]

        return DocumentMetadata(
            source_url=entry.get("pdf", entry.get("url", "")),
            title=entry.get("title", "Unknown"),
            authors=entry.get("authors", []),
            publication_date=entry.get("published_date"),
            arxiv_id=arxiv_id,
            categories=entry.get("categories", []),
            abstract=entry.get("summary", ""),
            doi=entry.get("doi"),
        )


# Global instance
_ingestion_service = DocumentIngestionService()


def get_ingestion_service() -> DocumentIngestionService:
    """Get the global document ingestion service."""
    return _ingestion_service
