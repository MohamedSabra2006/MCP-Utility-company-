"""
rag/pipeline.py
Main Gateway unifying Vector Store, Hybrid Search, Agentic Multi-hop, Self-RAG,
and Dynamic Admin Ingestion/Deletion (Member 3).
"""
import logging
from typing import List, Dict, Any, Optional
from .documents import DocumentChunker, SEED_REGULATIONS
from .vector_store import UtilityVectorStore
from .hybrid_search import HybridSearchEngine
from .agentic_rag import AgenticRAGRouter
from .self_rag import SelfRAGVerifier

logger = logging.getLogger("NCEDC_RAGPipeline")


class RAGPipeline:
    def __init__(self):
        logger.info("⚡ Initializing NCEDC Legal RAG Engine...")
        
        self.chunker = DocumentChunker()
        self.all_chunks: List[Dict[str, Any]] = []
        self.registered_docs: Dict[str, Dict[str, Any]] = {}

        # 1. Chunk initial seed regulations
        for doc in SEED_REGULATIONS:
            doc_id = doc.get("doc_id", "DOC_DEFAULT")
            self.registered_docs[doc_id] = doc
            chunks = self.chunker.create_chunks(
                text=doc["text"], 
                metadata=doc.get("metadata", {}), 
                doc_id=doc_id
            )
            self.all_chunks.extend(chunks)

        # 2. Add to Vector Store
        self.vector_store = UtilityVectorStore()
        self.vector_store.add_documents(self.all_chunks)

        # 3. Instantiate search engines & verifiers
        self.hybrid_engine = HybridSearchEngine(self.vector_store, self.all_chunks)
        self.verifier = SelfRAGVerifier()
        self.agentic_router = AgenticRAGRouter(self.hybrid_engine, self.verifier)
        
        logger.info(f"✅ RAG Engine online with {len(self.all_chunks)} indexed policy chunks across {len(self.registered_docs)} documents.")

    def _rebuild_indices(self):
        """Re-initializes search structures whenever documents are added or removed dynamically."""
        self.hybrid_engine = HybridSearchEngine(self.vector_store, self.all_chunks)
        self.agentic_router = AgenticRAGRouter(self.hybrid_engine, self.verifier)

    # =========================================================
    # DYNAMIC ADMIN DOCUMENT MANAGEMENT (Member 3)
    # =========================================================
    def add_document(self, doc_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Dynamically ingests and indexes a new document into the live vector store."""
        if metadata is None:
            metadata = {}
        metadata["doc_id"] = doc_id

        # Chunk the new document
        new_chunks = self.chunker.create_chunks(text=text, metadata=metadata, doc_id=doc_id)
        
        # Add to vector store and in-memory list
        self.vector_store.add_documents(new_chunks)
        self.all_chunks.extend(new_chunks)
        self.registered_docs[doc_id] = {"doc_id": doc_id, "text": text, "metadata": metadata}
        
        # Re-index search engine
        self._rebuild_indices()
        logger.info(f"📥 Successfully ingested document '{doc_id}' ({len(new_chunks)} chunks). Total active chunks: {len(self.all_chunks)}")
        
        return {
            "status": "success",
            "doc_id": doc_id,
            "chunks_added": len(new_chunks),
            "total_active_chunks": len(self.all_chunks)
        }

    def delete_document(self, doc_id: str) -> Dict[str, Any]:
        """Dynamically deletes a document and its chunks from the live vector store."""
        if doc_id not in self.registered_docs and not any((c.get("doc_id") == doc_id or c.get("metadata", {}).get("doc_id") == doc_id) for c in self.all_chunks):
            return {"status": "not_found", "message": f"Document '{doc_id}' does not exist in knowledge base."}

        # Remove from vector store
        if hasattr(self.vector_store, "delete_document_chunks"):
            self.vector_store.delete_document_chunks(doc_id)
        
        # Remove from in-memory chunks
        self.all_chunks = [
            c for c in self.all_chunks 
            if c.get("doc_id") != doc_id and c.get("metadata", {}).get("doc_id") != doc_id
        ]
        self.registered_docs.pop(doc_id, None)

        # Re-index search engine
        self._rebuild_indices()
        logger.info(f"🗑️ Deleted document '{doc_id}'. Remaining active chunks: {len(self.all_chunks)}")
        
        return {
            "status": "success",
            "doc_id": doc_id,
            "remaining_chunks": len(self.all_chunks)
        }

    def list_documents(self) -> List[Dict[str, Any]]:
        """Returns all documents currently active in the knowledge base."""
        return [
            {
                "doc_id": k,
                "metadata": v.get("metadata", {}),
                "preview": v.get("text", "")[:120] + "..."
            }
            for k, v in self.registered_docs.items()
        ]

    # =========================================================
    # QUERY ENGINE
    # =========================================================
    def query_policy(
        self, 
        query: str, 
        mode: str = "hybrid", 
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Unified Query Method. Modes available: 'naive', 'hybrid', 'agentic'"""
        if mode == "agentic":
            return self.agentic_router.multi_hop_retrieval(query, metadata_filter=metadata_filter)
        
        elif mode == "hybrid":
            results = self.hybrid_engine.search(query, top_k=3, metadata_filter=metadata_filter)
            is_relevant = self.verifier.verify_retrieval(query, results)
            return {
                "query": query,
                "mode": "hybrid",
                "retrieved_chunks": results,
                "is_relevant": is_relevant,
                "synthesized_context": "\n---\n".join([c["text"] for c in results])
            }
        
        else:  # Naive Vector
            results = self.vector_store.query_similarity(query, top_k=3, metadata_filter=metadata_filter)
            return {
                "query": query,
                "mode": "naive",
                "retrieved_chunks": results,
                "synthesized_context": "\n---\n".join([c["text"] for c in results])
            }