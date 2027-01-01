-- Migração 0001: esquema inicial do Sistema Vendas (o banco da versão 0.1.0).
-- Não edite este arquivo: mudanças no banco entram em um novo script (0002_...sql).
-- Valores monetários são INTEGER em centavos (RNF06): nunca ponto flutuante.
-- Datas são TEXT no formato ISO 'AAAA-MM-DD', que ordena e compara corretamente.

CREATE TABLE IF NOT EXISTS clientes (
    id          INTEGER PRIMARY KEY,
    nome        TEXT    NOT NULL CHECK (length(trim(nome)) > 0),
    telefone    TEXT    NOT NULL DEFAULT '',
    endereco    TEXT    NOT NULL DEFAULT '',
    tamanhos    TEXT    NOT NULL DEFAULT '',
    ativo       INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    criado_em   TEXT    NOT NULL DEFAULT (date('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS produtos (
    id                    INTEGER PRIMARY KEY,
    nome                  TEXT    NOT NULL CHECK (length(trim(nome)) > 0),
    categoria             TEXT    NOT NULL DEFAULT '',
    tamanho               TEXT    NOT NULL DEFAULT '',
    cor                   TEXT    NOT NULL DEFAULT '',
    preco_custo_centavos  INTEGER NOT NULL DEFAULT 0 CHECK (preco_custo_centavos >= 0),
    preco_venda_centavos  INTEGER NOT NULL CHECK (preco_venda_centavos >= 0),
    estoque_atual         INTEGER NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),   -- RN02
    estoque_minimo        INTEGER NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo                 INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1))
);

CREATE TABLE IF NOT EXISTS vendas (
    id                 INTEGER PRIMARY KEY,
    cliente_id         INTEGER NOT NULL REFERENCES clientes (id),
    data               TEXT    NOT NULL,
    tipo               TEXT    NOT NULL CHECK (tipo IN ('avista', 'fiado')),
    desconto_centavos  INTEGER NOT NULL DEFAULT 0 CHECK (desconto_centavos >= 0),
    status             TEXT    NOT NULL DEFAULT 'confirmada' CHECK (status IN ('confirmada', 'cancelada')),
    observacao         TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS itens_venda (
    id                       INTEGER PRIMARY KEY,
    venda_id                 INTEGER NOT NULL REFERENCES vendas (id),
    produto_id               INTEGER NOT NULL REFERENCES produtos (id),
    quantidade               INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario_centavos  INTEGER NOT NULL CHECK (preco_unitario_centavos >= 0)  -- RN03: preço congelado
);

CREATE TABLE IF NOT EXISTS pagamentos (
    id              INTEGER PRIMARY KEY,
    venda_id        INTEGER NOT NULL REFERENCES vendas (id),
    data            TEXT    NOT NULL,
    valor_centavos  INTEGER NOT NULL CHECK (valor_centavos > 0)
);

CREATE TABLE IF NOT EXISTS movimentos_estoque (
    id          INTEGER PRIMARY KEY,
    produto_id  INTEGER NOT NULL REFERENCES produtos (id),
    data        TEXT    NOT NULL,
    tipo        TEXT    NOT NULL CHECK (tipo IN ('entrada', 'venda', 'devolucao', 'ajuste')),
    quantidade  INTEGER NOT NULL CHECK (quantidade <> 0),   -- positivo entra, negativo sai
    origem      TEXT    NOT NULL DEFAULT '',                -- RN12
    venda_id    INTEGER REFERENCES vendas (id)
);

CREATE TABLE IF NOT EXISTS categorias_gasto (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(nome)) > 0)
);

CREATE TABLE IF NOT EXISTS gastos (
    id              INTEGER PRIMARY KEY,
    categoria_id    INTEGER NOT NULL REFERENCES categorias_gasto (id),
    data            TEXT    NOT NULL,
    descricao       TEXT    NOT NULL DEFAULT '',
    valor_centavos  INTEGER NOT NULL CHECK (valor_centavos > 0)
);

CREATE INDEX IF NOT EXISTS ix_vendas_data        ON vendas (data);
CREATE INDEX IF NOT EXISTS ix_vendas_cliente     ON vendas (cliente_id);
CREATE INDEX IF NOT EXISTS ix_itens_venda        ON itens_venda (venda_id);
CREATE INDEX IF NOT EXISTS ix_pagamentos_venda   ON pagamentos (venda_id);
CREATE INDEX IF NOT EXISTS ix_movimentos_produto ON movimentos_estoque (produto_id);
CREATE INDEX IF NOT EXISTS ix_gastos_data        ON gastos (data);

-- Totais calculados de cada venda. O saldo devedor nunca é guardado: é derivado (RN06).
CREATE VIEW IF NOT EXISTS v_vendas AS
SELECT
    v.id,
    v.cliente_id,
    c.nome AS cliente_nome,
    v.data,
    v.tipo,
    v.desconto_centavos,
    v.status,
    v.observacao,
    COALESCE((SELECT SUM(i.quantidade * i.preco_unitario_centavos)
              FROM itens_venda i WHERE i.venda_id = v.id), 0) AS subtotal_centavos,
    COALESCE((SELECT SUM(i.quantidade * i.preco_unitario_centavos)
              FROM itens_venda i WHERE i.venda_id = v.id), 0) - v.desconto_centavos AS total_centavos,
    COALESCE((SELECT SUM(p.valor_centavos)
              FROM pagamentos p WHERE p.venda_id = v.id), 0) AS pago_centavos
FROM vendas v
JOIN clientes c ON c.id = v.cliente_id;

INSERT OR IGNORE INTO categorias_gasto (nome) VALUES
    ('Mercadoria'), ('Embalagem'), ('Material de escritório'), ('Combustível'), ('Outros');
