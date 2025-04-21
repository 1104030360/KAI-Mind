import numpy as np
import pytest

from utils import vector_utils


def test_text_to_embedding_returns_vector():
    vec = vector_utils.text_to_embedding("network outage")
    assert isinstance(vec, np.ndarray)
    assert vec.ndim == 1


def test_batch_encode_preserves_order():
    texts = ["alpha", "beta", "gamma"]
    vectors = vector_utils.batch_encode(texts, batch_size=2)
    assert len(vectors) == len(texts)
    # 第一筆向量和 text_to_embedding 結果一致
    np.testing.assert_allclose(vectors[0], vector_utils.text_to_embedding("alpha"))


def test_cosine_similarity_simple_case():
    vec_a = [1, 0, 0]
    vec_b = [0.5, 0, 0]
    assert vector_utils.cosine_similarity(vec_a, vec_b) == pytest.approx(1.0)
