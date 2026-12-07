# Roteiro Falado de Pitch (8 Minutos) & Guia de Q&A (10 Minutos)
**Case AI Builder · iFood genAI — Ponte Delivery → Salão (iFood Comer Fora)**

> **Estrutura Oficial da Banca (20 min totais):**
> `0:00–2:00` Apresentação pessoal (fora deste roteiro) → **`0:00–8:00` Case + Demo ao Vivo (este documento)** → `8:00–18:00` Q&A de 10 minutos com a banca.
>
> **Links de Apoio:**
> - Apresentação 16:9: `/docs/pitch-ifood-genai.html` (ou `docs/APRESENTACAO_CASE_IFOOD_GENAI_2027.html`) — atalho `F` para Tela Cheia, `N` para Notas, botão **Exportar PDF 16:9**.
> - Aplicação ao vivo: `https://ifood-comer-fora-2027.web.app` (`/interno`, `/diagnostico`, `/parceiro`).

---

## Mapa de Tempo (8 Minutos Cravados)

| Bloco | Tempo | Duração | Slides / Ambiente | Objetivo Central |
| :--- | :---: | :---: | :--- | :--- |
| **1. Capa & Tese Estratégica** | `0:00 – 0:55` | 55s | Slides 1 e 2 | Desconstruir os "75% só-delivery" e definir para quem resolvemos e métricas |
| **2. Base Sintética & Maps/CNPJ** | `0:55 – 1:35` | 40s | Slide 3 | Mostrar realismo (`SEED=2027`, Cloud SQL) e arquitetura em 2 Tempos |
| **3. ML & Anti-Viés PU** | `1:35 – 2:20` | 45s | Slide 4 | Explicar `HistGradientBoosting`, remoção de `tipo_operacao` e 142 lojas 1ª Leva |
| **4. Arquitetura IA & Fluxo** | `2:20 – 3:10` | 50s | Slides 5 e 6 | 3 ambientes + Bagzinho multimodal (`gemini-3-flash-preview`) + RAG 70/30 + Zero Chute |
| **5. Processo (Prompts, APIs, Riscos)** | `3:10 – 4:30` | 1m20s | Slides 7, 8 e 9 | Cumprir os 3 pilares obrigatórios da banca com exemplos reais do código |
| **6. Demo Ao Vivo (3 Ambientes)** | `4:30 – 7:30` | 3m00s | Slide 10 + App Real | Provar o sistema funcionando ponta a ponta no Postgres + Vertex AI |
| **7. Fechamento Executivo** | `7:30 – 8:00` | 30s | Slide 10 | Conectar as 2 alavancas à meta de `2,5M → 5M` de usuários até 2028 |

---

## Script Falado Minuto a Minuto

### 0:00 – 0:55 · Slides 1 e 2 — Capa, Leitura Crítica & O Verdadeiro Gargalo
* **[Slide 1 — Capa]** *"Boa [tarde/noite], pessoal. Eu construí a **Ponte Delivery → Salão** para escalar o **iFood Comer Fora** de 2,5 milhões para 5 milhões de usuários até 2028. E o ponto mais importante logo de saída: o que vocês vão ver aqui não é um protótipo estático — é uma aplicação rodando ponta a ponta em Cloud Run, Firebase Hosting, Cloud SQL PostgreSQL 16 e Vertex AI."*
* **[Avança para Slide 2]** *"Quando olhamos o briefing, os números chamam atenção: 65 milhões de usuários, 400 mil restaurantes, **75% operando só no delivery** e apenas **20% dos adeptos divulgando no salão**. A tentação óbvia seria montar um disparo em massa para esses 75%."*
* *"Mas a leitura crítica mostra que **75% não é uma massa homogênea nacional**. Esse universo tem três fraturas estruturais:*
  1. *O rollout do Comer Fora é **por praça** — prospectar cidade sem cobertura gera frustração;*
  2. *Uma fatia relevante é de **dark kitchens** sem salão físico, mesmo com faturamento alto no delivery;*
  3. *E mesmo quem tem salão pode **canibalizar o pico noturno entre 19h e 21h30**, atrasando o delivery e derrubando a nota da loja.*
