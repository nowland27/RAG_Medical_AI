from fastapi import APIRouter, UploadFile, File
from typing import List
from server.modules.load_vectorstore import load_vectorstore
from fastapi.responses import JSONResponse
from server.logger import logger

router = APIRouter()

@router.post("/upload_pdfs/")
async def upload_pdfs(files: List[UploadFile] = File(...)):
    try:
        logger.info("Received uploaded files")
        load_vectorstore(files)
        logger.info("Document added to vector store")
        return {"message": "Files processed and vectorstore updated"}
    except Exception as ex:
        logger.exception(f"Error during PDF upload")
        return JSONResponse(
            status_code=500,
            content={"error": str(ex)}
        )
