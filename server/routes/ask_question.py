from dotenv import load_dotenv
from fastapi import APIRouter, Form
from fastapi.responses import JSONResponse
from langchain_core.callbacks import CallbackManagerForRetrieverRun

from server.modules.llm import get_llm_chain
from server.modules.query_handlers import query_chain
from server.logger import logger

from langchain_core.documents import Document
from langchain.schema import BaseRetriever
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import Pinecone
from pydantic import Field
from typing import List, Optional
import os
from pathlib import Path
from dotenv import load_dotenv

#
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME") or "medicalindex"


router = APIRouter()


@router.post("/ask/")
async def ask_question(question: str = Form(...)):
    try:
        logger.info(f"User query: {question}")

        # embed model + pinecone setup
        pc = Pinecone(api_key=PINECONE_API_KEY)
        index = pc.Index(PINECONE_INDEX_NAME)
        embed_model=GoogleGenerativeAIEmbeddings(
            model="models/embedding-001")
        embedded_query = embed_model.embed_query(question)
        res = index.query(vector=embedded_query, top_k=3,
                          include_metadata=True)

        docs = [
            Document(
                page_content=match["metadata"].get("text", ""),
                metadata = match["metadata"]
            ) for match in res["matches"]
        ]

        class SimpleRetriever(BaseRetriever):
            tags: Optional[List[str]] = Field(default_factory=list)
            metadata: Optional[dict] = Field(default_factory=dict)

            def __init__(self, documents: List[Document]):
                super().__init__()
                self._docs = documents

            def _get_relevant_documents(
                self,
                query: str,
                *,
                run_manager: CallbackManagerForRetrieverRun)\
                -> list[Document]:
                return self._docs

        retriever = SimpleRetriever(docs)
        chain = get_llm_chain(retriever)
        result = query_chain(chain, question)

        logger.info("query successful")
        return result

    except Exception as ex:
        logger.exception("Error processing question")
        return JSONResponse(status_code=500,
                            content={"error": str(ex)})