* *Por isso, resolvemos para **dois públicos**: o **Time de Expansão do iFood** (priorização cirúrgica com explicabilidade) e o **Dono do Restaurante** (validação sem fricção e ocupação de horários ociosos sem ferir o SLA). E medimos sucesso com zero dark kitchen na 1ª leva, preservação do SLA no pico e adoção de QR Code + Giftback no salão."*

---

### 0:55 – 1:35 · Slide 3 — Base 100% Sintética & Maps/CNPJ em 2 Tempos
* **[Avança para Slide 3]** *"Em total conformidade com o case, todos os dados são **100% sintéticos** com `SEED=2027` persistidos em um **Cloud SQL PostgreSQL 16** dedicado em São Paulo (`southamerica-east1`). Modelamos **2.500 restaurantes em 12 praças** (5 ativas, 3 em expansão, 2 planejadas, 2 indisponíveis), **553 adeptos**, **604 dark kitchens** — incluindo lojas campeãs de pedidos no app para estressar o filtro — e **468 não adeptos com sobrecarga acima de 82%** no pico."*
* *"Aqui entra uma decisão de engenharia chave: **por que Google Maps e CNPJ operam em 2 tempos?** Na escala de 400 mil parceiros, consultar Google Places pago todo dia para o Brasil inteiro custa caro; por outro lado, dado batch envelhece. Então no **Tempo 1 (Batch)** os sinais históricos entram na feature store do ML — onde fotos de salão no Maps foi a feature #1. E no **Tempo 2 (Just-in-Time)**, segundos antes do disparo no WhatsApp, `services/enrichment.py` revalida o ponto e re-executa o score em tempo real."*

---

### 1:35 – 2:20 · Slide 4 — Machine Learning (`scikit-learn`) & Remoção do Viés PU
* **[Avança para Slide 4]** *"No Google Colab, treinamos um `HistGradientBoostingClassifier` com 5-Fold Stratified CV sobre os 553 adeptos, atingindo **ROC-AUC de 0.9138**. Mas a métrica sozinha engana sem engenharia de features. Tivemos quatro cuidados críticos:*
  * *Primeiro, removemos qualquer **leakage pós-adesão** (`divulga_no_salao`, `usa_reserva_fila`, `usa_giftback_crm`).*
  * *Segundo, tiramos variáveis geográficas de `X` para o modelo estimar potencial intrínseco até em praças planejadas.*
  * *Terceiro — e esse foi o maior aprendizado técnico — descobrimos que a coluna `tipo_operacao` criava um **viés de seleção Positive-Unlabeled (PU)**: como os adeptos já estavam marcados como `salao_e_delivery`, o modelo penalizava lojas `so_delivery_com_espaco` que são exatamente o nosso público-alvo. Ao removê-la, destravamos esses salões ocultos.*
  * *Quarto, aplicamos **restrições monotônicas (`monotonic_cst`)**, garantindo explicabilidade marginal coerente e calibrando **142 lojas na 1ª Leva (score médio 78,45)** contra **1,33 nas dark kitchens** e **6,49 em salões sobrecarregados** — com **zero violações** nos asserts de auditoria."*

---

