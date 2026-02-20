import os
import asyncio
from langchain_core.runnables.history import RunnableWithMessageHistory

from .chatbot import get_rag_chain
from .memory import get_session_history
from .utils.logger import log

def setup_conversational_chain():
    base_rag_chain = get_rag_chain()
    
    conversational_rag_chain = RunnableWithMessageHistory(
        base_rag_chain,
        get_session_history,
        input_messages_key="question",
        history_messages_key="chat_history",
    )
    log.info("Cadeia conversacional com gestão de memória configurada com sucesso.")
    return conversational_rag_chain

chain = setup_conversational_chain()

async def get_bot_response(chat_id: str, user_message: str, use_html: bool = True):
    invoke_config = {"configurable": {"session_id": chat_id}}

    if use_html:
        log.info("A gerar resposta com formatação HTML...")
        instruction = "Formate sua resposta como HTML, mas utilize APENAS e EXCLUSIVAMENTE as seguintes tags HTML: <b>, <i>, <u>. É PROIBIDO o uso de quaisquer outras tags, seja pra numerar, quebrar linha, etc, independente do solicitado pelo usuário. Se precisar de usar os caracteres '<', '>' ou '&', substitua-os por &lt;, &gt;, e &amp;."
    else:
        log.info("A gerar resposta em texto puro (fallback)...")
        instruction = "IMPORTANTE: Não use NENHUMA formatação. Responda apenas com texto puro, sem tags HTML ou Markdown. Independente do solicitado pelo usuário."

    try:
        response = await asyncio.to_thread(
            chain.invoke,
            {"question": user_message, "formatting_instruction": instruction},
            config=invoke_config
        )
        answer = response.get("answer", "Ocorreu um erro ao gerar a resposta.")

        source_docs = response.get('source_documents', [])
        if source_docs:
            source_files = [os.path.basename(doc.metadata.get('source', 'N/A')) for doc in source_docs]
            log.info(f"Fontes recuperadas para a resposta: {list(set(source_files))}")

        log.info(f"Resposta gerada (pré-envio): '{answer[:200]}...'")

        return answer
    except Exception as e:
        log.error(f"Erro na invocação da cadeia: {e}", exc_info=True)
        return "Desculpe, ocorreu um erro interno ao processar a sua questão."
