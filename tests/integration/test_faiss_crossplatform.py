"""
FAISS Cross-Platform Compatibility Tests

Tests FAISS index operations across different platforms:
- Index creation and loading
- Search consistency
- Serialization/deserialization
- ID mapping

These tests verify that FAISS operations work correctly on
Windows, macOS, and Linux platforms.
"""

import pytest
import numpy as np
import faiss
import tempfile
import os
import hashlib
import pickle
from pathlib import Path


@pytest.mark.integration
class TestFAISSIndexOperations:
    """Test FAISS index creation, loading, and search operations."""

    @pytest.fixture
    def sample_vectors(self):
        """Generate sample 384-dimensional vectors for testing."""
        np.random.seed(42)
        dim = 384
        n_vectors = 100
        vectors = np.random.random((n_vectors, dim)).astype('float32')
        # Normalize vectors (common in semantic search)
        faiss.normalize_L2(vectors)
        return vectors

    @pytest.fixture
    def sample_ids(self):
        """Generate sample IDs for vectors."""
        return [f"INC{40125000 + i:05d}" for i in range(100)]

    def test_faiss_index_creation(self, sample_vectors):
        """Test creating FAISS index from scratch."""
        dim = sample_vectors.shape[1]

        # Create a simple flat L2 index
        index = faiss.IndexFlatL2(dim)

        assert index.d == dim
        assert index.ntotal == 0  # No vectors yet

        # Add vectors
        index.add(sample_vectors)

        assert index.ntotal == len(sample_vectors)

    def test_faiss_index_with_id_map(self, sample_vectors, sample_ids):
        """Test FAISS index with ID mapping (as used in the project)."""
        dim = sample_vectors.shape[1]

        # Create base index
        base_index = faiss.IndexFlatL2(dim)

        # Wrap with IDMap (as in build_kb.py)
        index = faiss.IndexIDMap(base_index)

        # Convert IDs to int64 using hash (as in project)
        int64_ids = np.array([
            int(hashlib.sha256(id_str.encode()).hexdigest(), 16) % (2**63)
            for id_str in sample_ids
        ], dtype=np.int64)

        # Add vectors with IDs
        index.add_with_ids(sample_vectors, int64_ids)

        assert index.ntotal == len(sample_vectors)

        # Verify we can search
        query = sample_vectors[0:1]  # Search for first vector
        distances, indices = index.search(query, k=5)

        assert distances.shape == (1, 5)
        assert indices.shape == (1, 5)
        # First result should be the query itself (distance ~0)
        assert distances[0][0] < 0.001

    def test_faiss_index_search_consistency(self, sample_vectors):
        """Test that FAISS search returns consistent results."""
        dim = sample_vectors.shape[1]
        index = faiss.IndexFlatL2(dim)
        index.add(sample_vectors)

        # Search with same query multiple times
        query = sample_vectors[0:1]
        results = []
        for _ in range(5):
            distances, indices = index.search(query, k=10)
            results.append((distances.copy(), indices.copy()))

        # All results should be identical
        for i in range(1, len(results)):
            np.testing.assert_array_equal(results[0][0], results[i][0])
            np.testing.assert_array_equal(results[0][1], results[i][1])

    def test_faiss_index_serialization(self, sample_vectors, tmp_path):
        """Test FAISS index save/load (serialization)."""
        dim = sample_vectors.shape[1]
        index = faiss.IndexFlatL2(dim)
        index.add(sample_vectors)

        # Save index
        index_file = tmp_path / "test_index.faiss"
        faiss.write_index(index, str(index_file))

        assert index_file.exists()

        # Load index
        loaded_index = faiss.read_index(str(index_file))

        assert loaded_index.d == dim
        assert loaded_index.ntotal == len(sample_vectors)

        # Verify search results are identical
        query = sample_vectors[0:1]
        d1, i1 = index.search(query, k=10)
        d2, i2 = loaded_index.search(query, k=10)

        np.testing.assert_array_almost_equal(d1, d2)
        np.testing.assert_array_equal(i1, i2)

    def test_faiss_index_with_metadata(self, sample_vectors, sample_ids, tmp_path):
        """Test FAISS index with metadata (as used in project)."""
        dim = sample_vectors.shape[1]

        # Create index with ID map
        base_index = faiss.IndexFlatL2(dim)
        index = faiss.IndexIDMap(base_index)

        # Hash IDs to int64
        int64_ids = np.array([
            int(hashlib.sha256(id_str.encode()).hexdigest(), 16) % (2**63)
            for id_str in sample_ids
        ], dtype=np.int64)

        # Add vectors with IDs
        index.add_with_ids(sample_vectors, int64_ids)

        # Create metadata (as in build_kb.py)
        metadata = [
            {
                "id": sample_ids[i],
                "text": f"Sample text for case {sample_ids[i]}",
                "subcategory": f"Category {i % 5}"
            }
            for i in range(len(sample_ids))
        ]

        # Save index and metadata
        index_file = tmp_path / "test_kb_index.faiss"
        metadata_file = tmp_path / "test_kb_metadata.pkl"

        faiss.write_index(index, str(index_file))
        with open(metadata_file, 'wb') as f:
            pickle.dump(metadata, f)

        # Load and verify
        loaded_index = faiss.read_index(str(index_file))
        with open(metadata_file, 'rb') as f:
            loaded_metadata = pickle.load(f)

        assert loaded_index.ntotal == len(sample_ids)
        assert len(loaded_metadata) == len(sample_ids)

        # Verify metadata content
        assert loaded_metadata[0]["id"] == sample_ids[0]
        assert "text" in loaded_metadata[0]

    def test_faiss_empty_index_handling(self):
        """Test handling of empty FAISS index."""
        dim = 384
        index = faiss.IndexFlatL2(dim)

        assert index.ntotal == 0

        # Search in empty index should not crash
        query = np.random.random((1, dim)).astype('float32')
        distances, indices = index.search(query, k=5)

        # Should return empty results (or -1 for missing IDs)
        assert distances.shape == (1, 5)
        assert indices.shape == (1, 5)

    def test_faiss_id_mapping_consistency(self, sample_vectors, sample_ids):
        """Test that ID mapping is consistent across operations."""
        dim = sample_vectors.shape[1]
        base_index = faiss.IndexFlatL2(dim)
        index = faiss.IndexIDMap(base_index)

        # Hash IDs
        def id_to_int64(id_str):
            return int(hashlib.sha256(id_str.encode()).hexdigest(), 16) % (2**63)

        int64_ids = np.array([id_to_int64(id_str) for id_str in sample_ids], dtype=np.int64)

        # Add vectors
        index.add_with_ids(sample_vectors, int64_ids)

        # Search and verify ID mapping
        query = sample_vectors[0:1]
        distances, indices = index.search(query, k=5)

        # First result should be our query vector
        assert indices[0][0] == int64_ids[0]

        # Verify ID mapping is reversible
        # Create reverse mapping
        id_map = {id_to_int64(id_str): id_str for id_str in sample_ids}

        # Check we can retrieve original IDs
        original_id = id_map[indices[0][0]]
        assert original_id == sample_ids[0]