### 2:20 – 3:10 · Slides 5 e 6 — Solução Ponta a Ponta & GenAI Onde Faz Sentido
* **[Avança para Slide 5]** *"Essa inteligência alimenta **3 ambientes integrados** no mesmo banco Postgres: **(1)** o Console Corporativo (`/interno`) para o time de Expansão; **(2)** o Diagnóstico Pré-Conta via WhatsApp com o **Bagzinho** (`/diagnostico`); e **(3)** o Portal do Parceiro (`/parceiro`) pós-aprovação."*
* **[Avança para Slide 6]** *"E aqui está nossa filosofia de IA: **GenAI onde faz sentido, cálculo determinístico onde exige exatidão**. O Bagzinho roda na **Vertex AI (`gemini-3-flash-preview` + `text-embedding-005`)**, aceitando **texto, áudio do dono e foto do salão ou do QR Code**. Ele consulta um **RAG Híbrido — 70% vetorial denso + 30% TF-IDF lexical — sobre 12 políticas oficiais (`POL-01` a `POL-12`)**."*
* *"Mas toda conta de receita incremental, cota de 10% a 75%, trava de 19h–21h30 e bloqueio de dark kitchen vem da camada determinística (`services/eligibility.py`). É a regra de **Zero Chute**: a LLM traduz com empatia, nunca inventa número."*

---

### 3:10 – 4:30 · Slides 7, 8 e 9 — Processo de Construção (Prompts, APIs e Riscos)
* **[Avança para Slide 7 — Prompts]** *"Sobre o processo de construção — começando pelos **Prompts**: estruturamos o `BAGZINHO_SYSTEM_PROMPT` em **6 pilares** (Identidade, Hard Rules, Raciocínio Multimodal, Tools/Zero Chute, JSON Estrito e Guardrails LGPD). Durante os testes, evoluímos o prompt em três pontos reais: saímos de um formato mecânico `'1/5 — 2/5'` para conversa natural que responde dúvidas pelo RAG antes de retomar a coleta; adicionamos uma regra explícita citando que sobrecarga e ticket vêm **do histórico no iFood Delivery** pedindo confirmação atual; e blindamos a entrada com delimitadores XML `<UNTRUSTED_PARTNER_MESSAGE>` mais **3 exemplos Few-Shot**."*
* **[Avança para Slide 8 — APIs e Arquitetura]** *"Em **APIs e Arquitetura**: escolhemos **Firebase Hosting** na borda para CDN rápida da SPA; **Cloud Run** em São Paulo (`southamerica-east1`) servindo FastAPI + build estático com scale-to-zero; **Cloud SQL PostgreSQL 16** via Unix Socket privado pela robustez ACID e `JSONB`; **Vertex AI** autenticado via ADC sem segredos no código; e adaptadores desacoplados para WhatsApp Cloud API, Google Places e Receita."*
* **[Avança para Slide 9 — Riscos e Mitigações]** *"E nos **Riscos e Mitigações**, todas as proteções já estão codificadas: trava de pico acima de 82%, remoção de viés PU para dark kitchens, regra de Zero Chute contra alucinação matemática, defesa anti-prompt-injection em **3 camadas** com escalonamento *Human-in-the-Loop* para `crm_leads`, e **fallback determinístico + TF-IDF** garantindo 100% de uptime mesmo se a API de IA oscilar."*

---

### 4:30 – 7:30 · Slide 10 + Demonstração Ao Vivo (3 Minutos)
* **[Avança para Slide 10 e alterna para a aba da Aplicação ao Vivo]** *"Agora vamos ver isso funcionando ao vivo em 3 minutos pelos 3 ambientes."*
* **[Minuto 1 — `/interno` (4:30–5:30)]:**
  * *"Aqui no Console Corporativo, filtramos direto a **1ª Leva** — 142 lojas qualificadas — e abrimos o `PartnerDrawer` de um restaurante."*
  * *"Vemos os fatores explicativos do ML (fotos no Maps, capacidade, baixa sobrecarga). Vou simular a revalidação **Just-in-Time de Maps + CNPJ** trocando para sinal de dark kitchen ao vivo: reparem como o score cai e a trava determinística bloqueia o disparo instantaneamente. Voltando ao perfil elegível, disparamos o convite WhatsApp HSM."*
