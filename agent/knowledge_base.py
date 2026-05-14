"""
Knowledge Base Loader for Tecis WhatsApp Agent

Handles loading, chunking, and searching KB documents with RAG support.
"""

import os
import re
from pathlib import Path
from typing import List, Dict, Optional


class KnowledgeBase:
    """
    Knowledge Base Loader supporting:
    - Loading markdown documents from organized category structure
    - Splitting into RAG-optimized chunks with overlap
    - Metadata tracking (category, file, source)
    - Keyword search
    - Statistics and category listing
    """

    def __init__(self, kb_path: str = "./kb"):
        """
        Initialize the Knowledge Base loader.

        Args:
            kb_path: Path to the knowledge base directory (default: "./kb")
        """
        self.kb_path = Path(kb_path)
        if not self.kb_path.exists():
            raise FileNotFoundError(f"KB path does not exist: {kb_path}")

        self._documents = None
        self._chunks = None
        self._chunks_with_metadata = None

    def load_all_documents(self) -> List[str]:
        """
        Load all markdown documents from the KB directory recursively.

        Returns:
            List of document contents (strings)
        """
        documents = []

        # Find all .md files recursively
        for md_file in sorted(self.kb_path.rglob("*.md")):
            try:
                with open(md_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    if content.strip():  # Only add non-empty documents
                        documents.append(content)
            except Exception as e:
                print(f"Warning: Could not load {md_file}: {e}")

        self._documents = documents
        return documents

    def load_category(self, category: str) -> List[str]:
        """
        Load all documents from a specific category.

        Args:
            category: Category name (e.g., "investment", "altersvorsorge")

        Returns:
            List of document contents from that category
        """
        documents = []
        category_path = self.kb_path / category

        if not category_path.exists():
            return documents

        # Find all .md files in category
        for md_file in sorted(category_path.glob("*.md")):
            try:
                with open(md_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    if content.strip():
                        documents.append(content)
            except Exception as e:
                print(f"Warning: Could not load {md_file}: {e}")

        return documents

    def get_categories(self) -> List[str]:
        """
        Get list of all available categories.

        Returns:
            List of category names
        """
        categories = []

        # List all directories in kb_path
        if self.kb_path.exists():
            for item in sorted(self.kb_path.iterdir()):
                if item.is_dir() and not item.name.startswith("."):
                    categories.append(item.name)

        return categories

    def _split_by_headers(self, text: str) -> List[str]:
        """
        Split document text by ## headers into sections.

        Args:
            text: Document text

        Returns:
            List of text sections
        """
        sections = []

        # Split by ## headers (level 2 headers)
        parts = re.split(r'^## ', text, flags=re.MULTILINE)

        # First part (before any ##) is preamble
        if parts[0].strip():
            sections.append(parts[0].strip())

        # Add remaining parts with their headers back
        for part in parts[1:]:
            section = "## " + part.strip()
            if section.strip():
                sections.append(section)

        return sections if sections else [text]

    def get_rag_chunks(self, chunk_size: int = 500, overlap: int = 100) -> List[str]:
        """
        Split documents into RAG-optimized chunks with overlap.

        Args:
            chunk_size: Target chunk size in characters (default: 500)
            overlap: Overlap between chunks in characters (default: 100)

        Returns:
            List of text chunks
        """
        if self._documents is None:
            self.load_all_documents()

        chunks = []

        for doc in self._documents:
            # Split by sections first
            sections = self._split_by_headers(doc)

            for section in sections:
                # Split long sections into chunks with overlap
                section_len = len(section)

                if section_len <= chunk_size:
                    # Section fits in one chunk
                    if section.strip():
                        chunks.append(section.strip())
                else:
                    # Split into multiple chunks with overlap
                    stride = chunk_size - overlap
                    pos = 0

                    while pos < section_len:
                        end_pos = min(pos + chunk_size, section_len)
                        chunk = section[pos:end_pos].strip()

                        if chunk:
                            chunks.append(chunk)

                        # Move to next position
                        if end_pos >= section_len:
                            break
                        pos += stride

        return chunks

    def get_rag_chunks_with_metadata(self) -> List[Dict]:
        """
        Get RAG chunks with metadata (category, file, source).

        Returns:
            List of dictionaries with keys: text, category, file, source
        """
        chunks_with_meta = []

        # Iterate through categories and files
        for category_dir in sorted(self.kb_path.iterdir()):
            if not category_dir.is_dir() or category_dir.name.startswith("."):
                continue

            category_name = category_dir.name

            # Find all .md files in category
            for md_file in sorted(category_dir.glob("*.md")):
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        doc_content = f.read()

                    if not doc_content.strip():
                        continue

                    file_name = md_file.name
                    # Split by sections
                    sections = self._split_by_headers(doc_content)

                    for section in sections:
                        # Split into chunks with overlap
                        chunk_size = 500
                        overlap = 100
                        section_len = len(section)

                        if section_len <= chunk_size:
                            if section.strip():
                                chunks_with_meta.append({
                                    "text": section.strip(),
                                    "category": category_name,
                                    "file": file_name,
                                    "source": f"{category_name}/{file_name}"
                                })
                        else:
                            stride = chunk_size - overlap
                            pos = 0

                            while pos < section_len:
                                end_pos = min(pos + chunk_size, section_len)
                                chunk = section[pos:end_pos].strip()

                                if chunk:
                                    chunks_with_meta.append({
                                        "text": chunk,
                                        "category": category_name,
                                        "file": file_name,
                                        "source": f"{category_name}/{file_name}"
                                    })

                                if end_pos >= section_len:
                                    break
                                pos += stride

                except Exception as e:
                    print(f"Warning: Could not process {md_file}: {e}")

        self._chunks_with_metadata = chunks_with_meta
        return chunks_with_meta

    def search(self, query: str, limit: int = 3) -> List[Dict]:
        """
        Simple keyword search across all chunks.

        Args:
            query: Search query string
            limit: Maximum number of results to return

        Returns:
            List of matching chunks with metadata
        """
        if self._chunks_with_metadata is None:
            self.get_rag_chunks_with_metadata()

        # Case-insensitive search
        query_lower = query.lower()
        results = []

        for chunk in self._chunks_with_metadata:
            # Check if query appears in text
            if query_lower in chunk["text"].lower():
                results.append(chunk)
                if len(results) >= limit:
                    break

        return results

    def get_stats(self) -> Dict:
        """
        Get statistics about the knowledge base.

        Returns:
            Dictionary with keys: total_categories, total_files,
            files_per_category, estimated_chunks
        """
        categories = self.get_categories()
        total_files = 0
        files_per_category = {}

        # Count files per category
        for category in categories:
            category_path = self.kb_path / category
            if category_path.exists():
                files = list(category_path.glob("*.md"))
                num_files = len(files)
                files_per_category[category] = num_files
                total_files += num_files

        # Estimate number of chunks
        if self._chunks_with_metadata is None:
            self.get_rag_chunks_with_metadata()

        estimated_chunks = len(self._chunks_with_metadata)

        return {
            "total_categories": len(categories),
            "total_files": total_files,
            "files_per_category": files_per_category,
            "estimated_chunks": estimated_chunks
        }
