# ⛽ Guia Visual Completo — Como Funciona a Central de Alertas QOS Tec
### *Manual Passo a Passo para Iniciantes (Sem "Tecniquês")*

> [!NOTE]
> **Para quem é este guia?**
> Para qualquer pessoa — mesmo sem experiência em informática ou programação — entender em poucos minutos **o que a plataforma faz**, **como um posto de combustível funciona por dentro**, **quem resolve cada problema** e **como usar o sistema do zero até o monitoramento 24 horas**.

---

## 🧭 1. O que é esta Plataforma em 1 Frase?

Imagine ter um **vigilante eletrônico 24 horas por dia** olhando silenciosamente para todos os postos de combustível que você atende.

* Sem a plataforma: o caixa trava, forma fila na pista, o frentista liga desesperado, você pega trânsito até o posto — e chegando lá descobre que era só um **cabo de rede solto** ou a **internet que caiu**.
* **Com a plataforma QOS Tec:** em poucos segundos o sistema detecta a falha, uma **Inteligência Artificial (IA)** testa onde o problema está, diz **de quem é a responsabilidade** (sua, do TI do posto, do técnico de bombas, do contador ou da operadora) e permite **resolver à distância com 1 clique no celular** (ou mandar a mensagem já pronta para quem precisa resolver no local).

---

## 🏗️ 2. Entendendo o Posto em 3 Camadas Simples

Todo posto de combustível moderno funciona como uma **linha de montagem com 3 etapas** (chamamos de **3 Camadas**). Se qualquer uma delas quebrar, a venda para.

![Mapa Visual das 3 Camadas do Posto de Combustível](./images/camadas_posto_qos.jpg)

| Camada | Onde fica? | O que tem lá? | Analogia do dia a dia |
| :--- | :--- | :--- | :--- |
| ⛽ **Camada 1 — Pista / Campo** | Lá fora, perto das bombas e tanques | Bombas de combustível, leitor de cartão do frentista (RFID), **Concentrador** (caixinha que conversa com as bombas) e medidor de tanques (**ATG**) | É o **"chão de fábrica"**: onde o combustível realmente sai da bomba |
| 🖥️ **Camada 2 — Rede Local** | Dentro do escritório e da loja/caixa | Computador Servidor, Caixa (PDV), Wi-Fi da pista (maquininhas Smart POS), Pinpad (TEF), Impressora de cupom e cabos de rede | É a **"estrada interna"**: leva o abastecimento da pista até o caixa |
| ☁️ **Camada 3 — Nuvem & Fiscal** | Na Internet (fora do posto) | Link de internet, sistema na nuvem (**IMEX WEB**), **SEFAZ-CE** (Nota Fiscal NFC-e), Certificado Digital A1 e apps de fidelidade | É a **"ligação com o mundo"**: autoriza a nota fiscal e salva tudo na nuvem |

---

## 🤝 3. A Regra de Ouro: De Quem é a Culpa Quando Para?

Um dos maiores problemas no dia a dia de postos é **todo mundo achar que qualquer erro é culpa do sistema**. A plataforma separa automaticamente cada problema em **5 caixinhas claras**:

| Ícone | Responsável | Exemplos de Problemas | Resolve à distância? |
| :---: | :--- | :--- | :---: |
| 🛠️ | **Representante (Seu Escopo)** | Programa integrador travou, serviço do TEF/SiTef parou, fila de notas presas, atualizar Certificado A1 | ✅ **Sim (100% Remoto)** |
| 🔌 | **TI do Posto (Infraestrutura)** | Cabo de rede oxidado (maresia), Wi-Fi da pista sem sinal, roteador trocou IP, Windows travou, falta de energia / nobreak | ⚠️ **Geralmente Presencial** |
| 🔧 | **Técnico de Bombas / Tanques** | Bomba travada no modo manual, cabo da pista rompido, bomba lacrada pelo INMETRO, alarme físico de água no tanque | ❌ **Somente Presencial** |
| 🧾 | **Contador do Posto** | SEFAZ-CE rejeitou a nota fiscal por erro de imposto (NCM, CFOP ou tributação monofásica do combustível) | ✅ **Orientação Remota** |
| 🌐 | **Operadora de Internet / Cartão** | Fibra óptica rompida na rua ou sistema da maquininha fora do ar nacionalmente | ❌ **Aguardar Operadora** |

---

## ⚡ 4. Como o Alerta Inteligente Funciona (4 Passos)

