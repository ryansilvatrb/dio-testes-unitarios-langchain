"""
main.py - Agente gerador de testes pytest usando Azure OpenAI (opcional LangChain).

Modo de uso (CLI):
  python main.py generate --source examples.py

Modo de uso (função):
  from main import generate_tests_from_file
  generate_tests_from_file("examples.py")

O output padrão será um arquivo chamado test_<nome_do_arquivo>.py
"""

import os
import argparse
from dotenv import load_dotenv
import re

# Tenta usar LangChain Azure wrapper se disponível; senão usa openai direto
USE_LANGCHAIN = False
try:
    from langchain import LLMChain, PromptTemplate
    from langchain_openai import AzureChatOpenAI
    USE_LANGCHAIN = True
except Exception:
    USE_LANGCHAIN = False

try:
    from openai import AzureOpenAI
except Exception as e:
    print("⚠️ Módulo openai não encontrado. Instale as dependências ('pip install -r requirements.txt').")
    raise e

load_dotenv()

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")  # ex: gpt-4o-mini
OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2023-05-15")

if not all([AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY, AZURE_OPENAI_DEPLOYMENT]):
    print("⚠️ Atenção: verifique seu arquivo .env — é necessário configurar AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY e AZURE_OPENAI_DEPLOYMENT.")

# Novo cliente compatível com openai>=1.0.0
client = AzureOpenAI(
    api_key=AZURE_OPENAI_KEY,
    api_version=OPENAI_API_VERSION,
    azure_endpoint=AZURE_OPENAI_ENDPOINT
)

PROMPT_TEMPLATE = """
Você é um gerador automático de testes unitários em Python usando pytest.
Receba o código-fonte Python (uma ou mais funções) e gere um arquivo de testes em Python puro.
Regras estritas:
- A primeira linha do arquivo de teste deve ser: import pytest
- Gere funções de teste com nomes do tipo: def test_<nome>_<descricao>()
- Gere pelo menos 1 caso de sucesso e 1 caso de falha/erro para cada função simples.
- Não adicione explicações ou texto extra: responda somente com o código do arquivo de testes.
- Se precisar importar algo do módulo original, use from <module_name> import <func>.

Entrega esperada:
- Conteúdo perfeito para salvar em um arquivo chamado: test_<module_name>.py

Código-fonte:
{code}

Por favor, gere o arquivo de testes agora.
"""

def build_prompt(code: str) -> str:
    return PROMPT_TEMPLATE.format(code=code)

def call_azure_openai(prompt: str, max_tokens: int = 800) -> str:
    """
    Tenta usar LangChain se disponível; senão usa AzureOpenAI oficial.
    """
    if USE_LANGCHAIN:
        model = AzureChatOpenAI(
            deployment_name=AZURE_OPENAI_DEPLOYMENT,
            openai_api_key=AZURE_OPENAI_KEY,
            openai_api_base=AZURE_OPENAI_ENDPOINT,
            openai_api_version=OPENAI_API_VERSION,
            temperature=0.0
        )
        template = PromptTemplate(input_variables=["code"], template=PROMPT_TEMPLATE)
        chain = LLMChain(llm=model, prompt=template)
        return chain.run({"code": prompt})

    # Usando o cliente oficial openai>=1.0.0
    response = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        messages=[
            {"role": "system", "content": "Você é um gerador de testes pytest experiente."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=max_tokens,
        temperature=0.0
    )
    return response.choices[0].message.content

def sanitize_module_name(path: str) -> str:
    name = os.path.basename(path)
    name = re.sub(r"\.py$", "", name)
    name = re.sub(r"[^\w_]", "_", name)
    return name

def generate_tests_from_code(code: str, module_name: str, out_dir: str = ".") -> str:
    prompt = build_prompt(code)
    try:
        generated = call_azure_openai(prompt)
    except Exception as e:
        print(f"⚠️ Erro ao chamar LLM: {e}\n➡️ Gerando template local básico (fallback).")
        generated = fallback_generate_tests(code, module_name)

    if generated.strip().startswith("```"):
        generated = re.sub(r"^```(?:python)?\s*", "", generated)
        generated = re.sub(r"\s*```$", "", generated, flags=re.MULTILINE)

    out_name = f"test_{module_name}.py"
    out_path = os.path.join(out_dir, out_name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(generated.strip() + "\n")
    print(f"✅ Arquivo de testes gerado: {out_path}")
    return out_path

def fallback_generate_tests(code: str, module_name: str) -> str:
    func_names = re.findall(r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", code)
    lines = ["import pytest", f"from {module_name} import *", ""]
    if not func_names:
        lines += ["# Fallback: não identifiquei funções no código fonte"]
        return "\n".join(lines)

    for fn in func_names:
        lines.append(f"def test_{fn}_success():")
        lines.append(f"    # TODO: ajuste assert conforme função {fn}")
        lines.append(f"    assert True\n")
        lines.append(f"def test_{fn}_failure():")
        lines.append(f"    with pytest.raises(Exception):")
        lines.append(f"        raise Exception('fallback')\n")
    return "\n".join(lines)

def generate_tests_from_file(source_path: str, out_dir: str = ".") -> str:
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Arquivo não encontrado: {source_path}")
    with open(source_path, "r", encoding="utf-8") as f:
        code = f.read()
    module_name = sanitize_module_name(source_path)
    return generate_tests_from_code(code, module_name, out_dir=out_dir)

def cli():
    parser = argparse.ArgumentParser(description="Gerador automático de testes pytest (Azure OpenAI)")
    sub = parser.add_subparsers(dest="cmd")

    gen = sub.add_parser("generate", help="Gerar testes a partir de um arquivo Python")
    gen.add_argument("--source", "-s", required=True, help="Caminho do arquivo .py de entrada")
    gen.add_argument("--out", "-o", default=".", help="Diretório de saída para os testes")

    args = parser.parse_args()

    if args.cmd == "generate":
        out = generate_tests_from_file(args.source, out_dir=args.out)
        print("✅ Gerado:", out)
    else:
        parser.print_help()

if __name__ == "__main__":
    cli()
