from decimal import Decimal
from database.connection import fetch_all, fetch_one, get_cursor


def listar_saldos_estoque(
    tipo: str | None = None,
    apenas_abaixo_minimo: bool = False,
    apenas_ativos: bool = True,
) -> list[dict]:
    condicoes = []
    params = []

    if apenas_ativos:
        condicoes.append("ativo = TRUE")
    if tipo in ("INSUMO", "PRODUTO"):
        condicoes.append("tipo = %s")
        params.append(tipo)
    if apenas_abaixo_minimo:
        condicoes.append("estoque_atual <= estoque_minimo")

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""

    return fetch_all(
        f"""
        SELECT
            id,
            nome,
            tipo,
            categoria,
            unidade_medida,
            custo_unitario,
            estoque_atual,
            estoque_minimo,
            ROUND((estoque_atual * custo_unitario)::numeric, 2) AS valor_estoque,
            CASE
                WHEN estoque_atual <= 0 THEN 'ZERADO'
                WHEN estoque_atual <= estoque_minimo THEN 'ABAIXO_MINIMO'
                ELSE 'NORMAL'
            END AS situacao
        FROM itens
        {where_sql}
        ORDER BY
            CASE
                WHEN estoque_atual <= 0 THEN 1
                WHEN estoque_atual <= estoque_minimo THEN 2
                ELSE 3
            END,
            tipo,
            nome;
        """,
        tuple(params) if params else None,
    )


def resumo_estoque() -> dict:
    return fetch_one(
        """
        SELECT
            COUNT(*) AS total_itens,
            COUNT(*) FILTER (WHERE estoque_atual <= 0) AS itens_zerados,
            COUNT(*) FILTER (WHERE estoque_atual > 0 AND estoque_atual <= estoque_minimo) AS itens_baixo,
            COALESCE(ROUND(SUM(estoque_atual * custo_unitario)::numeric, 2), 0) AS valor_total
        FROM itens
        WHERE ativo = TRUE;
        """
    )


def listar_movimentacoes(
    item_id: int | None = None,
    origem_modulo: str | None = None,
    tipo_movimento: str | None = None,
    limite: int = 200,
) -> list[dict]:
    condicoes = []
    params = []

    if item_id:
        condicoes.append("m.item_id = %s")
        params.append(item_id)
    if origem_modulo:
        condicoes.append("m.origem_modulo = %s")
        params.append(origem_modulo)
    if tipo_movimento:
        condicoes.append("m.tipo_movimento = %s")
        params.append(tipo_movimento)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    return fetch_all(
        f"""
        SELECT
            m.id,
            m.criado_em,
            i.nome AS item_nome,
            i.unidade_medida,
            m.tipo_movimento,
            m.quantidade,
            m.saldo_anterior,
            m.saldo_posterior,
            m.origem_modulo,
            m.origem_id,
            m.observacao,
            m.usuario_email
        FROM estoque_movimentacoes m
        JOIN itens i ON i.id = m.item_id
        {where_sql}
        ORDER BY m.criado_em DESC, m.id DESC
        LIMIT %s;
        """,
        tuple(params),
    )


def registrar_ajuste_manual(
    item_id: int,
    tipo_movimento: str,
    quantidade: float,
    observacao: str,
    usuario_email: str,
) -> None:
    if tipo_movimento not in ("AJUSTE_ENTRADA", "AJUSTE_SAIDA"):
        raise ValueError("Tipo de ajuste inválido.")

    qtd = Decimal(str(quantidade))
    if qtd <= 0:
        raise ValueError("A quantidade do ajuste deve ser maior que zero.")

    obs_limpa = (observacao or "").strip()
    if len(obs_limpa) < 5:
        raise ValueError("Informe uma justificativa clara (mínimo de 5 caracteres) para auditoria.")

    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            SELECT id, nome, estoque_atual, unidade_medida
            FROM itens
            WHERE id = %s
            FOR UPDATE;
            """,
            (item_id,),
        )
        item = cur.fetchone()
        if not item:
            raise ValueError("Item não encontrado no banco de dados.")

        saldo_anterior = Decimal(str(item["estoque_atual"]))
        if tipo_movimento == "AJUSTE_ENTRADA":
            saldo_posterior = saldo_anterior + qtd
        else:
            saldo_posterior = saldo_anterior - qtd
            if saldo_posterior < 0:
                raise ValueError(
                    f"Saldo insuficiente para '{item['nome']}'. "
                    f"Saldo atual: {saldo_anterior:.3f} {item['unidade_medida']}."
                )

        cur.execute(
            "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
            (saldo_posterior, item_id),
        )
        cur.execute(
            """
            INSERT INTO estoque_movimentacoes (
                item_id, tipo_movimento, quantidade,
                saldo_anterior, saldo_posterior,
                origem_modulo, origem_id, observacao, usuario_email
            )
            VALUES (%s, %s, %s, %s, %s, 'ESTOQUE', NULL, %s, %s);
            """,
            (
                item_id,
                tipo_movimento,
                qtd,
                saldo_anterior,
                saldo_posterior,
                obs_limpa,
                usuario_email,
            ),
        )