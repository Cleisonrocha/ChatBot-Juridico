import os
import uvicorn
import telegram
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from dotenv import load_dotenv
from telegram.error import BadRequest

load_dotenv()

from src.ingest import run_ingestion_pipeline, S3_BUCKET_NAME
from src.chain_handler import get_bot_response
from src.utils.logger import log

chat_histories = {}
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("A variável de ambiente TELEGRAM_BOT_TOKEN é obrigatória.")
bot = telegram.Bot(token=TELEGRAM_BOT_TOKEN)

@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("==========================================")
    log.info("=     A iniciar o Servidor do ChatBot      =")
    log.info("==========================================")
    run_ingestion_pipeline()
    yield
    log.info("--- Servidor do ChatBot finalizado. ---")

app = FastAPI(lifespan=lifespan)

@app.post("/{stage_name}/webhook")
async def telegram_webhook(stage_name: str, req: Request):
    try:
        data = await req.json()

        message_data = data.get("message", {})
        chat_id = message_data.get("chat", {}).get("id")
        user_info = message_data.get("from", {})
        user_display_name = (f"{user_info.get('first_name', '')} {user_info.get('last_name', '')}").strip() or user_info.get('username')
        user_message = message_data.get("text", "")

        if not all ([chat_id, user_message]):
            log.warning(f"Webhook recebido com dados incompletos: {data}")
            return {"status": "ok, message ignored"}
        log.info(f"Mensagem recebida do chat {chat_id} pelo usuário '{user_display_name}': '{user_message}'")
        
        await bot.send_chat_action(chat_id=chat_id, action=telegram.constants.ChatAction.TYPING)

        answer_html = await get_bot_response(chat_id, user_message, use_html=True)

        try:
            await bot.send_message(chat_id=chat_id, text=answer_html, parse_mode='HTML')
            log.info(f"Resposta enviada para o chat {chat_id} com formatação 'HTML'")

        except BadRequest as e:
            log.warning(f"Falha ao enviar HTML ({e}). A acionar fallback para texto puro.")

            answer_plain = await get_bot_response(chat_id, user_message, use_html=False)

            await bot.send_message(chat_id=chat_id, text=answer_plain)
            log.info(f"Resposta em texto simples enviada para o chat {chat_id} como fallback.")

    except Exception as e:
        log.error(f"Erro fatal ao processar o webhook: {e}", exc_info=True)
        return HTTPException(status_code=500, detail="Erro interno ao processar a mensagem.")

    return {"status": "ok"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "s3_bucket": S3_BUCKET_NAME}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
