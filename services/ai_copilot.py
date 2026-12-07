"""Copiloto de IA (Vertex AI Gemini + RAG Híbrido) com fallback determinístico seguro para playbooks e convites."""

from __future__ import annotations

import json
from typing import Any

from services.rag_knowledge import retrieve_rag_context
from services.vertex_llm import call_vertex_gemini_json


PROMPT_VERSION_PLAYBOOK = "playbook_v2_vertex_rag"
PROMPT_VERSION_WHATSAPP = "whatsapp_invite_v2_vertex"


PLAYBOOK_SYSTEM_INSTRUCTION = """
Você é o Copiloto Especialista de Operações do **iFood Comer Fora**.
Sua missão é gerar um Plano de Implantação personalizado em JSON válido, adaptado à culinária, bairro, capacidade física, ociosidade e sobrecarga de pico do estabelecimento.

Regras inegociáveis:
1. NUNCA invente números financeiros, percentuais ou métricas diferentes dos informados em `<SIMULATION_FACTS>` e `<STORE_FACTS>`.
2. Respeite estritamente `<ELIGIBILITY_FACTS>` e `<RAG_POLICIES>`:
   - Se `status_elegibilidade == "nao_elegivel_dark_kitchen"`, NÃO recomende abrir salão ou mesas; oriente proteção 100% delivery e recompra no app.
   - Se `risco_canibalizacao == "alto"` ou `status_elegibilidade == "pronto_gradual_vales"`, exija bloqueio do pico noturno (19h00–21h30) e foco exclusivo em janelas ociosas.
   - Se `status_elegibilidade == "aguardando_praca"`, deixe claro que a praça aguarda abertura regional (sem prometer data fechada).
3. Retorne exatamente 4 etapas em `checklist` (uma para cada `fase_ordem` de 1 a 4), cada uma com `passo_a_passo` de 3 a 4 ações práticas de cozinha/salão/balcão, `por_que_importa`, `criterio_pronto` e `dica_ouro` adaptados ao restaurante real.
4. Linguagem clara, objetiva e consultiva em português do Brasil, sem jargões técnicos internos.
""".strip()


def _call_gemini_json(prompt: str, system_instruction: str = "") -> dict[str, Any] | None:
    """Chama Vertex AI Gemini (gemini-3-flash-preview) em modo JSON estruturado."""
    sys_inst = system_instruction or "Responda apenas em JSON válido em português do Brasil."
    return call_vertex_gemini_json(
        system_instruction=sys_inst,
        user_prompt=prompt,
        temperature=0.3,
        max_output_tokens=4096,
    )


def _macro_phases_for_profile(
    status_eleg: str, status_adesao: str, divulga_salao: bool
) -> list[dict[str, Any]]:
    if status_eleg == "nao_elegivel_dark_kitchen":
        return [
            {"ordem": 1, "id": "fase_1", "titulo": "Blindagem 100% Delivery", "foco_curto": "Sem salão presencial"},
            {"ordem": 2, "id": "fase_2", "titulo": "Janelas Calmas no App", "foco_curto": "Demanda intermediária"},
            {"ordem": 3, "id": "fase_3", "titulo": "Padrão de Expedição & SLA", "foco_curto": "Qualidade no pico"},
            {"ordem": 4, "id": "fase_4", "titulo": "Recompra Delivery (Sem Salão)", "foco_curto": "Fidelização no app"},
        ]
    if status_eleg == "aguardando_praca":
        return [
            {"ordem": 1, "id": "fase_1", "titulo": "Pré-Cadastro Regional", "foco_curto": "Reserva na fila local"},
            {"ordem": 2, "id": "fase_2", "titulo": "Estabilidade de Preparo & SLA", "foco_curto": "Meta operacional"},
            {"ordem": 3, "id": "fase_3", "titulo": "Estrutura Física & Fachada", "foco_curto": "Sinais de atendimento"},
            {"ordem": 4, "id": "fase_4", "titulo": "Prontidão para Abertura", "foco_curto": "Ativação na onda"},
        ]
    if status_eleg == "somente_fidelizacao_retirada":
        return [
            {"ordem": 1, "id": "fase_1", "titulo": "Regularização & Fachada", "foco_curto": "Validação de ponto"},
            {"ordem": 2, "id": "fase_2", "titulo": "Fluxo de Balcão & SLA", "foco_curto": "Retirada sem fila"},
            {"ordem": 3, "id": "fase_3", "titulo": "Sinalização QR de Retirada", "foco_curto": "Captura no balcão"},
            {"ordem": 4, "id": "fase_4", "titulo": "Retorno & Reavaliação de Salão", "foco_curto": "Evolução de estrutura"},
        ]
    return [
        {"ordem": 1, "id": "fase_1", "titulo": "Base & Proteção da Cozinha", "foco_curto": "Regras & SLA do delivery"},
        {"ordem": 2, "id": "fase_2", "titulo": "Janelas Calmas & Piloto", "foco_curto": "Mesas em horário ocioso"},
        {"ordem": 3, "id": "fase_3", "titulo": "Ativação no Salão & QR", "foco_curto": "Display e equipe alinhada"},
        {"ordem": 4, "id": "fase_4", "titulo": "Escala & Giftback", "foco_curto": "Retorno e auditoria"},
    ]


def _step(
    step_id: str,
    fase_ordem: int,
    fase_nome: str,
    prazo_dias: int,
    prazo_foco: str,
    titulo: str,
    descricao: str,
    por_que_importa: str,
    criterio_pronto: str,
    passo_a_passo: list[str],
    dica_ouro: str,
    concluido: bool = False,
) -> dict[str, Any]:
    return {
        "id": step_id,
        "fase_ordem": fase_ordem,
        "fase_nome": fase_nome,
        "prazo_dias": prazo_dias,
        "prazo_foco": prazo_foco,
        "titulo": titulo,
        "descricao": descricao,
        "por_que_importa": por_que_importa,
        "criterio_pronto": criterio_pronto,
        "passo_a_passo": passo_a_passo,
        "dica_ouro": dica_ouro,
        "concluido": concluido,
    }


