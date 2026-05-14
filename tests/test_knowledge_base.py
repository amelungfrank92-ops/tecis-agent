"""
Test suite for Knowledge Base Loader (TDD approach)
Tests cover: loading, chunking, metadata, search, and statistics
"""

import pytest
import os
from pathlib import Path
from agent.knowledge_base import KnowledgeBase


class TestKnowledgeBaseLoading:
    """Test loading and document retrieval"""

    @pytest.fixture
    def kb(self):
        """Create a KnowledgeBase instance with test data"""
        kb_path = Path(__file__).parent.parent / "kb"
        return KnowledgeBase(kb_path=str(kb_path))

    def test_load_all_documents(self, kb):
        """Test that all KB files are loaded successfully"""
        docs = kb.load_all_documents()
        assert isinstance(docs, list)
        assert len(docs) == 13, f"Expected 13 files, got {len(docs)}"
        # Each document should have content
        for doc in docs:
            assert len(doc) > 0, "Document should not be empty"

    def test_load_category(self, kb):
        """Test loading documents from a specific category"""
        # Test loading investment category
        investment_docs = kb.load_category("investment")
        assert isinstance(investment_docs, list)
        assert len(investment_docs) > 0, "Should load at least one investment document"

        # Test loading rentenversicherung category
        rente_docs = kb.load_category("rentenversicherung")
        assert isinstance(rente_docs, list)
        assert len(rente_docs) > 0, "Should load at least one rentenversicherung document"

    def test_document_structure(self, kb):
        """Test that documents have valid structure"""
        docs = kb.load_all_documents()
        for doc in docs:
            # Should have headers
            assert "#" in doc, "Documents should contain markdown headers"
            # Should have content
            assert len(doc.strip()) > 20, "Documents should have meaningful content"


class TestRAGChunking:
    """Test RAG document chunking functionality"""

    @pytest.fixture
    def kb(self):
        kb_path = Path(__file__).parent.parent / "kb"
        return KnowledgeBase(kb_path=str(kb_path))

    def test_rag_document_chunks(self, kb):
        """Test that documents are split into RAG chunks correctly"""
        chunks = kb.get_rag_chunks(chunk_size=500, overlap=100)
        assert isinstance(chunks, list)
        assert len(chunks) > 0, "Should generate at least one chunk"

        # Check chunk sizes are reasonable (with some tolerance)
        for chunk in chunks:
            assert len(chunk) > 0, "Chunks should not be empty"
            # Chunks should be roughly in the target size (allowing for natural boundaries)
            assert len(chunk) < 1000, f"Chunk too large: {len(chunk)}"

    def test_rag_chunks_with_metadata(self, kb):
        """Test that RAG chunks include proper metadata"""
        chunks = kb.get_rag_chunks_with_metadata()
        assert isinstance(chunks, list)
        assert len(chunks) > 0, "Should generate chunks with metadata"

        # Check structure of each chunk
        for chunk in chunks:
            assert isinstance(chunk, dict), "Chunk should be a dictionary"
            assert "text" in chunk, "Chunk should have 'text' field"
            assert "category" in chunk, "Chunk should have 'category' field"
            assert "file" in chunk, "Chunk should have 'file' field"
            assert "source" in chunk, "Chunk should have 'source' field"

            # Validate field types
            assert isinstance(chunk["text"], str), "Text should be string"
            assert isinstance(chunk["category"], str), "Category should be string"
            assert isinstance(chunk["file"], str), "File should be string"
            assert isinstance(chunk["source"], str), "Source should be string"

            # Text should have content
            assert len(chunk["text"]) > 0, "Chunk text should not be empty"

    def test_category_metadata(self, kb):
        """Test that metadata includes correct category and file info"""
        chunks = kb.get_rag_chunks_with_metadata()

        # Collect all categories found
        categories_found = set()
        files_found = set()

        for chunk in chunks:
            categories_found.add(chunk["category"])
            files_found.add(chunk["file"])

        # Should have multiple categories
        assert len(categories_found) > 1, "Should have multiple categories"

        # All categories should be valid (no empty strings)
        assert all(cat for cat in categories_found), "Categories should not be empty"

        # Files should contain markdown filenames
        assert all(".md" in f for f in files_found), "Files should be markdown files"


class TestSearch:
    """Test search functionality"""

    @pytest.fixture
    def kb(self):
        kb_path = Path(__file__).parent.parent / "kb"
        return KnowledgeBase(kb_path=str(kb_path))

    def test_search_returns_results(self, kb):
        """Test that search returns relevant results"""
        # Search for a common term in KB
        results = kb.search("Aktie", limit=3)
        assert isinstance(results, list)
        assert len(results) > 0, "Should find results for 'Aktie'"

        # Each result should be a dictionary with proper structure
        for result in results:
            assert isinstance(result, dict)
            assert "text" in result
            assert "file" in result
            assert "category" in result


class TestCategoriesAndMetadata:
    """Test category listing and statistics"""

    @pytest.fixture
    def kb(self):
        kb_path = Path(__file__).parent.parent / "kb"
        return KnowledgeBase(kb_path=str(kb_path))

    def test_get_categories(self, kb):
        """Test getting list of all categories"""
        categories = kb.get_categories()
        assert isinstance(categories, list)
        assert len(categories) > 0, "Should have at least one category"

        # Expected categories based on KB structure
        expected_categories = {
            "investment",
            "altersvorsorge",
            "krankenversicherung",
            "sachversicherung",
            "rentenversicherung"
        }

        # Check that we have the expected categories
        found_categories = set(categories)
        assert expected_categories.issubset(found_categories), \
            f"Missing categories. Expected {expected_categories}, got {found_categories}"

    def test_get_stats(self, kb):
        """Test getting KB statistics"""
        stats = kb.get_stats()
        assert isinstance(stats, dict)

        # Check required fields
        assert "total_categories" in stats
        assert "total_files" in stats
        assert "files_per_category" in stats
        assert "estimated_chunks" in stats

        # Validate values
        assert stats["total_categories"] > 0
        assert stats["total_files"] == 13, f"Expected 13 files, got {stats['total_files']}"
        assert isinstance(stats["files_per_category"], dict)
        assert stats["estimated_chunks"] > 0

        # Check that files_per_category sums to total_files
        sum_files = sum(stats["files_per_category"].values())
        assert sum_files == stats["total_files"], \
            f"Files per category sum {sum_files} != total files {stats['total_files']}"


class TestIntegration:
    """Integration tests combining multiple features"""

    @pytest.fixture
    def kb(self):
        kb_path = Path(__file__).parent.parent / "kb"
        return KnowledgeBase(kb_path=str(kb_path))

    def test_full_workflow(self, kb):
        """Test complete workflow: load, chunk, search, stats"""
        # Load all documents
        docs = kb.load_all_documents()
        assert len(docs) == 13

        # Get statistics
        stats = kb.get_stats()
        assert stats["total_files"] == 13

        # Get categories
        categories = kb.get_categories()
        assert len(categories) > 0

        # Get chunks with metadata
        chunks = kb.get_rag_chunks_with_metadata()
        assert len(chunks) > 0

        # Search for something
        results = kb.search("Versicherung", limit=5)
        assert isinstance(results, list)

    def test_kb_initialization_with_default_path(self):
        """Test that KB can be initialized with default path"""
        # This should work if run from the project root
        try:
            kb = KnowledgeBase()  # Uses default "./kb"
            docs = kb.load_all_documents()
            assert len(docs) == 13
        except FileNotFoundError:
            # It's ok if default path doesn't exist, we're in a test context
            pass
