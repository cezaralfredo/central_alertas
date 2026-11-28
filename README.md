# QOS Tec — NOC Inteligente com Agentes de IA & MCP para Postos de Combustíveis

Plataforma de monitoramento proativo, triagem automática em **3 camadas** (`[PISTA / CAMPO]`, `[REDE LOCAL]`, `[NUVEM / EXTERNO]`) e suporte remoto assistido com **aprovação humana (Human-in-the-loop)** voltada para representantes técnicos de sistemas de gestão de postos (ecossistema **IMEX / Xpert / MetaPosto**, concentradores **Companytec / Horustech**, consoles **Veeder-Root** e rotinas fiscais **SEFAZ-CE**).

---

## Estrutura do Monorepo

- `central-api/` — Backend **FastAPI + SQLModel (SQLite)**, **LLM Router multi-provedor** (OpenRouter, NVIDIA NIM, OpenCode, Gemini, OpenAI e Custom), **Orquestrador de Agentes de IA** (NOC, Fiscal SEFAZ-CE e Despacho) e **Bot do Telegram** com botões inline de aprovação.
- `edge-agent/` — Agente leve Windows em Python com coletores modulares (Rede/Socket TCP, Serviços Windows com *whitelist*, Saúde/Certificado A1, Sanitizador LGPD de logs), **Modo Simulador** (`--simulate`) e **Servidor MCP oficial (`FastMCP`)**.
- `dashboard/` — Painel Web NOC Multi-Posto em **Next.js + React + TypeScript + Tailwind CSS** com semáforo por camada, fila de aprovações, simulador de incidentes e painel de configuração/teste de LLMs.

---

## Como Executar Localmente (Desenvolvimento & Testes)

### 1. Configurar variáveis de ambiente
Copie `.env.example` para `.env` na raiz do projeto (opcional: funciona imediatamente com dados de demonstração e motor determinístico de contingência mesmo antes de inserir chaves de API de LLM ou Telegram):
```powershell
Copy-Item .env.example .env
```

### 2. Iniciar a Central API (`central-api/`)
```powershell
cd central-api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
A API estará em `http://localhost:8000` (Swagger em `http://localhost:8000/docs`) já populada com postos piloto de Fortaleza - CE para demonstração.

### 3. Iniciar o Dashboard Web (`dashboard/`)
Em outro terminal:
```powershell
cd dashboard
npm install
npm run dev
```
Acesse `http://localhost:3000`.

### 4. Rodar o Edge Agent em Modo Simulador (`edge-agent/`)
Em outro terminal:
```powershell
cd edge-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item config.example.yaml config.yaml
python -m agent.runner --config config.yaml --simulate
```

### 5. Executar Servidor MCP Local (`edge-agent/`)
Para conectar clientes compatíveis com **Model Context Protocol (MCP)**:
```powershell
cd edge-agent
.\.venv\Scripts\python.exe -m agent.mcp_server --config config.yaml --simulate
```

---

## Provedores de IA Suportados (`LLMRouter`)
Configuráveis via `.env` ou diretamente na tela **Configurações de IA (`/settings/llm`)** do Dashboard:
- **OpenRouter** (`https://openrouter.ai/api/v1`)
- **NVIDIA NIM** (`https://integrate.api.nvidia.com/v1`)
- **OpenCode** (`https://opencode.ai/zen/v1` ou endpoint customizado)
- **Google Gemini** (`https://generativelanguage.googleapis.com/v1beta/openai/`)
- **OpenAI** (`https://api.openai.com/v1`)
- **Custom OpenAI-Compatible** (Ollama, Groq, LM Studio, vLLM, etc.)
- **Fallback Determinístico Integrado:** caso nenhuma chave de LLM esteja ativa ou a internet oscile, o motor de regras especialista executa a *Regra dos 3 Testes* sem interromper os alertas.

---

## Princípios de Segurança
1. **Zero Intrusão no ERP:** O agente local nunca lê nem altera tabelas do banco de dados do sistema do posto (IMEX/Xpert/MetaPosto), preços de bombas ou comandos de pista.
2. **Whitelist + Aprovação Humana:** Nenhum serviço Windows é reiniciado sem estar explicitamente listado em `allowed_restart_services` no posto **e** sem aprovação auditada do representante.
3. **Máscara LGPD Automática:** CPFs, chaves privadas, tokens e senhas em logs fiscais são mascarados antes de saírem do posto.
