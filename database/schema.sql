-- =====================================================================
-- ERP Cafeteria & Confeitaria — Script de Criação do Banco (PostgreSQL)
-- Disciplina: Sistemas de Informação (UFAPE)
-- =====================================================================

-- 1. Usuários autenticados via Google OAuth
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    nome VARCHAR(255) NOT NULL,
    perfil VARCHAR(50) NOT NULL DEFAULT 'OPERADOR',
    ultimo_acesso TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Fornecedores
CREATE TABLE IF NOT EXISTS fornecedores (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    cnpj_cpf VARCHAR(30) UNIQUE,
    telefone VARCHAR(30),
    email VARCHAR(255),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Clientes
CREATE TABLE IF NOT EXISTS clientes (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    cpf_cnpj VARCHAR(30) UNIQUE,
    telefone VARCHAR(30),
    email VARCHAR(255),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Itens (Insumos e Produtos Finais)
CREATE TABLE IF NOT EXISTS itens (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL UNIQUE,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('INSUMO', 'PRODUTO')),
    categoria VARCHAR(100) NOT NULL,
    unidade_medida VARCHAR(20) NOT NULL,
    custo_unitario NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (custo_unitario >= 0),
    preco_venda NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (preco_venda >= 0),
    estoque_atual NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),
    estoque_minimo NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Fichas Técnicas (Receitas: Produto -> Insumos)
CREATE TABLE IF NOT EXISTS fichas_tecnicas (
    id SERIAL PRIMARY KEY,
    produto_id INTEGER NOT NULL REFERENCES itens(id),
    insumo_id INTEGER NOT NULL REFERENCES itens(id),
    quantidade_necessaria NUMERIC(12, 3) NOT NULL CHECK (quantidade_necessaria > 0),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_ficha_produto_insumo UNIQUE (produto_id, insumo_id),
    CONSTRAINT chk_ficha_produto_diferente_insumo CHECK (produto_id <> insumo_id)
);

-- 6. Compras (Cabeçalho)
CREATE TABLE IF NOT EXISTS compras (
    id SERIAL PRIMARY KEY,
    fornecedor_id INTEGER NOT NULL REFERENCES fornecedores(id),
    data_compra TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    valor_total NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'CONCLUIDA' CHECK (status IN ('CONCLUIDA', 'CANCELADA')),
    observacao TEXT,
    usuario_email VARCHAR(255) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Itens da Compra
CREATE TABLE IF NOT EXISTS compra_itens (
    id SERIAL PRIMARY KEY,
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES itens(id),
    quantidade NUMERIC(12, 3) NOT NULL CHECK (quantidade > 0),
    custo_unitario NUMERIC(12, 2) NOT NULL CHECK (custo_unitario >= 0),
    subtotal NUMERIC(12, 2) NOT NULL CHECK (subtotal >= 0)
);

-- 8. Ordens de Produção (Cabeçalho)
CREATE TABLE IF NOT EXISTS ordens_producao (
    id SERIAL PRIMARY KEY,
    produto_id INTEGER NOT NULL REFERENCES itens(id),
    quantidade_produzida NUMERIC(12, 3) NOT NULL CHECK (quantidade_produzida > 0),
    custo_total_estimado NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (custo_total_estimado >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'CONCLUIDA' CHECK (status IN ('CONCLUIDA', 'CANCELADA')),
    observacao TEXT,
    usuario_email VARCHAR(255) NOT NULL,
    data_producao TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Insumos Consumidos na Produção
CREATE TABLE IF NOT EXISTS producao_insumos (
    id SERIAL PRIMARY KEY,
    producao_id INTEGER NOT NULL REFERENCES ordens_producao(id) ON DELETE CASCADE,
    insumo_id INTEGER NOT NULL REFERENCES itens(id),
    quantidade_consumida NUMERIC(12, 3) NOT NULL CHECK (quantidade_consumida > 0),
    custo_unitario_momento NUMERIC(12, 2) NOT NULL CHECK (custo_unitario_momento >= 0)
);

-- 10. Vendas (Cabeçalho)
CREATE TABLE IF NOT EXISTS vendas (
    id SERIAL PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    data_venda TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    valor_total NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    forma_pagamento VARCHAR(20) NOT NULL CHECK (forma_pagamento IN ('PIX', 'DINHEIRO', 'CREDITO', 'DEBITO', 'BOLETO')),
    status VARCHAR(20) NOT NULL DEFAULT 'CONCLUIDA' CHECK (status IN ('CONCLUIDA', 'CANCELADA')),
    observacao TEXT,
    usuario_email VARCHAR(255) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Itens da Venda
CREATE TABLE IF NOT EXISTS venda_itens (
    id SERIAL PRIMARY KEY,
    venda_id INTEGER NOT NULL REFERENCES vendas(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES itens(id),
    quantidade NUMERIC(12, 3) NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(12, 2) NOT NULL CHECK (preco_unitario >= 0),
    custo_unitario_momento NUMERIC(12, 2) NOT NULL CHECK (custo_unitario_momento >= 0),
    subtotal NUMERIC(12, 2) NOT NULL CHECK (subtotal >= 0)
);

-- 12. Movimentações de Estoque (Extrato Imutável / Auditoria)
CREATE TABLE IF NOT EXISTS estoque_movimentacoes (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES itens(id),
    tipo_movimento VARCHAR(30) NOT NULL CHECK (
        tipo_movimento IN (
            'ENTRADA_COMPRA',
            'ENTRADA_PRODUCAO',
            'SAIDA_PRODUCAO',
            'SAIDA_VENDA',
            'AJUSTE_ENTRADA',
            'AJUSTE_SAIDA'
        )
    ),
    quantidade NUMERIC(12, 3) NOT NULL CHECK (quantidade > 0),
    saldo_anterior NUMERIC(12, 3) NOT NULL,
    saldo_posterior NUMERIC(12, 3) NOT NULL,
    origem_modulo VARCHAR(20) NOT NULL CHECK (origem_modulo IN ('COMPRAS', 'PRODUCAO', 'VENDAS', 'ESTOQUE')),
    origem_id INTEGER,
    observacao TEXT,
    usuario_email VARCHAR(255) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. Lançamentos Financeiros (Contas a Pagar, Receber e Fluxo de Caixa)
CREATE TABLE IF NOT EXISTS financeiro_lancamentos (
    id SERIAL PRIMARY KEY,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('RECEITA', 'DESPESA')),
    categoria VARCHAR(100) NOT NULL,
    descricao VARCHAR(200) NOT NULL,
    valor NUMERIC(12, 2) NOT NULL CHECK (valor > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE', 'PAGO', 'CANCELADO')),
    data_vencimento DATE NOT NULL,
    data_pagamento TIMESTAMPTZ,
    forma_pagamento VARCHAR(20),
    origem_modulo VARCHAR(20) NOT NULL CHECK (origem_modulo IN ('COMPRAS', 'VENDAS', 'OPERACIONAL', 'MANUAL')),
    origem_id INTEGER,
    usuario_email VARCHAR(255) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Índices para consultas frequentes de histórico e conciliação
CREATE INDEX IF NOT EXISTS idx_estoque_mov_item ON estoque_movimentacoes (item_id, criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_estoque_mov_origem ON estoque_movimentacoes (origem_modulo, origem_id);
CREATE INDEX IF NOT EXISTS idx_fin_status_venc ON financeiro_lancamentos (status, data_vencimento);
CREATE INDEX IF NOT EXISTS idx_fin_origem ON financeiro_lancamentos (origem_modulo, origem_id);
CREATE INDEX IF NOT EXISTS idx_compras_data ON compras (data_compra DESC);
CREATE INDEX IF NOT EXISTS idx_vendas_data ON vendas (data_venda DESC);
CREATE INDEX IF NOT EXISTS idx_producao_data ON ordens_producao (data_producao DESC);

-- Registro padrão obrigatório para vendas rápidas de balcão
INSERT INTO clientes (nome, cpf_cnpj)
VALUES ('Consumidor Final (Balcão)', '00000000000')
ON CONFLICT (cpf_cnpj) DO NOTHING;