def _build_deterministic_playbook(
    restaurante: dict[str, Any],
    eligibility: dict[str, Any],
    simulation: dict[str, Any],
) -> dict[str, Any]:
    nome = str(restaurante.get("nome_fantasia", "Restaurante Parceiro"))
    bairro = str(restaurante.get("bairro", "seu bairro"))
    cidade = str(restaurante.get("cidade", "sua cidade"))
    status_eleg = str(eligibility.get("status_elegibilidade", ""))
    ociosidade = float(restaurante.get("ociosidade_janela_vales_pct", 40) or 40)
    sobrecarga = float(restaurante.get("sobrecarga_pico_pct", 60) or 60)
    ticket = float(restaurante.get("ticket_medio_delivery", 60) or 60)
    lugares_total = int(restaurante.get("capacidade_lugares", 0) or 0)
    lugares_alocados = int(simulation.get("lugares_alocados", 16) or 16)
    atendimentos_mes = int(simulation.get("atendimentos_presenciais_mes", 0) or 0)
    divulga_salao = bool(restaurante.get("divulga_no_salao", False))
    status_adesao = str(restaurante.get("status_adesao", "nao_adepto"))
    fases = _macro_phases_for_profile(status_eleg, status_adesao, divulga_salao)

    if status_eleg == "nao_elegivel_dark_kitchen":
        return {
            "titulo": f"Plano de Retenção 100% Delivery (Salão Bloqueado) — {nome}",
            "objetivo": "Proteger a nota da loja mantendo a operação exclusivamente no delivery, evitando frustração de clientes sem estrutura de salão.",
            "fonte_geracao": "deterministic_fallback",
            "prompt_versao": PROMPT_VERSION_PLAYBOOK,
            "fases_macro": fases,
            "checklist": [
                _step(
                    "dk_1", 1, fases[0]["titulo"], 1, "Dia 1 · Cadastro & Proteção",
                    "Confirmar operação 100% delivery no cadastro",
                    "Manter a marcação de cozinha exclusiva para delivery ativa para bloquear exposição indevida em reservas ou fila presencial.",
                    f"Em {nome}, receber clientes presencialmente sem mesas ou recepção dedicada gera cancelamentos e avaliações negativas. Este bloqueio protege sua reputação no iFood.",
                    "Flag de operação exclusiva para delivery confirmada e zero ofertas de check-in ou reserva visíveis para a loja.",
                    [
                        "Acesse o cadastro operacional da unidade e confirme que não há lugares sentados declarados.",
                        "Verifique se o endereço comercial está configurado apenas para retirada de entregadores parceiros.",
                        "Alinhe com a equipe da expedição que o atendimento segue 100% via delivery.",
                    ],
                    "Se um dia a loja inaugurar espaço físico com mesas, basta atualizar a capacidade no Diagnóstico para reavaliar o Comer Fora.",
                ),
                _step(
                    "dk_2", 2, fases[1]["titulo"], 5, "Dia 2–5 · Janelas Ociosas no App",
                    "Criar combos e ofertas em horários de menor demanda no app",
                    f"Direcionar cupons e combos promocionais para os períodos com {ociosidade:.0f}% de ociosidade sem pressionar o jantar.",
                    f"Mesmo sem salão, ocupar a cozinha fora do horário de pico melhora a diluição de custos fixos em {bairro} sem atrasar os pedidos noturnos.",
                    "Campanha de vale configurada no Portal para terça a quinta-feira antes das 18h.",
                    [
                        "Identifique no histórico da semana as faixas com menos pedidos (geralmente 14h30 às 17h30).",
                        "Monte 1 ou 2 combos com preparo ágil válidos apenas nesses horários.",
                        "Acompanhe por 7 dias o volume incremental sem mexer no cardápio do pico.",
                    ],
                    "Evite itens de montagem demorada nas promoções de vale para manter a cozinha leve.",
                ),
                _step(
                    "dk_3", 3, fases[2]["titulo"], 10, "Dia 6–10 · Expedição & SLA",
                    "Padronizar tempo de preparo e despacho para entregadores",
                    f"Organizar a fila de despacho na bancada mantendo sobrecarga sob controle (atualmente {sobrecarga:.0f}% no pico).",
                    "Cozinhas exclusivas crescem pela velocidade e consistência de entrega; manter o SLA elevado garante melhor posicionamento no app.",
                    "Tempo médio de preparo estável e área de retirada sinalizada para entregadores.",
                    [
                        "Separe prateleiras de retirada por código de pedido (últimos 4 dígitos visíveis).",
                        "Revise embalagens térmicas dos itens campeões de venda.",
                        "Monitore os atrasos nos horários de sexta e sábado entre 19h30 e 21h.",
                    ],
                    "Um simples aviso de pedido pronto no monitor reduz fila de entregadores na porta.",
                ),
                _step(
                    "dk_4", 4, fases[3]["titulo"], 15, "Dia 11–15 · Recompra Delivery",
                    "Ativar campanhas de recorrência no próprio delivery",
                    "Usar incentivos de recompra no delivery para transformar compradores ocasionais em clientes frequentes.",
                    f"Com ticket médio de R$ {ticket:.0f}, estimular o segundo pedido no mês aumenta a receita da cozinha atual sem exigir investimento em salão.",
                    "Régua de cupom de recompra ativa para clientes com último pedido há mais de 21 dias.",
                    [
                        "Defina teto de desconto sustentável considerando sua margem de entrega.",
                        "Envie folheto ou recado na sacola reforçando os benefícios de pedir direto pelo iFood.",
                        "Revise a taxa de retorno após 30 dias.",
                    ],
                    "Foque o incentivo de recompra em dias úteis para aumentar a previsibilidade da semana.",
                ),
            ],
            "copy_divulgacao_salao": "Não aplicável — estabelecimento exclusivo para delivery sem atendimento presencial.",
            "oferta_giftback_sugerida": "Cupom de retorno delivery válido em dias de baixa demanda (Ter–Qui).",
            "diretriz_anti_canibalizacao": "BLOQUEIO PRESENCIAL: cozinha exclusiva para delivery sem salão físico. Não habilitar reservas, check-in ou fila presencial para evitar frustração do consumidor.",
        }

    if status_eleg == "aguardando_praca":
        return {
            "titulo": f"Pré-Cadastro Regional — Aguardando Rollout em {cidade}",
            "objetivo": "Preparar estrutura física, fachada e SLA operacional enquanto o Comer Fora não abre oficialmente nesta praça.",
            "fonte_geracao": "deterministic_fallback",
            "prompt_versao": PROMPT_VERSION_PLAYBOOK,
            "fases_macro": fases,
            "checklist": [
                _step(
                    "wait_1", 1, fases[0]["titulo"], 2, "Dia 1–2 · Pré-Cadastro Regional",
                    "Validar cadastro, fotos do salão e capacidade disponível",
                    f"Manter o perfil do {nome} atualizado com os {lugares_total} lugares disponíveis e horário de funcionamento.",
                    f"Quando {cidade} entrar na janela de abertura comercial, as lojas com salão e dados validados recebem prioridade imediata na 1ª onda.",
                    "Capacidade de salão, fachada e horário presencial confirmados no Portal do Parceiro.",
                    [
                        "Confira se o número total de lugares sentados reflete o salão real.",
                        "Atualize fotos recentes mostrando mesas e entrada visível da rua.",
                        "Deixe um telefone WhatsApp comercial ativo para receber o aviso de abertura da praça.",
                    ],
                    "Fotos claras do salão iluminado aumentam muito a conversão assim que a loja aparece na vitrine presencial.",
                ),
                _step(
                    "wait_2", 2, fases[1]["titulo"], 7, "Dia 3–7 · Estabilidade & SLA",
                    "Manter SLA de preparo no delivery dentro da meta",
                    f"Garantir que a cozinha não opere acima do limite no pico (carga atual em {sobrecarga:.0f}%).",
                    "Estabelecimentos com baixo cancelamento e preparo pontual liberam a adesão sem restrições severas de horário.",
                    "Cancelamentos no pico abaixo de 3,5% ao longo de duas semanas consecutivas.",
                    [
                        "Audite o tempo de preparo dos pratos mais pedidos entre 19h e 21h.",
                        "Padronize pré-preparo antes das 18h para absorver picos sem atraso.",
                        "Acompanhe semanalmente o painel de saúde operacional da loja.",
                    ],
                    "Reduzir 3 minutos no pré-preparo do pico já coloca sua loja no grupo prioritário da cidade.",
                ),
                _step(
                    "wait_3", 3, fases[2]["titulo"], 12, "Dia 8–12 · Estrutura & Fachada",
                    "Padronizar sinalização de fachada e recepção de mesas",
                    "Garantir consistência entre o endereço do CNPJ/iFood e a experiência física de chegada do cliente.",
                    "Clientes presenciais que chegam pelo app precisam localizar rapidamente a entrada e saber onde aguardar ou fazer check-in.",
                    "Placa visível na entrada e área de recepção/balcão definida.",
                    [
                        "Confira se o pin do mapa e o número da porta batem exatamente com a fachada.",
                        "Defina onde ficará a recepção ou balcão de boas-vindas do salão.",
                        "Organize o fluxo separando retirada de motoboys da entrada de clientes.",
                    ],
                    "Separar a fila do entregador da porta dos clientes de mesa melhora imediatamente a percepção do salão.",
                ),
                _step(
                    "wait_4", 4, fases[3]["titulo"], 20, "Dia 13–20 · Prontidão de Onda",
                    "Deixar oferta de vale e capacidade piloto pré-definidas",
                    f"Simular desde já {lugares_alocados} lugares dedicados para o lançamento em {bairro}.",
                    "Quem já entra com capacidade piloto e horário calmo definidos ativa em poucos dias quando o programa abre na região.",
                    "Parâmetros salvos na aba Capacidade & Horários.",
                    [
                        "Revise o simulador na aba Capacidade & Horários marcando a trava de pico se necessário.",
                        "Escolha um benefício de retorno inicial compatível com o ticket médio.",
                        "Aguarde a notificação da equipe de Expansão no WhatsApp cadastrado.",
                    ],
                    "Começar com ~25% a 35% do salão no piloto evita sustos operacionais na semana de estreia.",
                ),
            ],
            "copy_divulgacao_salao": f"Em breve: experiências exclusivas iFood Comer Fora no {nome} em {cidade}.",
            "oferta_giftback_sugerida": "A definir na abertura oficial da praça.",
            "diretriz_anti_canibalizacao": f"PRAÇA EM FILA REGIONAL ({cidade}): manter foco em estabilidade de SLA e atualização cadastral até a liberação da onda comercial.",
        }

    if status_adesao == "adepto" and not divulga_salao:
        return {
            "titulo": f"Ativação de Divulgação no Salão & Giftback — {nome}",
            "objetivo": "Capturar o cliente que já frequenta o salão com QR Code visível na mesa, check-in rápido e retorno automático via Giftback.",
            "fonte_geracao": "deterministic_fallback",
            "prompt_versao": PROMPT_VERSION_PLAYBOOK,
            "fases_macro": fases,
            "checklist": [
                _step(
                    "div_1", 1, fases[0]["titulo"], 2, "Dia 1–2 · Base & Proteção",
                    "Revisar trava de pico e regras de elegibilidade do salão",
                    f"Conferir se os horários ativos no Comer Fora respeitam a carga noturna da cozinha ({sobrecarga:.0f}%).",
                    "Mesmo em lojas já ativas, alinhar a vitrine presencial ao ritmo da cozinha evita filas inesperadas e protege suas entregas.",
                    "Horários de check-in e limite de lugares validados sem atrito com o pico de delivery.",
                    [
                        "Abra a aba Capacidade & Horários e confira os horários configurados.",
                        "Se o pico noturno passar de 80%, mantenha o bloqueio entre 19h e 21h30.",
                        "Confirme com o gerente do turno quais mesas fazem parte da cota Comer Fora.",
                    ],
                    "Nunca deixe a promoção presencial aberta sem limite de assentos nos horários mais movimentados.",
                ),
                _step(
                    "div_2", 2, fases[1]["titulo"], 5, "Dia 3–5 · Janelas & Abordagem",
                    "Alinhar equipe de salão para oferta rápida de check-in e retorno",
                    "Treinar garçons e caixa com um script de 10 segundos no atendimento e no fechamento da conta.",
                    "O display sozinho converte menos da metade do potencial; quando o atendente lembra do benefício na mesa, a taxa de check-in multiplica.",
                    "Toda a equipe do salão/balcão treinada com a frase padrão do Comer Fora.",
                    [
                        "Faça um briefing de 5 minutos antes da abertura explicando como o cliente faz check-in pelo QR Code.",
                        "Use o script curto: 'Se quiser acumular Giftback no iFood para sua próxima visita, é só ler o QR Code aqui da mesa'.",
                        "Teste 1 leitura completa com a equipe para garantir que o código abre rapidamente.",
                    ],
                    "Posicionar o lembrete na hora da entrega da conta ou na espera por mesa gera a maior taxa de adesão.",
                ),
                _step(
                    "div_3", 3, fases[2]["titulo"], 8, "Dia 6–8 · Salão & QR Code",
                    "Posicionar display QR Code nas mesas, balcão e caixa",
                    "Sinalizar o check-in e o benefício de retorno em pontos de alta visibilidade no salão.",
                    "A falta de divulgação visível faz clientes frequentes irem embora sem registrar a visita no Comer Fora, perdendo a chance de reativá-los depois.",
                    "Displays QR posicionados em pelo menos 80% das mesas e junto ao caixa.",
                    [
                        "Imprima a arte disponível na aba Salão & Giftback.",
                        "Coloque os displays junto ao porta-guardanapo ou porta-conta em todas as mesas ativas.",
                        "Adicione o texto curto no rodapé do cardápio físico e no balcão de entrada.",
                    ],
                    "Garanta boa iluminação sobre o QR Code e teste a leitura à distância normal de quem está sentado.",
                ),
                _step(
                    "div_4", 4, fases[3]["titulo"], 14, "Dia 9–14 · Escala & Giftback",
                    "Ativar campanha de retorno nas janelas de vale",
                    f"Usar o Giftback para trazer clientes de {bairro} de volta nos horários com {ociosidade:.0f}% de ociosidade.",
                    "Crédito de retorno com validade direcionada traz fluxo previsível nos dias calmos sem sacrificar margem no fim de semana cheio.",
                    "Campanha de retorno ativa com validade configurada para dias de menor movimento.",
                    [
                        "Configure o crédito recomendado (ex.: 10% com teto definido) para resgate de terça a quinta.",
                        "Acompanhe nos próximos 14 dias quantos clientes capturados no QR voltaram.",
                        "Compare o movimento das tardes/noites de meio de semana com a média anterior.",
                    ],
                    "Validade entre 14 e 21 dias cria urgência saudável para a segunda visita no mesmo mês.",
                ),
            ],
            "copy_divulgacao_salao": (
                f"Almoçou ou jantou no {nome}? Faça check-in pelo QR Code iFood Comer Fora "
                "e ganhe Giftback para voltar na sua próxima visita!"
            ),
            "oferta_giftback_sugerida": f"10% de Giftback (teto R$ {max(12, round(ticket * 0.15)):.0f}) válido Ter–Qui.",
            "diretriz_anti_canibalizacao": (
                f"Sobrecarga atual de pico em {sobrecarga:.0f}%: priorizar resgate de Giftback fora de Sex/Sáb 19h30–21h30 e manter QR Code visível em todas as mesas."
            ),
        }

    if status_eleg == "pronto_gradual_vales":
        return {
            "titulo": f"Playbook Gradual Anti-Canibalização (Janelas Ociosas) — {nome}",
            "objetivo": (
                f"Converter clientes recorrentes do delivery em {bairro} exclusivamente nas janelas de vale "
                f"({ociosidade:.0f}% ociosas), preservando 100% do seu delivery no pico noturno ({sobrecarga:.0f}%)."
            ),
            "fonte_geracao": "deterministic_fallback",
            "prompt_versao": PROMPT_VERSION_PLAYBOOK,
            "fases_macro": fases,
            "checklist": [
                _step(
                    "grad_1", 1, fases[0]["titulo"], 2, "Dia 1–2 · Travas de Pico",
                    "Travar janela de pico do delivery (19h00–21h30)",
                    "Configurar o Comer Fora apenas para Ter–Qui 14h30–18h00 e Sáb 15h00–17h30, bloqueando o pico noturno.",
                    f"Sua cozinha já opera com {sobrecarga:.0f}% de sobrecarga no jantar. Travar o horário de pico garante que nenhuma reserva ou check-in atrase seus entregadores.",
                    "Trava de horário 19h00–21h30 ativa e conferida com a operação de cozinha.",
                    [
                        "Confirme a trava 'Proteger horário de pico do delivery' na aba Capacidade & Horários.",
                        "Deixe ativas apenas as janelas intermediárias de terça a quinta e sábado à tarde.",
                        "Avise a liderança da cozinha sobre os novos horários com presença estimulada.",
                    ],
                    "Se sexta-feira começar a apertar às 18h45, antecipe a trava em 15 minutos — segurança vem primeiro.",
                ),
                _step(
                    "grad_2", 2, fases[1]["titulo"], 5, "Dia 3–5 · Piloto Controlado",
                    "Alocar capacidade piloto limitada para horários calmos",
                    f"Iniciar com {lugares_alocados} lugares dedicados (~{round(100 * lugares_alocados / max(1, lugares_total or lugares_alocados))}% do salão) antes de expandir.",
                    f"O piloto controlado valida o ritmo real de saída dos pratos ao ocupar suas janelas de {ociosidade:.0f}% de ociosidade sem gerar gargalo.",
                    "Cota máxima de lugares configurada e equipe de salão orientada para o fluxo piloto.",
                    [
                        f"Reserve fisicamente as mesas equivalentes a {lugares_alocados} lugares nos horários de vale.",
                        "Mantenha um cardápio enxuto ou os pratos de saída rápida em destaque nesse período.",
                        "Observe os primeiros 3 dias de atendimento antes de alterar a cota.",
                    ],
                    "Começar pequeno permite ajustar equipe e praça de preparo sem risco à avaliação média.",
                ),
                _step(
                    "grad_3", 3, fases[2]["titulo"], 10, "Dia 6–10 · Salão & Convite",
                    "Ativar QR Code de mesa e convidar recorrentes do bairro",
                    "Instalar sinalização nas mesas piloto e direcionar recorrentes do delivery para conhecerem o salão fora do pico.",
                    f"Clientes que já pedem no {nome} pelo app conhecem sua qualidade; um incentivo exclusivo de tarde transforma recorrência digital em giro presencial.",
                    "Displays QR nas mesas do piloto e copy de divulgação aplicada.",
                    [
                        "Use o QR Code da aba Salão & Giftback nas mesas dedicadas ao piloto.",
                        "Exiba o benefício exclusivo de vale no balcão e junto aos pedidos entregues no bairro.",
                        "Oriente a equipe a registrar e acolher quem chega pelo check-in Comer Fora.",
                    ],
                    "Um recado impresso na sacola de delivery ('Venha nos visitar à tarde com Giftback!') acelera a primeira leva presencial.",
                ),
                _step(
                    "grad_4", 4, fases[3]["titulo"], 14, "Dia 11–14 · Auditoria & Giftback",
                    "Auditar tempo de preparo, SLA e retorno após 14 dias",
                    "Conferir se o SLA do delivery ficou acima de 95% e ativar o Giftback apenas para janelas ociosas.",
                    "Somente após comprovar que o preparo noturno não sofreu impacto é seguro avaliar liberação gradual de novas faixas horárias.",
                    "SLA preservado >= 95% durante duas semanas e regra de Giftback exclusiva de vale configurada.",
                    [
                        "Compare o tempo médio de preparo do delivery antes e depois do piloto.",
                        "Confira a conversão de visitantes no salão e o ticket médio presencial.",
                        "Se o SLA seguiu intacto, avalie aumentar em +5% a alocação de vale ou manter o ponto ótimo.",
                    ],
                    "Nunca use o SLA do jantar para subsidiar movimento da tarde — o objetivo é faturamento adicional líquido.",
                ),
            ],
            "copy_divulgacao_salao": (
                f"Tarde especial no {nome}: apresente seu check-in iFood Comer Fora entre 14h30 e 18h "
                "e garanta Giftback exclusivo para sua próxima visita!"
            ),
            "oferta_giftback_sugerida": f"12% de Giftback exclusivo para check-ins entre 14h30 e 18h00 (teto R$ {max(15, round(ticket * 0.2)):.0f}).",
            "diretriz_anti_canibalizacao": (
                "BLOQUEIO ATIVO DE PICO: nunca aceitar reservas ou promoções presenciais durante o pico noturno de delivery (19h00–21h30) enquanto a sobrecarga estiver elevada."
            ),
        }

    if status_eleg == "somente_fidelizacao_retirada":
        return {
            "titulo": f"Validação de Ponto & Fidelização de Retirada — {nome}",
            "objetivo": "Regularizar sinais de endereço/fachada e iniciar um fluxo leve de retirada local com retorno em Giftback.",
            "fonte_geracao": "deterministic_fallback",
            "prompt_versao": PROMPT_VERSION_PLAYBOOK,
            "fases_macro": fases,
            "checklist": [
                _step(
                    "val_1", 1, fases[0]["titulo"], 3, "Dia 1–3 · Regularização",
                    "Confirmar endereço operacional, fachada e fotos do ponto",
                    "Alinhar endereço de atendimento ao cliente com os registros do CNPJ e adicionar fotos recentes da fachada/espaço.",
                    "Divergências de endereço ou falta de fachada identificável impedem que o cliente encontre a loja com segurança nas buscas presenciais.",
                    "Comprovante de ponto ou fotos de fachada e balcão/salão validados no cadastro.",
                    [
                        "Confira se o endereço do balcão de atendimento coincide com o pino do mapa.",
                        "Registre fotos nítidas da fachada aberta e da área disponível para clientes.",
                        "Revalide os dados na aba Diagnóstico & Bagzinho caso tenha alterado algo.",
                    ],
                    "Uma placa visível na calçada reduz em quase zero o suporte por cliente perdido.",
                ),
                _step(
                    "val_2", 2, fases[1]["titulo"], 7, "Dia 4–7 · Fluxo de Balcão",
                    "Organizar retirada local em horários intermediários",
                    "Permitir pedidos de retirada rápida no balcão fora dos horários de maior movimento de entrega.",
                    "A retirada local testa a receptividade do público vizinho sem exigir fila presencial ou grande equipe de garçons.",
                    "Balcão de retirada identificado e SLA de entrega no balcão <= 15 minutos.",
                    [
                        "Separe uma área clara no balcão para clientes que vêm buscar pessoalmente.",
                        "Deixe a retirada destacada principalmente entre 14h e 18h.",
                        "Acompanhe o tempo de espera no balcão nos primeiros 5 dias.",
                    ],
                    "Separar a entrega de motoboys do atendimento ao cliente final traz agilidade para ambos.",
                ),
                _step(
                    "val_3", 3, fases[2]["titulo"], 10, "Dia 8–10 · Sinalização QR",
                    "Instalar QR Code no balcão de retirada",
                    "Posicionar o display do Comer Fora ao lado do caixa/balcão para capturar check-ins e avaliações.",
                    "Mesmo em lojas enxutas, o QR Code cria canal direto de relacionamento com quem já passa na sua porta.",
                    "Display visível no ponto de pagamento/retirada.",
                    [
                        "Imprima o display na aba Salão & Giftback.",
                        "Posicione ao lado da maquininha ou ponto de retirada.",
                        "Convide os clientes habituais do balcão a registrarem o check-in.",
                    ],
                    "Colocar o QR próximo ao ponto onde o cliente aguarda o troco ou o preparo garante maior leitura.",
                ),
                _step(
                    "val_4", 4, fases[3]["titulo"], 15, "Dia 11–15 · Retorno & Evolução",
                    "Ativar Giftback na retirada e reavaliar abertura de mesas",
                    "Estimular recompra local e revisar após 15 dias se há estrutura para avançar para reservas de salão.",
                    "Com o fluxo de balcão validado e endereço 100% confirmado, sua unidade ganha histórico para destravar novas modalidades.",
                    "Campanha de retorno na retirada ativa e reavaliação agendada no portal.",
                    [
                        "Configure 8% de Giftback na retirada local para dias úteis.",
                        "Verifique o retorno dos clientes que leram o QR no balcão.",
                        "Se ampliar lugares sentados no futuro, atualize o formulário no Diagnóstico.",
                    ],
                    "Começar pela retirada com retorno é o caminho mais seguro para lojas que estão estruturando salão.",
                ),
            ],
            "copy_divulgacao_salao": f"Peça para retirar no {nome} pelo iFood e acumule Giftback no balcão!",
            "oferta_giftback_sugerida": "8% de Giftback na retirada local em dias úteis.",
            "diretriz_anti_canibalizacao": "Manter foco em retirada rápida e horários intermediários até confirmação integral da fachada e da estrutura de mesas.",
        }

    # pronto_salao_completo
    return {
        "titulo": f"Playbook Acelerado 1ª Leva Comer Fora — {nome}",
        "objetivo": (
            f"Ativar salão completo, reserva/fila digital e conversão de recorrentes do delivery em {bairro} "
            f"com potencial estimado de +{atendimentos_mes} atendimentos/mês."
        ),
        "fonte_geracao": "deterministic_fallback",
        "prompt_versao": PROMPT_VERSION_PLAYBOOK,
        "fases_macro": fases,
        "checklist": [
            _step(
                "p1_1", 1, fases[0]["titulo"], 2, "Dia 1–2 · Capacidade & Regras",
                "Configurar capacidade de mesas e regras de proteção",
                f"Definir {lugares_alocados} lugares iniciais no Comer Fora (de {lugares_total} totais) e revisar horários com a cozinha.",
                f"Estruturar a cota correta desde o primeiro dia permite absorver novos clientes presenciais em {bairro} sem impactar a velocidade do delivery.",
                "Cota de lugares salva na aba Capacidade & Horários e equipe de cozinha informada.",
                [
                    f"Ajuste a alocação inicial para {lugares_alocados} lugares na aba Capacidade & Horários.",
                    "Ative a trava do pico noturno caso sua sobrecarga noturna se aproxime de 80%.",
                    "Alinhe com a recepção/salão como priorizar check-ins e reservas pelo iFood.",
                ],
                "Deixar uma margem de 15% a 20% do salão livre para público espontâneo evita conflito de mesas.",
            ),
            _step(
                "p1_2", 2, fases[1]["titulo"], 5, "Dia 3–5 · Janelas & Fila Digital",
                "Ativar fila digital e janelas estratégicas de almoço e vale",
                f"Aproveitar os {ociosidade:.0f}% de ociosidade nas tardes e dias úteis com benefícios direcionados.",
                "Converter parte da demanda reprimida em almoços de semana e tardes ociosas aumenta o giro por mesa com custo marginal mínimo.",
                "Janelas de almoço, vale e reserva limitada do fim de semana configuradas.",
                [
                    "Habilite check-in e fila inteligente para o almoço (Ter–Qui 12h–14h30).",
                    "Configure condição atrativa para a janela de vale (15h–18h).",
                    "Limite reservas antecipadas de Sex–Dom conforme capacidade da cozinha.",
                ],
                "Fila digital reduz desistência na porta em dias de movimento sem exigir controle em papel.",
            ),
            _step(
                "p1_3", 3, fases[2]["titulo"], 8, "Dia 6–8 · Salão & QR Code",
                "Instalar material de divulgação no salão (QR Code de mesa)",
                "Exibir QR Code na entrada, balcão e mesas para capturar avaliações e retorno via Giftback.",
                f"Clientes de {bairro} que já visitam o {nome} passam a gerar histórico unificado no ecossistema iFood, destravando campanhas de retenção.",
                "Displays visíveis na entrada e nas mesas + script de apresentação praticado pela equipe.",
                [
                    "Baixe/imprima o Display de Mesa da aba Salão & Giftback.",
                    "Copie a frase pronta para cardápio, balcão ou porta-conta.",
                    "Oriente os atendentes a mencionar o check-in no momento de acolher a mesa.",
                ],
                "Colocar o QR Code visível logo na entrega do cardápio gera muito mais check-ins do que esperar o fechamento da conta.",
            ),
            _step(
                "p1_4", 4, fases[3]["titulo"], 15, "Dia 9–15 · Giftback & Escala",
                "Lançar campanha para recorrentes do delivery e revisar métricas em 30 dias",
                "Impactar compradores fiéis do app com incentivo presencial e auditar retorno + SLA após o primeiro ciclo.",
                f"Com ticket de R$ {ticket:.0f}, transformar apenas 12% dos clientes recorrentes em visitantes de vale gera receita incremental recorrente sem depender de anúncios pagos.",
                "Oferta de Giftback ativa e revisão quinzenal de SLA/retorno registrada.",
                [
                    "Ative a oferta recomendada de Giftback para primeira visita em horário de menor carga.",
                    "Monitore o tempo médio de preparo do delivery após as primeiras duas semanas.",
                    "Reajuste o percentual de mesas conforme o giro observado nos horários calmos.",
                ],
                "Acompanhar SLA de entrega e taxa de retorno juntos garante crescimento lucrativo nos dois canais.",
            ),
        ],
        "copy_divulgacao_salao": (
            f"Agora o {nome} também está no iFood Comer Fora! Faça check-in pelo QR Code da mesa, "
            "evite fila e ganhe Giftback para voltar."
        ),
        "oferta_giftback_sugerida": f"10% de Giftback na primeira visita via Comer Fora (teto R$ {max(15, round(ticket * 0.18)):.0f}).",
        "diretriz_anti_canibalizacao": (
            f"Reserva antecipada limitada a {lugares_alocados} lugares nos horários de maior movimento para preservar o SLA do delivery."
        ),
    }


