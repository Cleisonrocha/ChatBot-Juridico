import boto3
import os
from langchain_aws import ChatBedrockConverse, BedrockEmbeddings

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID_LLM = os.environ.get("BEDROCK_MODEL_ID_LLM", "amazon.nova-pro-v1:0")
BEDROCK_MODEL_ID_EMBEDDING = os.environ.get("BEDROCK_MODEL_ID_EMBEDDING", "amazon.titan-embed-text-v2:0")

_boto3_session = None
_bedrock_llm = None
_bedrock_embeddings = None

def get_boto3_session():
    global _boto3_session
    if _boto3_session is None:
        _boto3_session = boto3.Session(region_name=AWS_REGION)
    return _boto3_session

def get_s3_client():
    session = get_boto3_session()
    return session.client("s3")

def get_bedrock_runtime_client():
    session = get_boto3_session()
    return session.client("bedrock-runtime", region_name=AWS_REGION)

def get_bedrock_llm():
    global _bedrock_llm
    if _bedrock_llm is None:
        client = get_bedrock_runtime_client()
        _bedrock_llm = ChatBedrockConverse(
            model_id=BEDROCK_MODEL_ID_LLM,
            client=client,
            temperature=0.7
        )
    return _bedrock_llm

def get_bedrock_embeddings():
    global _bedrock_embeddings
    if _bedrock_embeddings is None:
        client = get_bedrock_runtime_client()
        _bedrock_embeddings = BedrockEmbeddings(
            model_id=BEDROCK_MODEL_ID_EMBEDDING,
            client=client
        )
    return _bedrock_embeddings
