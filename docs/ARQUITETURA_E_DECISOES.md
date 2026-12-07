# Ponte Restaurante–iFood (iFood Comer Fora) — Arquitetura, Decisões Técnicas e Fluxos

> **Aviso de Conformidade (Case iFood GenAI 2027):** Todos os registros do banco (`2.500` restaurantes, `12` praças, eventos de prospecção e snapshots de KPIs), bem como os retornos de **Google Maps**, **CNPJ/Receita** e **WhatsApp Cloud API**, operam **100% sobre dados sintéticos** gerados de forma determinística (`SEED=2027`). As interfaces dos adaptadores já seguem os contratos estruturados para substituição direta por APIs reais em produção.

---

## 1. Mapa do Repositório

| Caminho | Papel | Etapa |
| :--- | :--- | :--- |
| `db/schema.sql` | Schema PostgreSQL 16 (6 tabelas, 7 índices, 3 views analíticas) | Etapa 1 |
| `scripts/setup_db.py` | Aplica `db/schema.sql` no Cloud SQL via SSL | Etapa 1 |
| `scripts/generate_synthetic_data.py` | Gerador determinístico de dados sintéticos (`SEED=2027`) | Etapa 1 |
| `scripts/verify_db.py` | Auditoria de integridade e distribuições do banco | Etapa 1 |
| `ml/pipeline.py` | Pipeline `scikit-learn`, explicabilidade marginal e guardrails | Etapa 2 |
| `notebooks/02_treino_ml_comer_fora_colab.ipynb` | Notebook Google Colab (EDA, 5-fold CV, What-If e escrita no Cloud SQL) | Etapa 2 |
| `scripts/train_and_score_ml.py` | Treina modelo e popula `ml_qualificacao` para os 2.500 restaurantes | Etapa 2 |
| `scripts/verify_ml.py` | Auditoria de métricas, faixas e invariantes de negócio do ML | Etapa 2 |
| `services/enrichment.py` | Adaptador Maps + CNPJ em modo sintético + re-score ML em tempo real | Etapa 3 |
| `services/eligibility.py` | Motor determinístico de elegibilidade, capacidade e anti-canibalização | Etapa 3 |
| `services/ai_copilot.py` | Geração de playbooks e copys WhatsApp via Gemini Flash + fallback determinístico | Etapa 3 |
| `services/prospecting.py` | Orquestrador Qualificação → Prospecção → Plano do Cliente no Cloud SQL | Etapa 3 |
| `scripts/verify_stage3.py` | Suíte de verificação end-to-end dos 5 fluxos de negócio da Etapa 3 | Etapa 3 |

---

## 2. Etapa 1 — Infraestrutura Cloud SQL (GCP) e Dados Sintéticos

* **Banco gerenciado:** Nova instância **Cloud SQL for PostgreSQL 16** (`ifood-comer-fora-pg`, região `southamerica-east1`, SSL obrigatório `ENCRYPTED_ONLY`, database `ifood_comer_fora`), totalmente isolada de outras instâncias do projeto.
* **Por que PostgreSQL:** suporta concorrência real de leitura/escrita entre o time interno (filtros e disparos em lote) e os restaurantes (atualização contínua de planos e checklists), armazena payloads estruturados de explicabilidade, enriquecimento e playbooks em `JSONB` e nasce pronto para extensões espaciais (`PostGIS`).
* **Modelagem das 3 dores críticas no dataset sintético (`2.500` restaurantes em `12` praças):**
  1. **Recorte geográfico (anti-distorção nacional):** `5` praças `ativa` (~31% de adesão), `3` praças `em_expansao` (~9,8%), `2` `planejada` (`0%`) e `2` `nao_disponivel` (`0%`).
  2. **Separação *Dark Kitchen* vs. Salão Físico:** `604` *dark kitchens* entre os `1.947` não adeptos (`31,0%`), incluindo casos de alto volume/ticket no delivery para validar que o sistema não gera falsos positivos.
  3. **Subdivulgação e risco de pico:** apenas `36,7%` (`203/553`) dos adeptos divulgam o Comer Fora no salão, e `468` não adeptos operam com sobrecarga de pico `>= 82%` (exigindo plano gradual em janelas ociosas).

---

## 3. Etapa 2 — Machine Learning (`scikit-learn`) e Aprendizados Técnicos

