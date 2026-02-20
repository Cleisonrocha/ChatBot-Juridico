import requests
import os
import json
from dotenv import load_dotenv

# Carrega a variável do arquivo .env que está na mesma pasta
load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    print("Erro: Variável de ambiente TELEGRAM_BOT_TOKEN não encontrada!")
else:
    url = f"https://api.telegram.org/bot{TOKEN}/getWebhookInfo"
    response = requests.get(url)
    print("--- Informações do Webhook ---")
    # Imprime a resposta de forma bonita
    print(json.dumps(response.json(), indent=2))
    print("----------------------------")