![Fluxo do Alerta Inteligente com Aprovação Humana](./images/fluxo_alerta_ia.jpg)

```mermaid
sequenceDiagram
    participant Posto as ⛽ Vigilante no Posto
    participant Central as ☁️ Central QOS Tec
    participant IA as 🤖 Agente de IA
    participant Voce as 📱 Você (Celular / Painel)

    Posto->>Central: Avisa: "Serviço Integrador parou, mas o Concentrador responde!"
    Central->>IA: Pede diagnóstico + máscara de privacidade (LGPD)
    IA->>Central: Diagnóstico pronto: Camada 2 • Seu Escopo • Pode reiniciar com segurança
    Central->>Voce: Mostra alerta com botão "✅ Autorizar e Executar"
    Voce->>Central: Clica em "✅ Autorizar"
    Central->>Posto: Envia ordem segura (somente serviços permitidos)
    Posto->>Voce: "✅ Serviço reiniciado e caixa voltou ao normal!"
```

---

## 📊 5. O Impacto na Prática (Gráfico Visual)

```mermaid
xychart-beta
    title "Origem Típica de Chamados em Postos de Combustível (%)"
    x-axis ["Sistema (Remoto)", "TI do Posto (Rede/PC)", "Fiscal / Contador", "Bombas / Tanques", "Operadora Link"]
    y-axis "Participação (%)" 0 --> 50
    bar [35, 32, 15, 10, 8]
```

---

## 🚀 6. Passo a Passo Prático: Como Usar o Sistema Hoje

Acesse o painel pelo navegador no computador ou celular: **https://alerta.anauedesign.com.br**

```mermaid
flowchart LR
    P1["1. Cadastrar Posto (/stations)"] --> P2["2. Baixar Cracha (config.yaml)"]
    P2 --> P3["3. Instalar Vigilante (PC do Posto)"]
    P3 --> P4["4. Ligar IA / LLMs (/settings/llm)"]
    P4 --> P5["5. Operar e Gerar SLA (/incidents e /sla)"]
```

1. **Cadastrar Posto (`/stations`):** clique em **+ Cadastrar Novo Posto / Cliente**, informe os dados, IPs locais e se possui TI próprio.
2. **Baixar `config.yaml`:** clique em **Agente YAML** para baixar a configuração já com a chave exclusiva do posto.
3. **Instalar no PC do Posto:** salve o `config.yaml` dentro da pasta `edge-agent` e rode `python -m agent.runner --config config.yaml`.
4. **Conectar IA (`/settings/llm`):** cole sua API Key (OpenRouter, NVIDIA NIM, OpenCode, Gemini ou OpenAI) e clique em **Testar Conexão** (ou use o Motor Especialista gratuito).
5. **Operar no Dia a Dia:** acompanhe o semáforo em `/`, aprove ações e copie mensagens em `/incidents`, consulte manuais em `/knowledge`, teste cenários em `/simulator` e gere o PDF de SLA em `/sla`.

---

## 📖 7. Mini Dicionário "Sem Tecniquês"

| Palavra Técnica | Tradução Simples |
| :--- | :--- |
| **Concentrador** | Caixinha eletrônica (ex.: Horustech/Companytec) que liga as bombas de combustível ao computador do caixa. |
| **ATG (Veeder-Root)** | Painel eletrônico que mede quantos litros existem dentro dos tanques subterrâneos e avisa se houver água ou vazamento. |
| **PDV / TEF / SiTef** | **PDV** é o programa do caixa; **TEF / SiTef** é o sistema que manda o valor da compra direto para a maquininha de cartão sem o operador digitar. |
| **Edge Agent** | Programinha leve ("vigilante") que fica rodando no computador do posto só checando se tudo está ligado e enviando o sinal para a nuvem. |
| **MCP (Model Context Protocol)** | Padrão moderno que permite que a Inteligência Artificial faça perguntas técnicas seguras ao computador do posto seguindo regras rígidas. |
| **Whitelist (Lista Branca)** | Lista fechada de segurança: só o que está escrito nela pode ser reiniciado pela plataforma. Todo o resto é bloqueado. |
| **RAG (Base de Conhecimento)** | A "estante de manuais" que a IA lê antes de responder sua dúvida, para nunca inventar respostas. |
| **SLA** | Relatório de qualidade que mostra em porcentagem quanto tempo o posto ficou funcionando sem parar no mês. |