* **Objetivo do modelo:** aprender o padrão físico e operacional de restaurantes **já adeptos** (em praças `ativa` e `em_expansao`) para gerar o **score de fit (0–100)** e os **fatores explicativos** para os não adeptos.
* **Decisões críticas anti-leakage e anti-viés:**
  1. **Exclusão de variáveis pós-adesão:** `divulga_no_salao`, `usa_reserva_fila` e `usa_giftback_crm` nunca entram no vetor `X`.
  2. **Exclusão de variáveis geográficas de `X`:** `status_rollout`, `cidade`, `praca_codigo` ficam fora do classificador e são tratadas na camada determinística de rollout. Assim o modelo estima o potencial intrínseco até em praças planejadas para expansão futura.
  3. **Remoção do viés de seleção PU (`tipo_operacao`):** descobrimos nos primeiros testes que `tipo_operacao` funcionava como proxy do estado atual (`salao_e_delivery` vs. `so_delivery_com_espaco`), comprimindo a pontuação de estabelecimentos que têm salão real mas hoje só operam delivery. Removê-la liberou a identificação correta desse público-alvo.
  4. **Restrições monotônicas (`monotonic_cst`) + regularização:** aplicamos monotonicidade nativa do `HistGradientBoostingClassifier` (ex.: maior capacidade, nota e fotos de salão aumentam o fit; maior sobrecarga de pico, tempo de preparo e cancelamento reduzem o fit). Isso eliminou inversões de sinal na explicabilidade e calibrou a **1ª Leva em `142` restaurantes** (score médio `78,45`), mantendo **Dark Kitchens** com score médio `1,33` e **Salões com pico alto** em `6,49`.
* **Benchmark (5-Fold Stratified CV — `2.125` linhas, `553` positivos):**
  * `HistGradientBoostingClassifier`: **ROC-AUC `0.9138`**, PR-AUC `0.7273`, F1@0.5 `0.7358`, Brier `0.1175`.
  * `RandomForestClassifier` (baseline): **ROC-AUC `0.9326`**, PR-AUC `0.7839`, F1@0.5 `0.7407`, Brier `0.1085`.

---

## 4. Etapa 3 — Fluxo Qualificação → Prospecção e Papel do Maps/CNPJ em 2 Tempos

### Por que Maps e CNPJ aparecem antes do ML e também na Etapa 3?
Em operação real na escala do iFood, consultar APIs externas (Google Places + CNPJ) para toda a base nacional diariamente tem custo alto, enquanto dados em batch podem envelhecer. Por isso a arquitetura trabalha em **dois tempos**:

```
[Tempo 1 — Batch / Feature Store (Etapas 1 e 2)]
  Sinais consolidados de Maps + CNPJ já compõem vw_dataset_ml
  -> Alimentam o modelo ML (maps_fotos_salao_detectadas foi a feature #1)
  -> Geram score_fit (0-100) e faixas iniciais em ml_qualificacao

[Tempo 2 — Revalidação Just-in-Time pré-WhatsApp (Etapa 3)]
  Antes de disparar convite pago (ou sob demanda no Painel Interno):
  1. services/enrichment.py -> verify_maps_and_cnpj() (modo sintético / contrato Places+CNPJ)
  2. revalidate_and_rescore_restaurant() -> re-executa hgb_fit_model.joblib + guardrails
  3. services/eligibility.py -> trava dark kitchens, praças inativas e picos >= 82%
  4. services/ai_copilot.py -> gera copy WhatsApp + Playbook (Gemini Flash ou Fallback)
  5. services/prospecting.py -> persiste evento em prospeccao_eventos + plano em planos_operacao_cliente
```

> **Como explicar à banca sobre os dados sintéticos:** Como a base é 100% sintética (para conformidade total com o case), o adaptador `verify_maps_and_cnpj` não consulta CNPJs reais nem Google Places externo por padrão — ele devolve o payload estruturado no formato de produção com `"source_mode": "simulated_synthetic"` e suporta **simulação ao vivo (`override`)** para demonstrar o score e a elegibilidade mudando em tempo real caso um ponto seja reclassificado como *dark kitchen* ou regularize o endereço da sede.

---

## 5. Matriz de IA, APIs, Prompts e Riscos (Insumo para o Slide da Banca)

