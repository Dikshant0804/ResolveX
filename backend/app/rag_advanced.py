"""
Advanced RAG System with Hybrid Search
Combines:
- Dense retrieval (FAISS vector search)
- Sparse retrieval (BM25 keyword search)
- Reciprocal Rank Fusion (RRF) for hybrid ranking
"""

import os
import numpy as np
from typing import List, Dict, Tuple
import faiss
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

from app.document_processor import DocumentChunk, DocumentProcessor


class DenseRetriever:
    """FAISS-based dense vector retrieval."""

    def __init__(self, embedding_dim: int = 384):
        """
        Initialize dense retriever.
        Uses simple TF-IDF embeddings for demonstration.
        (In production: use sentence-transformers or similar)

        Args:
            embedding_dim: Dimension of embeddings
        """
        self.embedding_dim = embedding_dim
        self.vectorizer = None
        self.index = None
        self.chunks = []

    def build_index(self, chunks: List[DocumentChunk]):
        """
        Build FAISS index from document chunks.

        Args:
            chunks: List of DocumentChunk objects
        """
        self.chunks = chunks
        texts = [chunk.text for chunk in chunks]

        # Create TF-IDF embeddings (simple baseline)
        # In production: use sentence-transformers.SentenceTransformer
        self.vectorizer = TfidfVectorizer(max_features=self.embedding_dim, lowercase=True)
        embeddings = self.vectorizer.fit_transform(texts).toarray()
        embeddings = embeddings.astype(np.float32)

        # Build FAISS index
        self.index = faiss.IndexFlatL2(embeddings.shape[1])
        self.index.add(embeddings)

    def search(self, query: str, k: int = 5) -> List[Tuple[DocumentChunk, float]]:
        """
        Search using dense retrieval (vector similarity).

        Args:
            query: Query string
            k: Number of results

        Returns:
            List of (chunk, score) tuples, sorted by score
        """
        if self.index is None:
            return []

        # Vectorize query
        query_vec = self.vectorizer.transform([query]).toarray().astype(np.float32)

        # Search FAISS
        distances, indices = self.index.search(query_vec, min(k, len(self.chunks)))

        # Convert distances to similarity scores (lower distance = higher similarity)
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.chunks):
                # Normalize L2 distance to similarity score [0, 1]
                similarity = 1.0 / (1.0 + distance)
                results.append((self.chunks[idx], float(similarity)))

        return results


class SparseRetriever:
    """BM25-based sparse retrieval."""

    def __init__(self):
        """Initialize BM25 retriever."""
        self.bm25 = None
        self.chunks = []

    def build_index(self, chunks: List[DocumentChunk]):
        """
        Build BM25 index from document chunks.

        Args:
            chunks: List of DocumentChunk objects
        """
        self.chunks = chunks
        texts = [chunk.text for chunk in chunks]

        # Tokenize for BM25
        tokenized_corpus = [text.lower().split() for text in texts]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def search(self, query: str, k: int = 5) -> List[Tuple[DocumentChunk, float]]:
        """
        Search using sparse retrieval (keyword matching with BM25).

        Args:
            query: Query string
            k: Number of results

        Returns:
            List of (chunk, score) tuples, sorted by score
        """
        if self.bm25 is None:
            return []

        # Tokenize query
        query_tokens = query.lower().split()

        # Get BM25 scores
        scores = self.bm25.get_scores(query_tokens)

        # Get top-k
        top_indices = np.argsort(scores)[::-1][:k]

        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include non-zero scores
                results.append((self.chunks[idx], float(scores[idx])))

        return results