@pytest.mark.integration
class TestFAISSCrossPlatform:
    """Test FAISS behavior across different platforms."""

    def test_faiss_platform_detection(self):
        """Test that FAISS is available on current platform."""
        import platform

        current_platform = platform.system()
        assert current_platform in ['Windows', 'Darwin', 'Linux']

        # FAISS should be importable on all platforms
        import faiss
        assert hasattr(faiss, 'IndexFlatL2')
        assert hasattr(faiss, 'IndexIDMap')

    def test_faiss_float32_precision(self):
        """Test that FAISS handles float32 precision consistently."""
        dim = 384
        index = faiss.IndexFlatL2(dim)

        # Create vectors with specific values
        vectors = np.array([
            [1.0] * dim,
            [0.5] * dim,
            [0.0] * dim
        ], dtype='float32')

        index.add(vectors)

        # Search for exact match
        query = np.array([[1.0] * dim], dtype='float32')
        distances, indices = index.search(query, k=1)

        # Should find exact match with distance 0
        assert indices[0][0] == 0
        assert distances[0][0] < 1e-6  # Very small distance for float32

    def test_faiss_large_dataset_handling(self):
        """Test FAISS with larger dataset (memory efficiency)."""
        dim = 384
        n_vectors = 10000  # 10K vectors

        # Generate random vectors
        np.random.seed(42)
        vectors = np.random.random((n_vectors, dim)).astype('float32')
        faiss.normalize_L2(vectors)

        # Create index
        index = faiss.IndexFlatL2(dim)
        index.add(vectors)

        assert index.ntotal == n_vectors

        # Search should still be fast
        query = vectors[0:1]
        distances, indices = index.search(query, k=100)

        assert distances.shape == (1, 100)
        assert indices[0][0] == 0  # First result should be query itself

    def test_faiss_index_file_portability(self, tmp_path):
        """Test that FAISS index files are portable across saves/loads."""
        dim = 384
        n_vectors = 100

        # Create and save index
        vectors = np.random.random((n_vectors, dim)).astype('float32')
        index = faiss.IndexFlatL2(dim)
        index.add(vectors)

        index_file = tmp_path / "portable_index.faiss"
        faiss.write_index(index, str(index_file))

        # Load index multiple times - should always work
        for i in range(3):
            loaded_index = faiss.read_index(str(index_file))
            assert loaded_index.ntotal == n_vectors

            # Verify search works
            query = vectors[0:1]
            distances, indices = loaded_index.search(query, k=5)
            assert distances[0][0] < 0.001  # Self-match