| Componente | O que faz | Tecnologia / Estratégia | Risco Principal e Mitigação |
| :--- | :--- | :--- | :--- |
| **Qualificação & Score** | Pontua não adeptos (0–100) usando padrão de adeptos + explicabilidade | `scikit-learn` (`HistGradientBoostingClassifier` c/ `monotonic_cst`) | Viés PU / falso positivo de *dark kitchen* → remoção de `tipo_operacao` + guardrails determinísticos pré/pós-ML |
| **Enriquecimento Maps/CNPJ** | Confirma atendimento presencial e aderência de endereço | `services/enrichment.py` (sintético; pronto para Google Places API v1 + Receita) | Custo de API em massa / dado defasado → arquitetura em 2 tempos (Batch + *Just-in-Time* pré-disparo) |
| **Simulador & Anti-Canibalização** | Projeta ocupação, receita incremental e impacto no SLA do delivery | `services/eligibility.py` (100% determinístico) | Alucinação matemática de LLM → nenhum cálculo financeiro ou de capacidade é delegado a LLM |
| **Playbooks & Copys WhatsApp** | Gera roteiro de implantação, checklist, oferta Giftback e mensagem B2B | Gemini 2.5 Flash (`response_mime_type="application/json"`) + Fallback determinístico | Indisponibilidade de API, latência ou cota na demo → fallback estruturado instantâneo garante 100% de uptime |
| **Persistência e Escala** | Guarda base, scores, histórico de funil e planos contínuos do cliente | Cloud SQL PostgreSQL 16 (GCP `southamerica-east1`) | Concorrência e consistência → transações ACID, índices e views analíticas no Postgres gerenciado |

### Versionamento de Prompts
* `playbook_v1_gemini_fallback` (`services/ai_copilot.py`): recebe perfil do restaurante, status de elegibilidade e números já calculados pela camada determinística, proibindo explicitamente invenção de métricas financeiras e limitando o checklist a 4 ações objetivas.
* `whatsapp_invite_v1_gemini_fallback` (`services/ai_copilot.py`): gera convite B2B curto (`<= 380` caracteres) respeitando se a abordagem é salão completo ou ativação gradual em janelas ociosas, sempre anexando o link para o diagnóstico do restaurante.

---

## 6. Etapa 4 — Aplicação Web (FastAPI + React/Tailwind Design System iFood) e Empacotamento Cloud Run

* **Backend unificado (`api/main.py`):** API FastAPI servindo todos os endpoints de leitura analítica (`/api/kpis/overview`, `/api/restaurantes`, `/api/ml/what-if`, `/api/demo-presets`), orquestração (`/revalidate`, `/prospect`, `/funnel`, `/simulate`, `/plan`) e entregando a SPA estática buildada (`frontend/dist`) no mesmo processo para deploy simples em um único serviço **Cloud Run** (`Dockerfile` multi-stage).
* **Identidade Visual iFood (Design System Pomodoro):**
  * **Paleta oficial:** Vermelho protagonista `#EA1D2C` (`#D01523` hover, `#FEF2F2` superfície suave), neutros `#F7F7F7` / `#FFFFFF` / `#1A1A1A` e grafite corporativo `#18181B`.
  * **Logotipo e tipografia:** Vetor oficial completo do logotipo iFood (`IfoodLogo` em `#EA1D2C` e `#FFFFFF`), tipografia `Plus Jakarta Sans` + `Nunito Sans` (`tabular-nums`) e ícones vetoriais `lucide-react` sem emojis nem jargões técnicos/simulação na UI.
* **Dois Produtos Separados com Autenticação Dedicada:**
  * **Portal de Entrada (`/`):** direciona para o login específico de cada público.
  * **Portal do Parceiro (`/parceiro/login` e `/parceiro`):** experiência fiel ao Portal do Parceiro com sidebar branca, seletor de unidades, diagnóstico de elegibilidade, planejador de capacidade e proteção do pico do delivery, plano de implantação com checklist persistido no Cloud SQL e preview de Display de Mesa QR Code + Giftback.
  * **Console Corporativo (`/interno/login` e `/interno`):** backoffice B2B com sidebar escura corporativa (`#18181B`), visão executiva e recorte por praça rumo à meta `2,5M -> 5,0M` até 2028, carteira filtrável com ficha comercial (`PartnerDrawer`, vistoria Maps/CNPJ, revalidação ML ao vivo e disparo WhatsApp Business) e calibragem de levas.