def enrich_playbook_structure(
    playbook: dict[str, Any] | None,
    restaurante: dict[str, Any],
    eligibility: dict[str, Any],
    simulation: dict[str, Any],
) -> dict[str, Any]:
    """Garante fases macro, por_que_importa, criterio_pronto, passo_a_passo e dica_ouro sem perder progresso salvo."""
    template = _build_deterministic_playbook(restaurante, eligibility, simulation)
    if not isinstance(playbook, dict) or not playbook:
        return template

    existing_items = playbook.get("checklist")
    if isinstance(existing_items, list) and existing_items:
        is_already_rich = (
            isinstance(playbook.get("fases_macro"), list)
            and len(playbook["fases_macro"]) >= 4
            and all(
                isinstance(it, dict)
                and it.get("por_que_importa")
                and it.get("criterio_pronto")
                and isinstance(it.get("passo_a_passo"), list)
                and len(it["passo_a_passo"]) >= 2
                and it.get("dica_ouro")
                for it in existing_items
            )
        )
        if is_already_rich:
            return playbook

    tpl_items = template["checklist"]
    tpl_by_id = {it["id"]: it for it in tpl_items}
    existing_by_id = {}
    existing_by_idx: list[dict[str, Any]] = []
    if isinstance(existing_items, list):
        for it in existing_items:
            if isinstance(it, dict):
                existing_by_idx.append(it)
                if it.get("id"):
                    existing_by_id[str(it["id"])] = it

    merged_checklist: list[dict[str, Any]] = []
    # Se todos os itens existentes têm IDs conhecidos ou <= len(tpl_items), mescla preservando IDs existentes
    used_ids: set[str] = set()
    for idx, ex in enumerate(existing_by_idx):
        ex_id = str(ex.get("id") or f"step_{idx + 1}")
        base = tpl_by_id.get(ex_id) or tpl_items[min(idx, len(tpl_items) - 1)]
        merged_checklist.append(
            {
                **base,
                "id": ex_id,
                "titulo": str(ex.get("titulo") or base["titulo"]),
                "descricao": str(ex.get("descricao") or base["descricao"]),
                "prazo_dias": int(ex.get("prazo_dias") or base["prazo_dias"]),
                "fase_ordem": int(ex.get("fase_ordem") or base["fase_ordem"]),
                "fase_nome": str(ex.get("fase_nome") or base["fase_nome"]),
                "prazo_foco": str(ex.get("prazo_foco") or base["prazo_foco"]),
                "por_que_importa": str(ex.get("por_que_importa") or base["por_que_importa"]),
                "criterio_pronto": str(ex.get("criterio_pronto") or base["criterio_pronto"]),
                "passo_a_passo": (
                    ex["passo_a_passo"]
                    if isinstance(ex.get("passo_a_passo"), list) and ex["passo_a_passo"]
                    else base["passo_a_passo"]
                ),
                "dica_ouro": str(ex.get("dica_ouro") or base["dica_ouro"]),
                "concluido": bool(ex.get("concluido", False)),
            }
        )
        used_ids.add(ex_id)

    # Completa até 4 fases quando havia checklists menores (ex.: planos legados de 2 ou 3 etapas)
    for idx, tpl_item in enumerate(tpl_items):
        if len(merged_checklist) >= len(tpl_items):
            break
        if tpl_item["id"] not in used_ids and not any(
            int(m.get("fase_ordem") or 0) == tpl_item["fase_ordem"] for m in merged_checklist
        ):
            merged_checklist.append(dict(tpl_item))

    if not merged_checklist:
        merged_checklist = [dict(it) for it in tpl_items]

    merged_checklist.sort(key=lambda x: (int(x.get("fase_ordem") or 99), int(x.get("prazo_dias") or 99)))

    return {
        "titulo": str(playbook.get("titulo") or template["titulo"]),
        "objetivo": str(playbook.get("objetivo") or template["objetivo"]),
        "fonte_geracao": str(playbook.get("fonte_geracao") or template["fonte_geracao"]),
        "prompt_versao": str(playbook.get("prompt_versao") or PROMPT_VERSION_PLAYBOOK),
        "fases_macro": playbook.get("fases_macro") or template["fases_macro"],
        "checklist": merged_checklist,
        "copy_divulgacao_salao": str(playbook.get("copy_divulgacao_salao") or template["copy_divulgacao_salao"]),
        "oferta_giftback_sugerida": str(playbook.get("oferta_giftback_sugerida") or template["oferta_giftback_sugerida"]),
        "diretriz_anti_canibalizacao": str(
            playbook.get("diretriz_anti_canibalizacao") or template["diretriz_anti_canibalizacao"]
        ),
    }


