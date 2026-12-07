-- =============================================================================
-- Ponte Restaurante-iFood (iFood Comer Fora)
-- Schema PostgreSQL 16 (Etapa 1)
-- =============================================================================

CREATE TABLE IF NOT EXISTS pracas (
    id BIGSERIAL PRIMARY KEY,
    codigo VARCHAR(16) NOT NULL UNIQUE,
    cidade VARCHAR(120) NOT NULL,
    uf CHAR(2) NOT NULL,
    regiao VARCHAR(32) NOT NULL,
    status_rollout VARCHAR(24) NOT NULL CHECK (
        status_rollout IN ('ativa', 'em_expansao', 'planejada', 'nao_disponivel')
    ),
    densidade_usuarios_comer_fora NUMERIC(5,2) NOT NULL CHECK (
        densidade_usuarios_comer_fora >= 0 AND densidade_usuarios_comer_fora <= 100
    ),
    meta_usuarios_2028 INTEGER NOT NULL CHECK (meta_usuarios_2028 >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS restaurantes (
    id BIGSERIAL PRIMARY KEY,
    codigo_parceiro VARCHAR(32) NOT NULL UNIQUE,
    nome_fantasia VARCHAR(160) NOT NULL,
    cnpj_sintetico VARCHAR(18) NOT NULL UNIQUE,
    praca_id BIGINT NOT NULL REFERENCES pracas(id),
    bairro VARCHAR(120) NOT NULL,
    endereco_cadastro VARCHAR(240) NOT NULL,
    categoria_culinaria VARCHAR(80) NOT NULL,

    -- Métricas operacionais e de demanda (100% sintéticas)
    ticket_medio_delivery NUMERIC(8,2) NOT NULL CHECK (ticket_medio_delivery > 0),
    pedidos_delivery_mes INTEGER NOT NULL CHECK (pedidos_delivery_mes >= 0),
    nota_media_ifood NUMERIC(3,2) NOT NULL CHECK (nota_media_ifood >= 0 AND nota_media_ifood <= 5),
    taxa_recorrencia_clientes NUMERIC(5,2) NOT NULL CHECK (
        taxa_recorrencia_clientes >= 0 AND taxa_recorrencia_clientes <= 100
    ),
    tempo_preparo_medio_min INTEGER NOT NULL CHECK (tempo_preparo_medio_min > 0),
    taxa_cancelamento_pico NUMERIC(5,2) NOT NULL CHECK (
        taxa_cancelamento_pico >= 0 AND taxa_cancelamento_pico <= 100
    ),
    ociosidade_janela_vales_pct NUMERIC(5,2) NOT NULL CHECK (
        ociosidade_janela_vales_pct >= 0 AND ociosidade_janela_vales_pct <= 100
    ),
    sobrecarga_pico_pct NUMERIC(5,2) NOT NULL CHECK (
        sobrecarga_pico_pct >= 0 AND sobrecarga_pico_pct <= 100
    ),

    -- Estrutura física e operação (separação explícita de dark kitchens)
    tipo_operacao VARCHAR(32) NOT NULL CHECK (
        tipo_operacao IN ('salao_e_delivery', 'so_delivery_com_espaco', 'dark_kitchen', 'balcao_retirada')
    ),
    is_dark_kitchen BOOLEAN NOT NULL,
    possui_espaco_fisico BOOLEAN NOT NULL,
    capacidade_lugares INTEGER NOT NULL CHECK (capacidade_lugares >= 0),
    tem_area_espera BOOLEAN NOT NULL,
    tipo_ponto_comercial VARCHAR(32) NOT NULL CHECK (
        tipo_ponto_comercial IN ('rua_comercial', 'shopping', 'galeria', 'galpao_cozinha', 'residencial_adaptado')
    ),

    -- Sinais de enriquecimento (Google Maps / CNPJ simulados)
    sinais_maps_status VARCHAR(32) NOT NULL CHECK (
        sinais_maps_status IN ('confirmado_salao', 'duvidoso', 'sem_atendimento_local', 'nao_encontrado')
    ),
    maps_nota NUMERIC(3,2) CHECK (maps_nota IS NULL OR (maps_nota >= 0 AND maps_nota <= 5)),
    maps_total_avaliacoes INTEGER NOT NULL DEFAULT 0 CHECK (maps_total_avaliacoes >= 0),
    maps_fotos_salao_detectadas INTEGER NOT NULL DEFAULT 0 CHECK (maps_fotos_salao_detectadas >= 0),
    cnpj_sede_bate_endereco BOOLEAN NOT NULL,

    -- Status no iFood Comer Fora
    status_adesao VARCHAR(16) NOT NULL CHECK (status_adesao IN ('adepto', 'nao_adepto')),
    data_adesao_comer_fora DATE,
    divulga_no_salao BOOLEAN NOT NULL DEFAULT FALSE,
    usa_reserva_fila BOOLEAN NOT NULL DEFAULT FALSE,
    usa_giftback_crm BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ml_qualificacao (
    id BIGSERIAL PRIMARY KEY,
    restaurante_id BIGINT NOT NULL UNIQUE REFERENCES restaurantes(id) ON DELETE CASCADE,
    modelo_versao VARCHAR(64) NOT NULL,
    probabilidade_fit NUMERIC(6,5) NOT NULL CHECK (probabilidade_fit >= 0 AND probabilidade_fit <= 1),
    score_fit NUMERIC(5,2) NOT NULL CHECK (score_fit >= 0 AND score_fit <= 100),
    faixa_prioridade VARCHAR(32) NOT NULL CHECK (
        faixa_prioridade IN ('1a_leva', 'levas_seguintes', 'nao_priorizar_agora', 'ja_adepto')
    ),
    elegivel_regra_negocio BOOLEAN NOT NULL,
    motivo_bloqueio_regra VARCHAR(240),
    risco_canibalizacao VARCHAR(16) NOT NULL CHECK (
        risco_canibalizacao IN ('baixo', 'moderado', 'alto')
    ),
    fatores_explicativos JSONB NOT NULL DEFAULT '[]'::jsonb,
    avaliado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS prospeccao_eventos (
    id BIGSERIAL PRIMARY KEY,
    restaurante_id BIGINT NOT NULL REFERENCES restaurantes(id) ON DELETE CASCADE,
    leva_campanha VARCHAR(64) NOT NULL,
    canal VARCHAR(32) NOT NULL CHECK (
        canal IN ('whatsapp_api', 'portal_parceiro', 'executivo_conta', 'email')
    ),
    status_funil VARCHAR(32) NOT NULL CHECK (
        status_funil IN (
            'elegivel_fila',
            'convite_enviado',
            'convite_lido',
            'diagnostico_iniciado',
            'simulacao_concluida',
            'ativado_comer_fora',
            'recusado',
            'descartado_sem_fit'
        )
    ),
    mensagem_enviada TEXT,
    resposta_parceiro TEXT,
    payload_enriquecimento JSONB NOT NULL DEFAULT '{}'::jsonb,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS planos_operacao_cliente (
    id BIGSERIAL PRIMARY KEY,
    restaurante_id BIGINT NOT NULL UNIQUE REFERENCES restaurantes(id) ON DELETE CASCADE,
    status_elegibilidade VARCHAR(40) NOT NULL CHECK (
        status_elegibilidade IN (
            'pronto_salao_completo',
            'pronto_gradual_vales',
            'somente_fidelizacao_retirada',
            'nao_elegivel_dark_kitchen',
            'aguardando_praca'
        )
    ),
    estagio_plano VARCHAR(40) NOT NULL CHECK (
        estagio_plano IN (
            'diagnostico',
            'preparacao_salao',
            'piloto_janelas_ociosas',
            'operacao_ativa',
            'otimizacao_recorrencia'
        )
    ),
    janelas_recomendadas JSONB NOT NULL DEFAULT '[]'::jsonb,
    alertas_operacionais JSONB NOT NULL DEFAULT '[]'::jsonb,
    playbook_ativo JSONB NOT NULL DEFAULT '{}'::jsonb,
    simulacao_parametros JSONB NOT NULL DEFAULT '{}'::jsonb,
    progresso_pct NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (progresso_pct >= 0 AND progresso_pct <= 100),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS kpis_snapshots (
    id BIGSERIAL PRIMARY KEY,
    data_referencia DATE NOT NULL,
    praca_id BIGINT REFERENCES pracas(id) ON DELETE SET NULL,
    total_restaurantes_base INTEGER NOT NULL CHECK (total_restaurantes_base >= 0),
    total_adeptos INTEGER NOT NULL CHECK (total_adeptos >= 0),
    adeptos_divulgam_salao INTEGER NOT NULL CHECK (adeptos_divulgam_salao >= 0),
    elegiveis_1a_leva INTEGER NOT NULL CHECK (elegiveis_1a_leva >= 0),
    convites_enviados INTEGER NOT NULL CHECK (convites_enviados >= 0),
    simulacoes_concluidas INTEGER NOT NULL CHECK (simulacoes_concluidas >= 0),
    ativacoes_confirmadas INTEGER NOT NULL CHECK (ativacoes_confirmadas >= 0),
    usuarios_ativos_comer_fora_proj INTEGER NOT NULL CHECK (usuarios_ativos_comer_fora_proj >= 0),
    sla_delivery_preservado_pct NUMERIC(5,2) NOT NULL CHECK (
        sla_delivery_preservado_pct >= 0 AND sla_delivery_preservado_pct <= 100
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- Índices Estratégicos
-- =============================================================================
CREATE INDEX IF NOT EXISTS idx_restaurantes_praca_id ON restaurantes(praca_id);
CREATE INDEX IF NOT EXISTS idx_restaurantes_status_adesao ON restaurantes(status_adesao);
CREATE INDEX IF NOT EXISTS idx_restaurantes_is_dark_kitchen ON restaurantes(is_dark_kitchen);
CREATE INDEX IF NOT EXISTS idx_restaurantes_tipo_operacao ON restaurantes(tipo_operacao);
CREATE INDEX IF NOT EXISTS idx_ml_qualificacao_faixa_score ON ml_qualificacao(faixa_prioridade, score_fit DESC);
CREATE INDEX IF NOT EXISTS idx_prospeccao_restaurante_criado ON prospeccao_eventos(restaurante_id, criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_kpis_snapshots_data_praca ON kpis_snapshots(data_referencia, praca_id);

-- =============================================================================
-- Views Analíticas
-- =============================================================================

-- 1) Dataset tabular limpo para treino e inferência no Google Colab (Etapa 2)
CREATE OR REPLACE VIEW vw_dataset_ml AS
SELECT
    r.id AS restaurante_id,
    r.codigo_parceiro,
    r.nome_fantasia,
    r.status_adesao,
    CASE WHEN r.status_adesao = 'adepto' THEN 1 ELSE 0 END AS target_adepto,
    p.codigo AS praca_codigo,
    p.cidade,
    p.uf,
    p.regiao,
    p.status_rollout,
    p.densidade_usuarios_comer_fora,
    r.categoria_culinaria,
    r.ticket_medio_delivery,
    r.pedidos_delivery_mes,
    r.nota_media_ifood,
    r.taxa_recorrencia_clientes,
    r.tempo_preparo_medio_min,
    r.taxa_cancelamento_pico,
    r.ociosidade_janela_vales_pct,
    r.sobrecarga_pico_pct,
    r.tipo_operacao,
    r.is_dark_kitchen,
    r.possui_espaco_fisico,
    r.capacidade_lugares,
    r.tem_area_espera,
    r.tipo_ponto_comercial,
    r.sinais_maps_status,
    COALESCE(r.maps_nota, 0) AS maps_nota,
    r.maps_total_avaliacoes,
    r.maps_fotos_salao_detectadas,
    r.cnpj_sede_bate_endereco,
    r.divulga_no_salao,
    r.usa_reserva_fila,
    r.usa_giftback_crm
FROM restaurantes r
JOIN pracas p ON p.id = r.praca_id;

-- 2) Visão consolidada para o Painel Interno (Vertente A)
CREATE OR REPLACE VIEW vw_painel_interno_resumo AS
SELECT
    r.id AS restaurante_id,
    r.codigo_parceiro,
    r.nome_fantasia,
    r.cnpj_sintetico,
    p.id AS praca_id,
    p.codigo AS praca_codigo,
    p.cidade,
    p.uf,
    p.status_rollout,
    r.bairro,
    r.categoria_culinaria,
    r.status_adesao,
    r.tipo_operacao,
    r.is_dark_kitchen,
    r.possui_espaco_fisico,
    r.capacidade_lugares,
    r.sinais_maps_status,
    r.cnpj_sede_bate_endereco,
    r.ticket_medio_delivery,
    r.pedidos_delivery_mes,
    r.nota_media_ifood,
    r.taxa_recorrencia_clientes,
    r.ociosidade_janela_vales_pct,
    r.sobrecarga_pico_pct,
    r.divulga_no_salao,
    ml.modelo_versao,
    ml.probabilidade_fit,
    ml.score_fit,
    ml.faixa_prioridade,
    ml.elegivel_regra_negocio,
    ml.motivo_bloqueio_regra,
    ml.risco_canibalizacao,
    ml.fatores_explicativos,
    pe.status_funil AS ultimo_status_prospeccao,
    pe.canal AS ultimo_canal_prospeccao,
    pe.leva_campanha AS ultima_leva_campanha,
    pe.criado_em AS ultimo_evento_em,
    pl.status_elegibilidade,
    pl.estagio_plano,
    pl.progresso_pct
FROM restaurantes r
JOIN pracas p ON p.id = r.praca_id
LEFT JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
LEFT JOIN LATERAL (
    SELECT status_funil, canal, leva_campanha, criado_em
    FROM prospeccao_eventos e
    WHERE e.restaurante_id = r.id
    ORDER BY e.criado_em DESC, e.id DESC
    LIMIT 1
) pe ON TRUE
LEFT JOIN planos_operacao_cliente pl ON pl.restaurante_id = r.id;

-- 3) Agregação live de KPIs por praça (anti-distorção nacional)
CREATE OR REPLACE VIEW vw_kpis_por_praca AS
SELECT
    p.id AS praca_id,
    p.codigo AS praca_codigo,
    p.cidade,
    p.uf,
    p.regiao,
    p.status_rollout,
    p.densidade_usuarios_comer_fora,
    p.meta_usuarios_2028,
    COUNT(r.id) AS total_restaurantes,
    COUNT(*) FILTER (WHERE r.status_adesao = 'adepto') AS total_adeptos,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE r.status_adesao = 'adepto') / NULLIF(COUNT(r.id), 0),
        2
    ) AS taxa_adesao_pct,
    COUNT(*) FILTER (WHERE r.status_adesao = 'adepto' AND r.divulga_no_salao) AS adeptos_divulgam_salao,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE r.status_adesao = 'adepto' AND r.divulga_no_salao)
        / NULLIF(COUNT(*) FILTER (WHERE r.status_adesao = 'adepto'), 0),
        2
    ) AS taxa_divulgacao_salao_pct,
    COUNT(*) FILTER (WHERE r.is_dark_kitchen) AS total_dark_kitchens,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE r.is_dark_kitchen) / NULLIF(COUNT(r.id), 0),
        2
    ) AS pct_dark_kitchens,
    COUNT(*) FILTER (WHERE r.status_adesao = 'nao_adepto' AND r.possui_espaco_fisico AND NOT r.is_dark_kitchen) AS nao_adeptos_com_espaco,
    COUNT(*) FILTER (WHERE ml.faixa_prioridade = '1a_leva') AS qualificados_1a_leva,
    ROUND(AVG(ml.score_fit) FILTER (WHERE r.status_adesao = 'nao_adepto'), 2) AS score_medio_nao_adeptos
