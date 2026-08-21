"""
rag/vector_store.py
Vector DB Management using ChromaDB ANN Vector Similarity,
enhanced with Dynamic Document Deletion support (Member 3).
"""
import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger("NCEDC_VectorStore")


class UtilityVectorStore:
    def __init__(self, collection_name: str = "utility_regulations"):
        self.collection_name = collection_name
        self.client = chromadb.Client()
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_fn
        )
        self.documents: List[Dict[str, Any]] = []

    def add_documents(self, chunks: List[Dict[str, Any]]):
        """
        Adds text chunks with unique IDs and metadata into ChromaDB.
        """
        if not chunks:
            return

        ids = [c["id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        
        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        self.documents.extend(chunks)

    def delete_document_chunks(self, doc_id: str) -> int:
        """
        Deletes all chunks associated with a specific doc_id from ChromaDB and local memory.
        """
        initial_count = len(self.documents)
        ids_to_delete = []

        for doc in self.documents:
            m_id = doc.get("metadata", {}).get("doc_id") or doc.get("doc_id")
            if m_id == doc_id:
                ids_to_delete.append(doc["id"])

        if ids_to_delete:
            try:
                self.collection.delete(ids=ids_to_delete)
            except Exception as e:
                logger.warning(f"ChromaDB delete exception (handled): {e}")

        # Sync local document memory
        self.documents = [
            d for d in self.documents 
            if (d.get("metadata", {}).get("doc_id") or d.get("doc_id")) != doc_id
        ]
        
        deleted_count = initial_count - len(self.documents)
        logger.info(f"🗑️ Deleted {deleted_count} chunks for doc_id='{doc_id}' from ChromaDB.")
        return deleted_count

    def query_similarity(
        self, 
        query_text: str, 
        top_k: int = 3, 
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes ANN HNSW similarity search with optional metadata filtering.
        """
        results = self.collection.query(
            query_texts=[query_text],
            n_results=top_k,
            where=metadata_filter
        )
        
        formatted_results = []
        if results and results.get("documents") and len(results["documents"]) > 0:
            for i in range(len(results["documents"][0])):
                formatted_results.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                    "distance": results["distances"][0][i] if results.get("distances") else None
                })
        return formatted_results