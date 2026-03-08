from fastapi import APIRouter, HTTPException
from app.models.schemas import (
    QueryRequest,
    QueryResponse,
    DocumentInput,
    IngestResponse,
    RetrievedDocument,
    HealthResponse,
)
from app.services import llm_service, vector_service
from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/query", response_model=QueryResponse)
async def query_documents(req: QueryRequest):
    """RAG endpoint: retrieve docs + generate answer."""
    # 1. Search vector DB
    results = vector_service.search_documents(req.question, top_k=req.top_k)

    if not results:
        raise HTTPException(status_code=404, detail="No relevant documents found")

    # 2. Build context from retrieved chunks
    context = "\n\n---\n\n".join(r["content"] for r in results)

    # 3. Generate answer with LLM
    llm_result = await llm_service.generate_answer(req.question, context)

    return QueryResponse(
        answer=llm_result["answer"],
        sources=[
            RetrievedDocument(
                content=r["content"],
                score=r["score"],
                metadata=r["metadata"],
            )
            for r in results
        ],
        model=llm_result["model"],
        tokens_used=llm_result.get("tokens_used"),
    )


@router.post("/ingest", response_model=IngestResponse)
async def ingest_document(doc: DocumentInput):
    """Ingest a document into the vector database."""
    try:
        doc_id, num_chunks = vector_service.ingest_document(
            doc.content, doc.metadata
        )
        return IngestResponse(
            document_id=doc_id,
            chunks=num_chunks,
            message=f"Document ingested successfully into {num_chunks} chunks",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check."""
    llm_ok = await llm_service.check_llm_health()
    vdb_ok = vector_service.check_vectordb_health()

    status = "healthy" if (llm_ok and vdb_ok) else "degraded"
    return HealthResponse(
        status=status,
        llm="ok" if llm_ok else "unreachable",
        vectordb="ok" if vdb_ok else "unreachable",
        version=settings.app_version,
    )
