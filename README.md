# Agente Gerador de Testes Pytest (DIO) - Python + Azure OpenAI

Projeto para o desafio da DIO: um agente que, a partir de um arquivo Python, gera automaticamente testes unitários (pytest). A implementação pode usar LangChain + Azure OpenAI ou a API OpenAI diretamente.

## Funcionalidades
- Recebe um arquivo `.py` e gera `test_<module>.py` com `import pytest` e funções `test_*`.
- Exemplo com 2 funções: `add` e `divide`.
- Suporte opcional a LangChain (se instalado). Fallback para `openai` puro.
- Fallback local simples caso a chamada ao LLM falhe.

## Como usar (local)
1. Clone o repositório
```bash
git clone <SEU-REPO>
cd <SEU-REPO>

2. Crie e ative um ambiente virtual

python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# ou Windows (cmd)
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate


3. Instale dependências

pip install -r requirements.txt


4. Configure variáveis de ambiente

Copie .env.example para .env e preencha:

AZURE_OPENAI_ENDPOINT=https://<seu-resource>.openai.azure.com/
AZURE_OPENAI_KEY=<sua_chave>
AZURE_OPENAI_DEPLOYMENT=<seu-deployment>


5 Gerar testes (CLI)

python main.py generate --source examples.py --out .


Isso criará test_examples.py na pasta atual.

6. Rodar os testes com pytest

pytest -q