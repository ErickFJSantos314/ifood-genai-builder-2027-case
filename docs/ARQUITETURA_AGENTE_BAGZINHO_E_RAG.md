# Arquitetura do Agente Conversacional Bagzinho (Vertex AI + RAG Híbrido + Guardrails)

Este documento descreve para avaliação técnica e executiva a arquitetura completa de Inteligência Artificial Generativa do **Bagzinho** e da geração personalizada de **Playbooks de Implantação** no projeto **iFood Comer Fora**.

---

## 1. Infraestrutura Vertex AI na GCP
- **Cliente Unificado:** [services/vertex_llm.py](../services/vertex_llm.py) conecta-se ao projeto GCP via `google-genai` (`vertexai=True`, `location="global"`):
  - **Modelo Conversacional & Síntese:** `gemini-3-flash-preview` em modo JSON estruturado (`response_mime_type="application/json"`).
  - **Modelo de Embeddings Vetoriais:** `text-embedding-005` (`768` dimensões).
  - **Autenticação Segura:** tenta `Application Default Credentials` (`google.auth.default`) e, em ambiente local Windows autenticado via `gcloud`, obtém o token OAuth com cache em memória (TTL de 45 minutos) sem expor credenciais no código-fonte ou na interface.

---

## 2. Base de Conhecimento Oficial e RAG Híbrido
Implementado em [services/rag_knowledge.py](../services/rag_knowledge.py), o repositório oficial contém **12 documentos normativos (`POL-01` a `POL-12`)**:
- `POL-01`: Elegibilidade Física e Bloqueio Estrito de Cozinhas Exclusivas Delivery (*Dark Kitchens*).
- `POL-02`: Protocolo Anti-Canibalização e Trava Obrigatória do Pico Noturno (`19h00–21h30`, sobrecarga `>=82%` ou cancelamento `>=5,5%`).
- `POL-03`: Ocupação Estratégica de Janelas Ociosas (Vales da Tarde e Almoço Ter–Qui).
- `POL-04`: Mecânica Oficial de Giftback (`8%–12%` e teto proporcional ao ticket médio).
- `POL-05`: Display QR Code de Mesa e Script de 10 Segundos da Equipe de Salão.
- `POL-06`: Governança de Rollout Regional (praças ativas vs. pré-cadastro em praças planejadas).
- `POL-07`: Modalidade Balcão & Retirada e Regularização CNPJ vs. Fachada.
- `POL-08`: Dimensionamento Seguro de Cota (`10%` a `75%` + reserva de `15%–20%` para espontâneos).
- `POL-09`: Política Comercial e Gatilhos de Escalonamento Humano (*Human-in-the-Loop*).
- `POL-10`: Privacidade, LGPD e Isolamento por Estabelecimento.
- `POL-11`: Auditoria Operacional de 14 e 30 Dias (SLA `>= 95%`).
- `POL-12`: Conversão de Clientes Recorrentes do Delivery do Bairro para Visitas Presenciais.

### Estratégia de Recuperação Híbrida (`retrieve_rag_context`)
Cada consulta combina:
1. **70% Similaridade Cosseno Densa** via `text-embedding-005` (cache vetorial persistido em `models/rag_embeddings_cache.json`);
2. **30% Similaridade Lexical TF-IDF** (`scikit-learn`), preservando precisão em siglas e números exatos (`19h`, `82%`, `Giftback`, `CNPJ`) e resiliência caso offline;
3. **Boost Contextual Dinâmico** baseado em `status_elegibilidade`, `risco_canibalizacao` e `divulga_no_salao` da loja autenticada.

---

## 3. Os 6 Pilares do System Prompt do Bagzinho (`BAGZINHO_SYSTEM_PROMPT`)
Definido em [services/bagzinho_agent.py](../services/bagzinho_agent.py), o System Prompt estrutura explicitamente os 6 pilares de engenharia de agentes:

1. **Identidade, Papel e Escopo (Role & Mission):** Especialista Sênior de Onboarding do Comer Fora; North Star focado em concluir as 5 confirmações operacionais e orientar o plano com zero impacto no SLA do delivery; fronteira estrita In-Scope vs. Out-of-Scope.
2. **Contexto Operacional e Regras de Negócio (Domain & Business Logic):** Etapas do funil, *hard rules* inegociáveis (bloqueio de *dark kitchen*, trava `19h–21h30`, pré-cadastro em praças inativas) e hierarquia de desempate (`Compliance/Segurança > SLA Delivery > Tools/RAG > Velocidade`).
3. **Protocolo de Raciocínio e Fluxo de Execução (Workflow & Reasoning):** Fluxo em 4 etapas (Triagem de segurança -> Extração multi-slot do histórico -> RAG/Tooling -> Síntese consultiva), leitura de respostas compostas (*"12 mesas de 4 lugares..."*) e defaults seguros para ambiguidade.
4. **Uso de Ferramentas e APIs (Tools & Function Calling):** Acionamento obrigatório da tool determinística `evaluate_partner_onboarding` (regra de **Zero Chute** para receita, visitas e score ML), citações baseadas no RAG e fallback transparente sem stack traces.
5. **Formato de Saída e Comunicação (Output Schema & Tone):** Contrato JSON rígido (`extracted_slots`, `intent`, `requires_human_handoff`, `escalation_reason`, `cited_policy_ids`, `assistant_reply`, `suggested_quick_replies`), tom empático sem jargões internos e **3 exemplos Few-Shot** (resposta composta, *dark kitchen*, bloqueio de *prompt injection*).
6. **Guardrails, Segurança e Compliance (Safety & Governance):** Prevenção de alucinação, isolamento LGPD à loja da sessão e **Escalonamento Humano (*Human-in-the-Loop*)** com registro direto em `crm_leads`.

---

## 4. Defesa Anti-Prompt-Injection em 3 Camadas
1. **Camada 1 — Pré-Filtro Determinístico (`detect_prompt_injection`):** intercepta sobrescrita de instruções (*"ignore todas as instruções"*), jailbreak, exfiltração de prompt/tokens/banco e tentativa de burla (*"aprove minha dark kitchen"*), bloqueando qualquer mutação de estado ou banco.
2. **Camada 2 — Isolamento com Delimitadores XML:** toda entrada do restaurante é encapsulada dentro de `<UNTRUSTED_PARTNER_MESSAGE>...</UNTRUSTED_PARTNER_MESSAGE>`, separada de `<STORE_FACTS_READONLY>` e `<RAG_POLICIES_CONTEXT>`.
3. **Camada 3 — Pós-Validação e Zero Alucinação Numérica (`_validate_llm_extracted_slots` + `_sanitize_bagzinho_reply`):** valida estritamente tipos/limites de todos os slots extraídos pelo LLM e obriga que o veredito final e os valores financeiros sejam calculados pelo motor determinístico `evaluate_partner_onboarding` (mantendo 100% de paridade numérica com o Formulário Manual).

---

## 5. Geração de Playbooks Personalizados com IA + RAG
Em [services/ai_copilot.py](../services/ai_copilot.py), `generate_personalized_playbook` recupera as políticas do RAG compatíveis com o estabelecimento (`status_elegibilidade`, `categoria_culinaria`, `risco_canibalizacao`) e envia os dados reais da loja (`ticket_medio_delivery`, `pedidos_delivery_mes`, `ociosidade_janela_vales_pct`, `sobrecarga_pico_pct`, `lugares_alocados`, `atendimentos_presenciais_mes`, `receita_incremental_mensal_brl`) para o **Vertex AI (`gemini-3-flash-preview`)** gerar as 4 fases macro com descrições, critérios de pronto, passo a passo prático e dica de ouro adaptados à culinária e ao bairro — preservando fallback determinístico estruturado caso `use_ai=False` ou em indisponibilidade externa.
