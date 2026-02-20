<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=80&section=header"/>

# <p align=center>Telegram Chatbot Jurídico<br> ![Badge em Desenvolvimento](http://img.shields.io/static/v1?label=STATUS&message=Finalizado%20&color=GREEN&style=for-the-badge)</p>

### 🎯 Objetivo do Projeto
O objetivo do projeto foi criar um bot de consultas jurídicas no telegram com **Python**, utilizando RAG para obter o conteúdo dos documentos de acordo com o solicitado pelo usuário, LangChain com Bedrock para construir o "cérebro" do bot e vetorização de embeddings com chroma para armazenar e acessar eficientemente os embeddings do dataset.

### 🔧 Tecnologias e Serviços Utilizados
``Python``
``EC2``
``Network Load Balancer (NBL)``
``API Gateway``
``Boto3``
``Telegram``
``Langchain``
``Chroma``
``Bedrock (Nova Pro e Titan Embed)``

---

### ➕ Dependências
- [Git](https://git-scm.com/downloads)
- Python
- Pip
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- AWS Credentials configuradas localmente para permitir o deploy

---

### 🚀 Como Fazer o Deploy

1. Certifique-se de que sua instância tem git e docker instalados e configurados:
   ```bash
   sudo yum update -y
   sudo yum install docker git -y
   sudo systemctl start docker
   sudo systemctl enable docker
   sudo usermod -a -G docker ec2-user
   ```

2. Clone o repositório e entre na pasta do projeto:
   ```bash
   git clone https://github.com/Cleisonrocha/ChatBot-Juridico.git .
   cd ChatBot Juridico
   ```

3. Abra o terminal no diretório raiz do projeto, certifique-se de estar na branch correta `grupo-1`. Se não estiver, execute:
   ```bash
   git switch grupo-1
   ```

4. Crie um .env, copie o conteúdo de .env.example nele e modifique os valores de todas as variáveis necessárias para atender a sua conta (Variáveis Aws, Token do Telegram e Url do webhook):
   ```bash
   cp .env.example .env
   ```

5. Construa a imagem docker e rode o container:
   ```bash
   docker build -t chatbot-juridico .
   docker run -d --name chatbot-container --restart always \
   -p 8000:8000 \
   -v $(pwd)/.env:/app/.env \
   chatbot-juridico
   ```

Obs: É esperado que você já tenha a conexão da API Gateway feita com sua instância e o webhook do telegram definido. Para suporte, esse é o script python que define o webhook:
```python
import requests
import os

# Substitua pelos seus valores
TELEGRAM_TOKEN = "SEU_TOKEN_SECRETO_DO_TELEGRAM_AQUI"
API_GATEWAY_URL = "https://abcdef123.execute-api.us-east-1.amazonaws.com" # A URL que você copiou

# Monta a URL final do webhook
webhook_url = f"{API_GATEWAY_URL}/chat-bot"

telegram_api_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/setWebhook?url={webhook_url}"

try:
    response = requests.get(telegram_api_url)
    response.raise_for_status()
    print("✅ Webhook configurado com sucesso!")
    print(f"URL: {webhook_url}")
except requests.exceptions.RequestException as e:
    print(f"❌ Erro ao configurar o webhook: {e}")
```
---

### 🛠️ Como Usar
**O bot está rodando sob a URL abaixo. Basta acessá-lo no telegram e começar a conversar!**
**URL do Bot:** [`@juristicGmoBot`](https://t.me/juristicGmoBot) (no Telegram)

---

### ⚙️ Etapas do Desenvolvimento

1. **FastAPI & Uvicorn**:

- O projeto é construído como uma API web usando FastAPI, um framework Python moderno e performático.

- Um endpoint (/chat-bot) é exposto para receber as atualizações (webhooks) enviadas pelo Telegram.

- O Uvicorn é utilizado como o servidor ASGI para rodar a aplicação FastAPI na instância EC2.

2. **S3 (Simple Storage Service)**:

- O bucket S3 é utilizado como o repositório central e fonte da verdade para os documentos jurídicos ``juridicos.zip`` que formam a base de conhecimento do bot.

3. **ChromaDB & LangChain**:

- O LangChain é o framework central que orquestra todo o fluxo de RAG (Retrieval-Augmented Generation).

- O ChromaDB é utilizado como o banco de dados vetorial para armazenar os embeddings dos documentos e realizar as buscas por similaridade semântica de forma eficiente e persistente no disco da instância.

4. **Bedrock (Amazon Nova Pro & Titan Embeddings)**:

- O modelo de embeddings Amazon Titan (amazon.titan-embed-text-v1) é usado para converter os textos em vetores numéricos.

- A LLM Amazon Nova Pro (amazon.nova-pro-v1:0) é utilizada para analisar o contexto recuperado pelo RAG e gerar a resposta final para o utilizador.

- Um prompt robusto e detalhado foi desenvolvido para guiar o modelo, definindo sua persona, fluxo de raciocínio, regras de formatação e o escopo do seu conhecimento. 

5. **Telegram API & ``python-telegram-bot``**:

- A interface final do chatbot para o usuário é o Telegram.

- Utilizamos a biblioteca python-telegram-bot para interagir com a API do Telegram de forma robusta e assíncrona.

- A comunicação é feita via webhooks, onde o Telegram envia as mensagens do usuário para a nossa API Gateway, e a nossa aplicação usa o bot.send_message para enviar as respostas de volta.

6. **Docker**:

- A aplicação Python (FastAPI) é containerizada com Docker para garantir consistência entre os ambientes de desenvolvimento e produção.

- O Dockerfile prepara um ambiente limpo com todas as dependências, e a instância EC2 é configurada automaticamente pelo user_data do Terraform para construir e rodar o contêiner.

---

## 🚧 Dificuldades Conhecidas

1. **Engenharia de Prompt da LLM**:

- A natureza não-determinística da IA exigiu um refinamento iterativo e significativo do prompt. Foi necessário ensinar explicitamente o modelo a:
  - Lidar com saudações e conversas casuais sem tentar usar o contexto do RAG.

  - Apresentar seu próprio escopo de conhecimento ao ser questionado.

  - Seguir regras estritas de formatação HTML para o Telegram.

  - Ignorar o contexto recuperado quando ele não é relevante para a pergunta do usuário.

2. **Lógica de Ingestão de Dados**:

- As abordagens iniciais eram ineficientes, processando todos os documentos a cada inicialização, ou continham bugs que indexavam apenas uma fração dos dados.

- A solução final implementou uma verificação por hash do ficheiro .zip, garantindo que a pipeline de ingestão (que é cara e demorada) só seja executada quando o dataset é efetivamente alterado, tornando a inicialização da aplicação quase instantânea.

3. **Complexidade da Arquitetura de Nuvem e Deploy**:

- A tentativa inicial de expor a EC2 diretamente encontrou a limitação das portas permitidas pela API do Telegram.

- Isto levou à implementação de uma arquitetura de nuvem profissional e robusta, mas complexa: API Gateway -> Network Load Balancer (NLB) -> EC2. A depuração da comunicação entre estes três componentes (erros 503 Service Unavailable, health checks, etc.) foi um desafio significativo.

4. **Gestão de Dependências e Bugs de Bibliotecas**:

- O ecossistema LangChain está em rápida evolução. Enfrentámos DeprecationWarnings e bugs (como o de telemetria do ChromaDB) que exigiram atualizações de pacotes e a refatoração do código para usar os padrões mais modernos das bibliotecas, como o RunnableWithMessageHistory para a gestão de memória.
  
---

### 🏗️ Arquitetura da API
![post-v1-tts](./assets/sprints_7-8.jpg)

---

### 📂 Estrutura do Projeto
```
ChatBot Juridico/
├── assets
│   └── sprints_7-8.jpg
├── dataset
│   └── juridicos.zip
├── Dockerfile
├── main.py
├── README.md
├── requirements.txt
└── src
    ├── chain_handler.py
    ├── chatbot.py
    ├── ingest.py
    ├── memory.py
    └── utils
        ├── aws_clients.py
        └── logger.py
```

---

### 🎓 Programa de Bolsas Compass UOL / AWS
<em><b>Este projeto foi desenvolvido durante o Programa de Bolsas Compass e corresponde ao último trabalho técnico realizado em equipe. A versão aqui publicada foi refeita individualmente pelo autor para aprofundamento no uso de RAG, LangChain, AWS Bedrock e infraestrutura em nuvem.</b></em>
