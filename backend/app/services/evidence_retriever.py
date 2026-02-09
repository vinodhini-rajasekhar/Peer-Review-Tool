from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
import faiss


class EvidenceRetriever:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.indices = {}  # Store FAISS indices per manuscript
    
    def build_index(self, manuscript_id: str, chunks: List[Dict]):
        """Build a FAISS index for evidence retrieval"""
        if not chunks:
            return
        
        # Extract text from chunks
        texts = [chunk.get("content", chunk.get("text", "")) for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings.astype('float32'))
        
        # Store index and metadata
        self.indices[manuscript_id] = {
            "index": index,
            "chunks": chunks,
            "embeddings": embeddings
        }
    
    def retrieve_evidence(self, manuscript_id: str, query: str, top_k: int = 5) -> List[Dict]:
        """Retrieve relevant chunks for a query"""
        if manuscript_id not in self.indices:
            return []
        
        index_data = self.indices[manuscript_id]
        
        # Encode query
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        
        # Search
        distances, indices = index_data["index"].search(
            query_embedding.astype('float32'), 
            top_k
        )
        
        # Return relevant chunks with metadata
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(index_data["chunks"]):
                chunk = index_data["chunks"][idx]
                results.append({
                    "chunk": chunk,
                    "relevance_score": float(1 / (1 + distance)),  # Convert distance to similarity
                    "chunk_id": chunk.get("chunk_id"),
                    "section": chunk.get("section")
                })
        
        return results
    
    def get_chunk_by_id(self, manuscript_id: str, chunk_id: str) -> Optional[Dict]:
        """Get a specific chunk by ID"""
        if manuscript_id not in self.indices:
            return None
        
        chunks = self.indices[manuscript_id]["chunks"]
        for chunk in chunks:
            if chunk.get("chunk_id") == chunk_id:
                return chunk
        
        return None
