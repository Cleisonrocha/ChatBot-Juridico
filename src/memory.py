from langchain_core.chat_history import InMemoryChatMessageHistory

_chat_histories = {}

def get_session_history(session_id: str) -> InMemoryChatMessageHistory:
    """
    Cria ou obtém um histórico de chat em memória para uma sessão específica.
    Esta função é a fonte da verdade para os históricos de chat.
    """
    if session_id not in _chat_histories:
        _chat_histories[session_id] = InMemoryChatMessageHistory()
    return _chat_histories[session_id]