def generate_personalized_playbook(
    restaurante: dict[str, Any],
    eligibility: dict[str, Any],
    simulation: dict[str, Any],
    use_ai: bool = True,
) -> dict[str, Any]:
    """Gera playbook operacional personalizado via Vertex AI Gemini + RAG ou fallback determinístico."""
    fallback = _build_deterministic_playbook(restaurante, eligibility, simulation)
    if not use_ai:
        return fallback

    rag_query = (
        f"{eligibility.get('status_elegibilidade')} "
        f"{restaurante.get('categoria_culinaria')} "
        f"risco {eligibility.get('risco_canibalizacao')} "
        f"salao divulgacao {restaurante.get('divulga_no_salao')}"
    )
    rag_docs = retrieve_rag_context(rag_query, restaurante=restaurante, eligibility=eligibility, top_k=4)
    rag_context = [{"id": d["id"], "titulo": d["titulo"], "regra": d["conteudo"]} for d in rag_docs]

    store_facts = {
        "nome_fantasia": restaurante.get("nome_fantasia"),
        "bairro": restaurante.get("bairro"),
        "cidade": restaurante.get("cidade"),
        "uf": restaurante.get("uf"),
        "categoria_culinaria": restaurante.get("categoria_culinaria"),
        "tipo_operacao": restaurante.get("tipo_operacao"),
        "capacidade_lugares": restaurante.get("capacidade_lugares"),
        "pedidos_delivery_mes": restaurante.get("pedidos_delivery_mes"),
        "ticket_medio_delivery": restaurante.get("ticket_medio_delivery"),
        "ociosidade_janela_vales_pct": restaurante.get("ociosidade_janela_vales_pct"),
        "sobrecarga_pico_pct": restaurante.get("sobrecarga_pico_pct"),
        "taxa_cancelamento_pico": restaurante.get("taxa_cancelamento_pico"),
        "nota_media_ifood": restaurante.get("nota_media_ifood"),
        "status_adesao": restaurante.get("status_adesao"),
        "divulga_no_salao": restaurante.get("divulga_no_salao"),
        "status_rollout": restaurante.get("status_rollout"),
    }

    prompt = (
        "Gere um Playbook Operacional do iFood Comer Fora em JSON válido com as chaves exatas:\n"
        '{"titulo": str, "objetivo": str, "copy_divulgacao_salao": str, '
        '"oferta_giftback_sugerida": str, "diretriz_anti_canibalizacao": str, '
        '"checklist": [{"id": str, "fase_ordem": int, "prazo_foco": str, "titulo": str, '
        '"descricao": str, "por_que_importa": str, "criterio_pronto": str, '
        '"passo_a_passo": [str], "dica_ouro": str, "prazo_dias": int}]}\n\n'
        "Mantenha exatamente os IDs das etapas do gabarito: "
        f"{[c['id'] for c in fallback['checklist']]}.\n\n"
        f"<STORE_FACTS>\n{json.dumps(store_facts, ensure_ascii=False)}\n</STORE_FACTS>\n\n"
        f"<ELIGIBILITY_FACTS>\n{json.dumps(eligibility, ensure_ascii=False)}\n</ELIGIBILITY_FACTS>\n\n"
        f"<SIMULATION_FACTS>\n{json.dumps(simulation, ensure_ascii=False)}\n</SIMULATION_FACTS>\n\n"
        f"<RAG_POLICIES>\n{json.dumps(rag_context, ensure_ascii=False)}\n</RAG_POLICIES>"
    )

    ai_result = _call_gemini_json(prompt, system_instruction=PLAYBOOK_SYSTEM_INSTRUCTION)
    if not ai_result or not isinstance(ai_result.get("checklist"), list) or not ai_result["checklist"]:
        return fallback

    tpl_items = fallback["checklist"]
    checklist_clean = []
    for idx, item in enumerate(ai_result["checklist"][:4]):
        if not isinstance(item, dict) or not item.get("titulo"):
            continue
        tpl = tpl_items[min(idx, len(tpl_items) - 1)]
        steps = item.get("passo_a_passo")
        checklist_clean.append(
            {
                "id": str(tpl["id"]),
                "fase_ordem": int(item.get("fase_ordem") or tpl["fase_ordem"]),
                "fase_nome": tpl["fase_nome"],
                "prazo_dias": int(item.get("prazo_dias") or tpl["prazo_dias"]),
                "prazo_foco": str(item.get("prazo_foco") or tpl["prazo_foco"]),
                "titulo": str(item["titulo"]),
                "descricao": str(item.get("descricao") or tpl["descricao"]),
                "por_que_importa": str(item.get("por_que_importa") or tpl["por_que_importa"]),
                "criterio_pronto": str(item.get("criterio_pronto") or tpl["criterio_pronto"]),
                "passo_a_passo": (
                    [str(s) for s in steps[:4] if str(s).strip()]
                    if isinstance(steps, list) and len(steps) >= 2
                    else tpl["passo_a_passo"]
                ),
                "dica_ouro": str(item.get("dica_ouro") or tpl["dica_ouro"]),
                "concluido": False,
            }
        )
    if not checklist_clean:
        return fallback

    raw_ai_playbook = {
        "titulo": str(ai_result.get("titulo") or fallback["titulo"]),
        "objetivo": str(ai_result.get("objetivo") or fallback["objetivo"]),
        "fonte_geracao": "gemini_ai",
        "prompt_versao": PROMPT_VERSION_PLAYBOOK,
        "fases_macro": fallback["fases_macro"],
        "checklist": checklist_clean,
        "copy_divulgacao_salao": str(ai_result.get("copy_divulgacao_salao") or fallback["copy_divulgacao_salao"]),
        "oferta_giftback_sugerida": str(ai_result.get("oferta_giftback_sugerida") or fallback["oferta_giftback_sugerida"]),
        "diretriz_anti_canibalizacao": str(ai_result.get("diretriz_anti_canibalizacao") or fallback["diretriz_anti_canibalizacao"]),
    }
    return enrich_playbook_structure(raw_ai_playbook, restaurante, eligibility, simulation)