* **[Minuto 2 — `/diagnostico` (5:30–6:45)]:**
  * *"O restaurante clica no link e cai no **Bagzinho Multimodal**. Vou enviar uma pergunta misturada com resposta composta: 'Como funciona o Giftback? Aqui temos 12 mesas de 4 lugares, fachada certinha, mas à noite bomba muito, então trava o pico e coloca 25%'."*
  * *"Observem que ele responde a dúvida citando a política oficial do RAG (`POL-04` / `POL-02`), extrai todas as variáveis de uma vez sem repetir pergunta, calcula a projeção no motor determinístico e também aceita áudio ou foto do salão."*
* **[Minuto 3 — `/parceiro` (6:45–7:30)]:**
  * *"Aprovado, o dono entra no **Portal do Parceiro**. Aqui ele ajusta o slider de capacidade no **Simulador Anti-Canibalização** vendo a trava de **19h–21h30** protegendo seu delivery, acompanha o **Playbook em 4 Fases** gerado por IA + RAG com checklist salvo no Cloud SQL, e já sai com o **Display QR Code de Mesa + Giftback** pronto para imprimir e atacar os 80% que hoje não divulgam no salão."*

---

### 7:30 – 8:00 · Slide 10 — Fechamento Executivo
* **[Volta para Slide 10]** *"Em resumo, dobramos a base de **2,5M para 5M de usuários até 2028** atacando as duas alavancas certas com disciplina operacional: destravar apenas os só-delivery com salão real e capacidade segura, e converter o fluxo presencial dos parceiros via QR Code e Giftback — tudo rodando hoje em produção sobre Cloud SQL, Cloud Run e Vertex AI. Obrigado, estou à disposição para as perguntas da banca!"*

---

## Tabela de Q&A — As 6 Perguntas Mais Difíceis da Banca (10 Minutos)

