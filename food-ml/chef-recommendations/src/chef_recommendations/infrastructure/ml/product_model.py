from hashlib import sha256
from threading import RLock

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from chef_recommendations.domain.models import ProductCandidate


class ProductContentModel:
    """Incrementally refreshed sparse TF-IDF index over the live local product catalogue."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._fingerprint: str | None = None
        self._products: list[ProductCandidate] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None

    @staticmethod
    def _text(product: ProductCandidate) -> str:
        return " ".join(
            (product.product_name, product.product_type, product.chef_speciality)
        )

    def fit_if_changed(
        self,
        products: list[ProductCandidate],
        revision: int | None = None,
    ) -> bool:
        if revision is None:
            fingerprint_input = "\n".join(
                f"{item.product_id}|{self._text(item)}" for item in products
            )
            fingerprint = sha256(fingerprint_input.encode("utf-8")).hexdigest()
        else:
            fingerprint = f"catalogue-revision:{revision}"
        with self._lock:
            if fingerprint == self._fingerprint:
                return False
            vectorizer = TfidfVectorizer(
                max_features=50_000,
                ngram_range=(1, 2),
                min_df=1,
                sublinear_tf=True,
                stop_words="english",
                dtype=np.float32,
            )
            documents = [self._text(item) or "catalogue item" for item in products]
            matrix = vectorizer.fit_transform(documents or ["empty catalogue"]).tocsr()
            self._products = list(products)
            self._vectorizer = vectorizer
            self._matrix = matrix
            self._fingerprint = fingerprint
            return True

    def similarities(self, chef_speciality: str) -> list[float]:
        with self._lock:
            if self._vectorizer is None or self._matrix is None:
                return [0.0] * len(self._products)
            query = self._vectorizer.transform([chef_speciality or ""])
            return cosine_similarity(query, self._matrix).ravel().astype(float).tolist()
