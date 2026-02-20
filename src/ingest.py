import os
import zipfile
import shutil
import tempfile
import hashlib 

from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_chroma import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter

from .utils.aws_clients import get_s3_client, get_bedrock_embeddings
from .utils.logger import log

S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")
DATASET_ZIP_PATH = "./dataset/juridicos.zip"
CHROMA_PERSIST_DIR = "./chroma_db_persistent"
HASH_FILE_PATH = "./.last_processed_zip_hash"

def _calculate_file_hash(filepath):
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def _sync_and_create_vector_store():
    with tempfile.TemporaryDirectory() as temp_unzip_dir:
        log.info(f"Descompactando '{DATASET_ZIP_PATH}' para diretório temporário '{temp_unzip_dir}'...")
        with zipfile.ZipFile(DATASET_ZIP_PATH, 'r') as zip_ref:
            zip_ref.extractall(temp_unzip_dir)
        
        log.info("Iniciando sincronização com o S3...")
        s3_client = get_s3_client()
        log.info(f"Limpando o bucket S3 '{S3_BUCKET_NAME}' antes da sincronização...")
        response = s3_client.list_objects_v2(Bucket=S3_BUCKET_NAME)
        for obj in response.get('Contents', []):
            s3_client.delete_object(Bucket=S3_BUCKET_NAME, Key=obj['Key'])
            
        for root, _, files in os.walk(temp_unzip_dir):
            for filename in files:
                local_path = os.path.join(root, filename)
                relative_path = os.path.relpath(local_path, temp_unzip_dir).replace('\\', '/')
                log.info(f"Enviando '{relative_path}' para o S3...")
                s3_client.upload_file(local_path, S3_BUCKET_NAME, relative_path)
        log.info("Sincronização com S3 concluída.")

    log.info("Recriando o vector store a partir dos arquivos no S3...")
    if os.path.exists(CHROMA_PERSIST_DIR):
        shutil.rmtree(CHROMA_PERSIST_DIR)

    with tempfile.TemporaryDirectory() as temp_download_dir:
        log.info(f"Baixando arquivos do S3 para diretório temporário...")
        response = s3_client.list_objects_v2(Bucket=S3_BUCKET_NAME)
        pdf_keys = [obj['Key'] for obj in response.get('Contents', []) if obj['Key'].lower().endswith('.pdf')]

        if not pdf_keys:
            log.warning("Nenhum documento PDF encontrado no S3 para indexar.")
            return

        for key in pdf_keys:
            local_dest_path = os.path.join(temp_download_dir, key)
            os.makedirs(os.path.dirname(local_dest_path), exist_ok=True)
            s3_client.download_file(S3_BUCKET_NAME, key, local_dest_path)

        loader = PyPDFDirectoryLoader(temp_download_dir)
        documents = loader.load()
    
    if not documents:
        log.error("O loader não conseguiu carregar nenhum documento.")
        return

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    docs_split = text_splitter.split_documents(documents)
    
    embeddings = get_bedrock_embeddings()
    Chroma.from_documents(
        documents=docs_split,
        embedding=embeddings,
        persist_directory=CHROMA_PERSIST_DIR
    )
    log.info(f"Vector store recriado com sucesso em '{CHROMA_PERSIST_DIR}'.")

def run_ingestion_pipeline():
    log.info("--- Verificando necessidade da Pipeline de Ingestão de Dados ---")
    
    if not os.path.exists(DATASET_ZIP_PATH):
        log.warning(f"Arquivo de dataset '{DATASET_ZIP_PATH}' não encontrado.")
        if not os.path.exists(CHROMA_PERSIST_DIR):
            log.error("Nenhum dataset e nenhuma base de vetores existente. A aplicação pode não funcionar.")
        else:
            log.info("Usando base de vetores existente.")
        return

    current_hash = _calculate_file_hash(DATASET_ZIP_PATH)
    
    last_hash = ""
    if os.path.exists(HASH_FILE_PATH):
        with open(HASH_FILE_PATH, 'r') as f:
            last_hash = f.read().strip()
            
    if current_hash == last_hash and os.path.exists(CHROMA_PERSIST_DIR):
        log.info("Sistema já está atualizado. Nenhuma ação de ingestão necessária.")
        return

    log.info("Nova versão do dataset detectada ou base de vetores ausente. Iniciando pipeline completa...")
    try:
        _sync_and_create_vector_store()
        with open(HASH_FILE_PATH, 'w') as f:
            f.write(current_hash)
        log.info(f"Novo hash do dataset '{current_hash}' salvo com sucesso.")
    except Exception as e:
        log.critical(f"Falha crítica durante a pipeline de ingestão: {e}", exc_info=True)

    log.info("--- Pipeline de Ingestão Finalizado ---")