| # | Pergunta Típica da Banca | Resposta Executiva + Prova Técnica no Projeto |
| :--- | :--- | :--- |
| **1** | **"Como vocês lidaram com o viés PU (*Positive-Unlabeled*)? Os não adeptos que vocês pontuam alto não podem ser apenas parecidos no delivery, mas sem intenção real de salão?"** | Excelente ponto. Em PU learning, os "não adeptos" misturam negativos reais (*dark kitchens*) e positivos ocultos (*só-delivery com salão*). Na primeira iteração, `tipo_operacao` causou **viés de seleção severo** porque quase todo adepto era `salao_e_delivery`, afundando o score de `so_delivery_com_espaco`. Removemos `tipo_operacao` de `X` (e proxies pós-adesão), mantendo sinais físicos independentes do status contratual (`maps_fotos_salao_detectadas`, `capacidade_lugares`, `maps_total_avaliacoes`, `tipo_ponto_comercial`). Como próximo passo em produção real, validamos o *lift* com **experimento A/B controlado por praça** (grupo tratado recebe convite do Bagzinho; grupo controle segue fluxo padrão) para calibrar propensão de conversão real e não só similaridade física. |
| **2** | **"Por que toda essa arquitetura (ML + Motor Determinístico + RAG) em vez de resolver com um único chatbot LLM bem promptado?"** | Porque um LLM puro falha em três requisitos críticos de negócio no iFood: **(1) Priorização em massa**: LLM não ranqueia 400 mil lojas com explicabilidade tabular auditável e custo baixo — quem faz isso em milissegundos é o `HistGradientBoostingClassifier` com `monotonic_cst`; **(2) Zero alucinação numérica**: em receita, cota de mesas e risco de SLA, erro de 15% gera churn do parceiro; por isso `services/eligibility.py` é 100% determinístico ("Zero Chute"); **(3) Governança de políticas**: com o RAG híbrido (`70%` vetorial + `30%` TF-IDF sobre `POL-01..POL-12`), qualquer mudança comercial atualiza o documento normativo sem precisar reescrever código ou re-treinar modelo. |
| **3** | **"Quanto custaria rodar Google Places, CNPJ e Gemini Flash na escala real de 400 mil restaurantes do iFood?"** | É exatamente por isso que desenhamos a **arquitetura em 2 Tempos**: **(1)** Não chamamos Google Places diariamente para 400 mil lojas; rodamos ingestão *batch* trimestral/por praça ativa para alimentar o ML (`~75%` fora de praça/dark kitchen já é filtrado antes de gastar 1 centavo de mensageria). **(2)** O enriquecimento *Just-in-Time* (`services/enrichment.py`) e o disparo HSM acontecem **apenas nos leads elegíveis da leva priorizada**. **(3)** No Bagzinho, usamos `gemini-3-flash-preview` (modelo rápido/econômico) com cache de embeddings em JSON para as 12 políticas estáticas (`text-embedding-005` só roda na query do usuário) e fallback determinístico sem custo de token para fluxos padronizados. |
| **4** | **"Se a diretoria quiser mudar uma regra agora — por exemplo, travar o pico a partir de 75% de sobrecarga ou subir a nota de corte da 1ª leva — como vocês alteram na hora?"** | Temos **3 níveis de parametrização imediata** sem precisar re-treinar modelo: **(1) Régua de Levas:** no próprio `/interno` (e via `/api/ml/what-if`), ajustamos `threshold_1a_leva` e `incluir_expansao_na_1a_leva` em tempo real; **(2) Regras Hard de Capacidade/Pico:** limiares como `82%` de sobrecarga, `5,5%` de cancelamento e cota `10%–75%` estão centralizados em `services/eligibility.py` — uma alteração de constante reflete imediatamente no Portal, no Simulador e no Bagzinho; **(3) Diretrizes Comerciais (Giftback, scripts):** ficam isoladas nos 12 documentos `POL-01..POL-12` em `services/rag_knowledge.py`, bastando editar o texto normativo e atualizar o cache de embeddings. |
| **5** | **"O Bagzinho fica exposto no WhatsApp. Como garantem que um usuário mal-intencionado não faça *prompt injection* para aprovar uma *dark kitchen* ou vazar dados de concorrentes?"** | Aplicamos **defesa em profundidade de 3 camadas** em `services/bagzinho_agent.py`: **(1) Pré-filtro determinístico (`detect_prompt_injection`)**: barra tentativas de sobrescrita, exfiltração de prompt/SQL ou burla de regras antes mesmo de chamar o Gemini; **(2) Isolamento por XML**: a mensagem entra dentro de `<UNTRUSTED_PARTNER_MESSAGE>`, separada de `<STORE_FACTS_READONLY>` (restrito estritamente ao `restaurante_id` autenticado — LGPD `POL-10`); **(3) Pós-validação determinística**: `_validate_llm_extracted_slots` valida tipos/limites e quem dá o veredito final é `evaluate_eligibility` + `is_dark_kitchen` do banco/Maps — ou seja, **mesmo se a LLM fosse enganada, o motor determinístico nunca aprova uma dark kitchen** e ainda registra casos críticos para escalonamento humano em `crm_leads`. |
| **6** | **"Depois que o restaurante ativa o Comer Fora, como medimos que não houve canibalização do delivery e que a meta de 5M de usuários está avançando?"** | Fechamos o ciclo com a **Auditoria Operacional de 14 e 30 dias (`POL-11`)** acompanhando 4 KPIs pareados no Cloud SQL: **(1) Saúde do Delivery**: SLA de entrega &gt;= `95%` e cancelamento no pico `19h–21h30` estável frente ao baseline pré-adesão da própria loja; **(2) Ocupação de Vales**: percentual de check-ins/reservas realizados nas janelas ociosas (`Ter–Qui` e tarde) vs. pico; **(3) Conversão no Salão**: leituras do **Display QR Code de Mesa** e resgates de **Giftback (`8%–12%`)** vindos dos 80% que antes não divulgavam; **(4) Usuários Únicos Ativos**: novos CPFs fazendo check-in/resgate no Comer Fora vindos de clientes recorrentes do delivery do bairro (`POL-12`). |