def generate_whatsapp_invite_copy(
    restaurante: dict[str, Any],
    eligibility: dict[str, Any],
    enrichment: dict[str, Any],
    use_ai: bool = True,
) -> dict[str, Any]:
    """Gera copy estruturada de convite via WhatsApp API para levar ao diagnóstico."""
    nome = str(restaurante.get("nome_fantasia", "Parceiro"))
    bairro = str(restaurante.get("bairro", "sua região"))
    codigo = str(restaurante.get("codigo_parceiro", "IFD-000"))
    ociosidade = float(restaurante.get("ociosidade_janela_vales_pct", 40) or 40)
    status_eleg = str(eligibility.get("status_elegibilidade", "pronto_salao_completo"))
    lugares = int(restaurante.get("capacidade_lugares", 0) or 0)

    rid_url = restaurante.get("id", codigo)
    diag_url = f"https://comerfora.ifood.com.br/diagnostico?loja={rid_url}"
    if status_eleg == "pronto_gradual_vales":
        template = "comer_fora_convite_gradual_vales_v1"
        msg_fallback = (
            f"Olá, equipe {nome}! Aqui é do iFood Comer Fora. "
            f"Validamos o potencial do seu salão em {bairro} com foco em horários calmos "
            f"({ociosidade:.0f}% de ociosidade) sem concorrer com seu delivery. "
            f"Converse com o Bagzinho (por texto, áudio ou foto) para liberar seu diagnóstico e plano: {diag_url}"
        )
    else:
        template = "comer_fora_convite_1a_leva_v1"
        msg_fallback = (
            f"Olá, equipe {nome}! Seu restaurante em {bairro} ({lugares} lugares identificados) foi "
            f"selecionado para a 1ª leva do iFood Comer Fora. Converse com o Bagzinho por texto, áudio ou "
            f"foto do salão para validar sua elegibilidade e ativar sua loja: {diag_url}"
        )

    fallback = {
        "template_name": template,
        "mensagem": msg_fallback,
        "cta_url_simulada": diag_url,
        "fonte_geracao": "deterministic_fallback",
        "prompt_versao": PROMPT_VERSION_WHATSAPP,
    }

    if not use_ai:
        return fallback

    prompt = (
        "Redija uma mensagem curta e consultiva para disparo via WhatsApp API oficial do iFood Comer Fora "
        "convidando o restaurante para conversar com o Bagzinho e verificar sua elegibilidade.\n"
        'Retorne JSON válido: {"mensagem": str}\n'
        "Regras obrigatórias: máximo 420 caracteres, tom B2B amigável em português do Brasil, mencionar que pode responder "
        f"por texto, áudio ou foto com o Bagzinho, e incluir EXATAMENTE o link:\n{diag_url}\n"
        f"Restaurante: {nome} ({bairro}), categoria={restaurante.get('categoria_culinaria')}, "
        f"elegibilidade={status_eleg}, ociosidade_vales_pct={ociosidade}, "
        f"maps_dine_in={enrichment.get('google_maps', {}).get('dine_in')}."
    )
    ai_res = _call_gemini_json(
        prompt,
        system_instruction="Você redige convites B2B objetivos para restaurantes parceiros do iFood Comer Fora em JSON.",
    )
    if (
        ai_res
        and isinstance(ai_res.get("mensagem"), str)
        and len(ai_res["mensagem"].strip()) >= 40
        and "/diagnostico" in ai_res["mensagem"]
    ):
        return {
            "template_name": template,
            "mensagem": ai_res["mensagem"].strip(),
            "cta_url_simulada": diag_url,
            "fonte_geracao": "gemini_ai",
            "prompt_versao": PROMPT_VERSION_WHATSAPP,
        }
    return fallback
