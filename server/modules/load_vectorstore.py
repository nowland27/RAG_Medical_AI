import time
import os
from pathlib import Path
from dotenv import load_dotenv
from tqdm.auto import tqdm
from pinecone import Pinecone, ServerlessSpec
from langchain_community.document_loaders import PythonLoader, \
    PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENV="us-east-1"
PINECONE_INDEX_NAME="medicalindex"

os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

UPLOAD_DIR = "server/uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# initialize pinecone instance
pc = Pinecone(api_key=PINECONE_API_KEY)
spec = ServerlessSpec(
    cloud="aws",
    region=PINECONE_ENV
)
existing_indexes = [i["name"] for i in pc.list_indexes()]

# TODO: check dimension of the model
if PINECONE_INDEX_NAME not in existing_indexes:
    pc.create_index(
        name=PINECONE_INDEX_NAME,
        dimension=768,
        metric="dotproduct",
        spec=spec
    )
    # TODO: check for ["status"]["ready"]
    while not pc.describe_index(name=PINECONE_INDEX_NAME)["status"][
        "ready"]:
        time.sleep(1)

index = pc.Index(PINECONE_INDEX_NAME)

# load, split,embed and upsert pdf docs content

def load_vectorstore(uploaded_files):
    embed_model = GoogleGenerativeAIEmbeddings(
        model="models/embedding-001")
    file_paths = []

    # 1.upload
    for file in uploaded_files:
        save_path = Path(UPLOAD_DIR) / file.filename
        with open(save_path, "wb") as f:
            f.write(file.file.read())
        file_paths.append(str(save_path))

    # 2.split
    for file_path in file_paths:
        loader = PyPDFLoader(file_path)
        documents = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500, chunk_overlap=50
        )
        chunks = splitter.split_documents(documents)

        texts = [chunk.page_content for chunk in chunks]
        metadata= [chunk.metadata for chunk in chunks]
        ids = [f'{Path(file_path).stem}-{i}' for i in range(len(chunks))]

        # 3.Embedding
        print(f"🔍 Embedding {len(texts)} chunks...")
        embeddings = embed_model.embed_documents(texts)

        # 4. Upsert
        print("📤 Uploading to Pinecone...")
        with tqdm(total=len(embeddings), desc="Upserting to "
                                             "Pinecone") as progress:
            index.upsert(vectors=list(zip(ids, embeddings, metadata)))
            progress.update(len(embeddings))

        print(f"✅ Upload complete for {file_path}")