FROM pracas p
LEFT JOIN restaurantes r ON r.praca_id = p.id
LEFT JOIN ml_qualificacao ml ON ml.restaurante_id = r.id
GROUP BY
    p.id, p.codigo, p.cidade, p.uf, p.regiao,
    p.status_rollout, p.densidade_usuarios_comer_fora, p.meta_usuarios_2028
ORDER BY p.status_rollout, total_restaurantes DESC;

-- =============================================================================
-- CRM Integrado (WhatsApp Inbox, Funil Kanban, Caixa Geral / Minha Caixa)
-- =============================================================================

CREATE TABLE IF NOT EXISTS crm_kanban_stages (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(80) NOT NULL UNIQUE,
    color_hex VARCHAR(16) NOT NULL,
    stage_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS crm_leads (
    id BIGSERIAL PRIMARY KEY,
    restaurante_id BIGINT NOT NULL UNIQUE REFERENCES restaurantes(id) ON DELETE CASCADE,
    telefone_whatsapp VARCHAR(24) NOT NULL UNIQUE,
    stage VARCHAR(80) NOT NULL DEFAULT 'Convite Enviado',
    assigned_operator VARCHAR(120),
    ticket_status VARCHAR(24) NOT NULL DEFAULT 'open' CHECK (
        ticket_status IN ('unassigned', 'open', 'resolved')
    ),
    unread_count INTEGER NOT NULL DEFAULT 0 CHECK (unread_count >= 0),
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes TEXT NOT NULL DEFAULT '',
    last_message TEXT,
    last_message_at TIMESTAMPTZ,
    last_inbound_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS crm_messages (
    id BIGSERIAL PRIMARY KEY,
    restaurante_id BIGINT NOT NULL REFERENCES restaurantes(id) ON DELETE CASCADE,
    direction VARCHAR(16) NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    message_type VARCHAR(24) NOT NULL DEFAULT 'text' CHECK (message_type IN ('text', 'template')),
    template_name VARCHAR(80),
    content TEXT NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'read' CHECK (
        status IN ('sent', 'delivered', 'read', 'failed')
    ),
    operator_name VARCHAR(120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS crm_canned_responses (
    id SERIAL PRIMARY KEY,
    shortcut VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(120) NOT NULL,
    content TEXT NOT NULL,
    category VARCHAR(60) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_crm_leads_operator ON crm_leads(assigned_operator);
CREATE INDEX IF NOT EXISTS idx_crm_leads_stage ON crm_leads(stage);
CREATE INDEX IF NOT EXISTS idx_crm_leads_last_msg ON crm_leads(last_message_at DESC);
CREATE INDEX IF NOT EXISTS idx_crm_messages_rest_created ON crm_messages(restaurante_id, created_at ASC);