class ReciprocalRankFusion:
    """Fuses rankings from multiple retrievers using RRF."""

    @staticmethod
    def fuse(
        dense_results: List[Tuple[DocumentChunk, float]],
        sparse_results: List[Tuple[DocumentChunk, float]],
        k: int = 5
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Fuse rankings using Reciprocal Rank Fusion.

        Formula: RRF(d) = Σ 1/(k + rank(d))
        where k=60 (constant) and rank is 1-based position in ranking

        Args:
            dense_results: Results from dense retriever
            sparse_results: Results from sparse retriever
            k: Number of final results

        Returns:
            Fused results sorted by RRF score
        """
        rrf_scores = {}
        const_k = 60

        # Score dense results
        for rank, (chunk, _) in enumerate(dense_results, 1):
            chunk_id = id(chunk)  # Use object id as unique identifier
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0) + 1.0 / (const_k + rank)

        # Score sparse results
        for rank, (chunk, _) in enumerate(sparse_results, 1):
            chunk_id = id(chunk)
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0) + 1.0 / (const_k + rank)

        # Collect all unique chunks with fused scores
        chunk_map = {}
        for chunk, _ in dense_results + sparse_results:
            chunk_id = id(chunk)
            if chunk_id not in chunk_map:
                chunk_map[chunk_id] = chunk

        # Sort by RRF score
        fused_results = [
            (chunk_map[chunk_id], score)
            for chunk_id, score in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        ]

        return fused_results[:k]


class HybridRAG:
    """
    Hybrid Retrieval-Augmented Generation system combining:
    - Dense retrieval (FAISS)
    - Sparse retrieval (BM25)
    - Reciprocal Rank Fusion (RRF)
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 100):
        """
        Initialize Hybrid RAG system.

        Args:
            chunk_size: Characters per chunk
            overlap: Overlap between chunks
        """
        self.processor = DocumentProcessor(chunk_size, overlap)
        self.dense_retriever = DenseRetriever()
        self.sparse_retriever = SparseRetriever()

    def ingest_documents(self, documents: List[str]):
        """
        Ingest documents (can be PDF paths or markdown strings).

        Args:
            documents: List of file paths or text strings
        """
        all_chunks = []

        for doc in documents:
            if doc.endswith('.pdf'):
                # Process PDF
                chunks = self.processor.process_pdf(doc)
                all_chunks.extend(chunks)
            elif doc.endswith('.md') or '\n' in doc:
                # Process markdown
                source = doc if doc.endswith('.md') else 'inline'
                chunks = self.processor.chunk_markdown(doc, source)
                all_chunks.extend(chunks)

        # Build both indexes
        self.dense_retriever.build_index(all_chunks)
        self.sparse_retriever.build_index(all_chunks)

    def search(self, query: str, k: int = 5) -> List[Dict[str, any]]:
        """
        Hybrid search using RRF fusion.

        Args:
            query: Search query
            k: Number of results

        Returns:
            List of result dictionaries with chunk text and metadata
        """
        # Get results from both retrievers
        dense_results = self.dense_retriever.search(query, k=k*2)  # Over-retrieve
        sparse_results = self.sparse_retriever.search(query, k=k*2)

        # Fuse rankings
        fused_results = ReciprocalRankFusion.fuse(dense_results, sparse_results, k=k)

        # Format results
        formatted_results = []
        for chunk, score in fused_results:
            formatted_results.append({
                "text": chunk.text,
                "source": chunk.source,
                "page": chunk.page,
                "score": score,
                "metadata": chunk.metadata
            })

        return formatted_results


# Example usage
if __name__ == "__main__":
    # Initialize RAG
    rag = HybridRAG()

    # Sample documents
    docs = [
        """
        # Return Policy

        ## Electronics (14 days)
        Electronics purchased can be returned within 14 days of delivery.
        Must be in original condition with all original packaging and accessories.

        ## Clothing (30 days)
        Clothing items can be returned within 30 days of delivery.
        Tags must be intact and items must be unworn and unwashed.

        ## Books (No Returns)
        Books cannot be returned once purchased.
        """
    ]

    # Ingest documents
    rag.ingest_documents(docs)

    # Search
    query = "What is the return window for electronics?"
    results = rag.search(query, k=3)

    print(f"Query: {query}\n")
    for i, result in enumerate(results, 1):
        print(f"Result {i} (Score: {result['score']:.4f}):")
        print(f"  Source: {result['source']}")
        print(f"  Text: {result['text'][:100]}...\n")