@pytest.mark.integration
class TestProjectSpecificFAISS:
    """Test FAISS usage patterns specific to this project."""

    def test_kb_index_loading_pattern(self, tmp_path):
        """Test the knowledge base index loading pattern (from utils/kb_loader.py)."""
        dim = 384
        n_vectors = 100

        # Simulate build_kb.py index creation
        vectors = np.random.random((n_vectors, dim)).astype('float32')
        faiss.normalize_L2(vectors)

        base_index = faiss.IndexFlatL2(dim)
        index = faiss.IndexIDMap(base_index)

        # Generate IDs
        ids = [f"INC{40125000 + i:05d}" for i in range(n_vectors)]
        int64_ids = np.array([
            int(hashlib.sha256(id_str.encode()).hexdigest(), 16) % (2**63)
            for id_str in ids
        ], dtype=np.int64)

        index.add_with_ids(vectors, int64_ids)

        # Save (as in build_kb.py)
        index_file = tmp_path / "kb_index.faiss"
        texts_file = tmp_path / "kb_texts.pkl"

        faiss.write_index(index, str(index_file))
        with open(texts_file, 'wb') as f:
            pickle.dump([f"Text for {id_str}" for id_str in ids], f)

        # Load (as in kb_loader.py)
        loaded_index = faiss.read_index(str(index_file))
        with open(texts_file, 'rb') as f:
            loaded_texts = pickle.load(f)

        assert loaded_index.ntotal == n_vectors
        assert len(loaded_texts) == n_vectors

        # Simulate semantic search
        query = vectors[0:1]
        distances, indices = loaded_index.search(query, k=5)

        # Verify results
        assert len(distances[0]) == 5
        assert len(indices[0]) == 5
        assert distances[0][0] < 0.001  # Self-match

    def test_faiss_id_to_text_mapping(self):
        """Test the faiss_id_to_text mapping pattern (from gptChat.py)."""
        # Simulate metadata
        metadata = [
            {"id": "INC40125001", "text": "Case 1 description"},
            {"id": "INC40125002", "text": "Case 2 description"},
            {"id": "INC40125003", "text": "Case 3 description"}
        ]

        # Build ID to text mapping (as in gptChat.py)
        faiss_id_to_text = {
            int(hashlib.sha256(item["id"].encode("utf-8")).hexdigest(), 16) % (1 << 63): item["text"]
            for item in metadata if "id" in item and "text" in item
        }

        assert len(faiss_id_to_text) == 3

        # Verify we can retrieve text by FAISS ID
        test_id = "INC40125001"
        faiss_id = int(hashlib.sha256(test_id.encode("utf-8")).hexdigest(), 16) % (1 << 63)

        assert faiss_id in faiss_id_to_text
        assert faiss_id_to_text[faiss_id] == "Case 1 description"

    def test_faiss_search_with_top_k_variation(self):
        """Test FAISS search with varying top_k values (as in semantic_agent.py)."""
        dim = 384
        n_vectors = 50

        vectors = np.random.random((n_vectors, dim)).astype('float32')
        faiss.normalize_L2(vectors)

        index = faiss.IndexFlatL2(dim)
        index.add(vectors)

        query = vectors[0:1]

        # Test different top_k values
        for top_k in [3, 5, 10, 20]:
            distances, indices = index.search(query, k=min(top_k, n_vectors))

            assert len(distances[0]) == min(top_k, n_vectors)
            assert len(indices[0]) == min(top_k, n_vectors)

            # Results should be sorted by distance
            for i in range(len(distances[0]) - 1):
                assert distances[0][i] <= distances[0][i + 1]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
