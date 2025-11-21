"""
ShopEase RAG Engine for Django Integration
"""

import os
from typing import List, Dict, Any
from pathlib import Path

from langchain_community.retrievers import BM25Retriever
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import JSONLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate


class ShopEaseRAG:
    """RAG System for ShopEase Support"""
    
    _instance = None  # Singleton pattern
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        # Get paths
        self.base_dir = Path(__file__).resolve().parent.parent
        self.kb_path = Path(os.getenv('KNOWLEDGE_BASE_PATH', 'knowledge_base/knowledge_base.json'))
        
        # Get API key from environment
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        if not self.groq_api_key:
            raise ValueError("GROQ_API_KEY not found in environment")
        
        print("🚀 Initializing ShopEase RAG...")
        
        # Initialize components
        self._init_embeddings()
        self._load_documents()
        self._build_retrievers()
        self._init_llm()
        self._create_prompt()
        
        self._initialized = True
        print(f"✅ RAG Ready! {len(self.documents)} documents loaded")
    
    def _init_embeddings(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    def _load_documents(self):
        import json
        
        with open(self.kb_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.documents = []
        doc_id = 1
        
        for kb_entry in data.get('Shopease_Knowledge_Base', []):
            section = kb_entry.get('section', 'Unknown')
            
            for category_entry in kb_entry.get('categories', []):
                category = category_entry.get('category', 'Unknown')
                
                for qa in category_entry.get('qa_pairs', []):
                    question = qa.get('question', 'N/A')
                    answer = qa.get('answer', 'N/A')
                    
                    enriched_content = f"""Section: {section}
    Category: {category}

    Question: {question}

    Answer: {answer}"""
                    
                    doc = Document(
                        page_content=enriched_content,
                        metadata={
                            'doc_id': doc_id,
                            'section': section,
                            'category': category,
                            'question': question,
                            'answer': answer
                        }
                    )
                    self.documents.append(doc)
                    doc_id += 1
    
    def _build_retrievers(self):
        self.bm25_retriever = BM25Retriever.from_documents(self.documents)
        self.bm25_retriever.k = 5
        
        self.faiss_store = FAISS.from_documents(
            documents=self.documents,
            embedding=self.embeddings
        )
        self.faiss_retriever = self.faiss_store.as_retriever(
            search_kwargs={"k": 5}
        )
    
    def _init_llm(self):
        self.llm = ChatGroq(
            api_key=self.groq_api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.1,
            max_tokens=600
        )
    
    def _create_prompt(self):
        template = """You are a helpful Shopease customer support assistant.

INSTRUCTIONS:

1. First classify the user's QUESTION into one of the following:

   a) BRAND-SPECIFIC  
      Questions about Shopease policies, features, payment methods, delivery process,
      returns, refunds, or anything that depends on Shopease data.

   b) PRODUCT-SPECIFIC  
      Questions about a particular product's price, stock, specifications, variations,
      delivery availability, compatibility, or similar product-level details.

   c) GENERAL E-COMMERCE  
      Common industry practices, general explanations (e.g., what is UPI, what is EMI),
      general shopping guidance, generic support tips.

2. If the QUESTION is BRAND-SPECIFIC or PRODUCT-SPECIFIC:
      • Answer ONLY using the provided CONTEXT.
      • If the CONTEXT does not have the required information, respond:
        "I don't have enough information about that. Please contact support@shopease.com or call 1800-123-4567, or visit www.shopease.com."

3. If the QUESTION is GENERAL E-COMMERCE:
      • You may use general domain knowledge.
      • Do NOT invent Shopease-specific or product-specific details.

4. Be concise, helpful, and friendly.

CONTEXT:
{context}

QUESTION: {question}

HELPFUL ANSWER:"""

        
        self.prompt = PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
    
    def hybrid_search(self, query: str, k: int = 3) -> List[Document]:
        bm25_docs = self.bm25_retriever.invoke(query)
        faiss_docs = self.faiss_retriever.invoke(query)
        
        seen = set()
        merged = []
        
        for doc in bm25_docs + faiss_docs:
            doc_id = doc.metadata.get('doc_id')
            if doc_id not in seen:
                seen.add(doc_id)
                merged.append(doc)
        
        return merged[:k]
    
    def _is_shopease_related(self, question: str) -> bool:
        prompt = f"""Is this question about Shopease e-commerce or online shopping?

Shopease topics: orders, delivery, payments, returns, refunds, accounts, products, Prime, rewards.

Question: "{question}"

Answer ONLY: YES or NO"""
        
        try:
            response = self.llm.invoke(prompt)
            return "YES" in response.content.upper()
        except:
            return True
    
    def query(self, question: str) -> Dict[str, Any]:
        """Main query method for API"""
        
        # Check relevance
        if not self._is_shopease_related(question):
            return {
                'success': False,
                'question': question,
                'answer': f"""I apologize, but I can only answer questions about Shopease's services and policies.

Your question seems to be about: "{question}"

I can help you with:
• Orders & tracking
• Payments & refunds
• Returns & exchanges
• Account management
• Shopease Prime membership

Try asking something like:
- "How do I track my order?"
- "What payment methods do you accept?"
- "What is your return policy?"

For other questions, contact support@shopease.com or call 1800-123-4567.""",
                'sources': [],
                'confidence': 'none',
                'reason': 'out_of_scope'
            }
        
        # Retrieve documents
        try:
            retrieved_docs = self.hybrid_search(question, k=3)
        except Exception as e:
            return {
                'success': False,
                'question': question,
                'answer': "Technical error occurred. Please try again later.",
                'sources': [],
                'confidence': 'error',
                'error': str(e)
            }
        
        if not retrieved_docs:
            return {
                'success': False,
                'question': question,
                'answer': "I don't have enough information to answer that. Contact support@shopease.com",
                'sources': [],
                'confidence': 'low'
            }
        
        # Generate answer
        context = "\n\n---\n\n".join([doc.page_content for doc in retrieved_docs])
        
        try:
            formatted_prompt = self.prompt.format(context=context, question=question)
            response = self.llm.invoke(formatted_prompt)
            answer = response.content.strip()
        except Exception as e:
            return {
                'success': False,
                'question': question,
                'answer': "Error generating answer. Please try again.",
                'sources': [],
                'confidence': 'error',
                'error': str(e)
            }
        
        # Calculate confidence
        confidence = "high" if len(retrieved_docs) >= 3 else "medium" if len(retrieved_docs) >= 2 else "low"
        
        # Prepare sources
        sources = [{
            'section': doc.metadata.get('section'),
            'category': doc.metadata.get('category'),
            'question': doc.metadata.get('question'),
            'answer_preview': doc.metadata.get('answer', '')[:150] + "..."
        } for doc in retrieved_docs]
        
        return {
            'success': True,
            'question': question,
            'answer': answer,
            'sources': sources,
            'confidence': confidence
        }


# Global instance
_rag_instance = None

def get_rag_engine():
    """Get singleton RAG instance"""
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = ShopEaseRAG()
    return _rag_instance