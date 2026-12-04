from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from database.connection import fetch_all, fetch_one, get_cursor

FORMAS_PAGAMENTO_VALIDAS = ("PIX", "DINHEIRO", "DEBITO", "CREDITO", "BOLETO")


def _arredondar_moeda(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def resumo_financeiro(
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> dict:
    condicoes = ["status <> 'CANCELADO'"]
    params = []

    if data_inicio:
        condicoes.append("data_vencimento >= %s")
        params.append(data_inicio)
    if data_fim:
        condicoes.append("data_vencimento <= %s")
        params.append(data_fim)

    where_sql = f"WHERE {' AND '.join(condicoes)}"

    dados = fetch_one(
        f"""
        SELECT
            COALESCE(SUM(valor) FILTER (WHERE tipo = 'RECEITA' AND status = 'PAGO'), 0) AS receitas_pagas,
            COALESCE(SUM(valor) FILTER (WHERE tipo = 'DESPESA' AND status = 'PAGO'), 0) AS despesas_pagas,
            COALESCE(SUM(valor) FILTER (WHERE tipo = 'RECEITA' AND status = 'PENDENTE'), 0) AS a_receber,
            COALESCE(SUM(valor) FILTER (WHERE tipo = 'DESPESA' AND status = 'PENDENTE'), 0) AS a_pagar,
            COUNT(*) FILTER (WHERE tipo = 'DESPESA' AND status = 'PENDENTE' AND data_vencimento < CURRENT_DATE) AS pagar_vencidas,
            COUNT(*) FILTER (WHERE tipo = 'RECEITA' AND status = 'PENDENTE' AND data_vencimento < CURRENT_DATE) AS receber_vencidas
        FROM financeiro_lancamentos
        {where_sql};
        """,
        tuple(params) if params else None,
    )

    rec_pagas = Decimal(str(dados["receitas_pagas"]))
    desp_pagas = Decimal(str(dados["despesas_pagas"]))
    a_receber = Decimal(str(dados["a_receber"]))
    a_pagar = Decimal(str(dados["a_pagar"]))

    dados["saldo_realizado"] = rec_pagas - desp_pagas
    dados["saldo_projetado"] = dados["saldo_realizado"] + a_receber - a_pagar
    return dados


def listar_lancamentos(
    tipo: str | None = None,
    status: str | None = None,
    origem_modulo: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    limite: int = 300,
) -> list[dict]:
    condicoes = []
    params = []

    if tipo in ("RECEITA", "DESPESA"):
        condicoes.append("tipo = %s")
        params.append(tipo)
    if status in ("PENDENTE", "PAGO", "CANCELADO"):
        condicoes.append("status = %s")
        params.append(status)
    if origem_modulo in ("COMPRAS", "VENDAS", "OPERACIONAL", "MANUAL"):
        condicoes.append("origem_modulo = %s")
        params.append(origem_modulo)
    if data_inicio:
        condicoes.append("data_vencimento >= %s")
        params.append(data_inicio)
    if data_fim:
        condicoes.append("data_vencimento <= %s")
        params.append(data_fim)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    return fetch_all(
        f"""
        SELECT
            id,
            tipo,
            categoria,
            descricao,
            valor,
            status,
            data_vencimento,
            data_pagamento,
            forma_pagamento,
            origem_modulo,
            origem_id,
            usuario_email,
            criado_em
        FROM financeiro_lancamentos
        {where_sql}
        ORDER BY data_vencimento DESC, id DESC
        LIMIT %s;
        """,
        tuple(params),
    )


def resumo_por_categoria(
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict]:
    condicoes = ["status <> 'CANCELADO'"]
    params = []

    if data_inicio:
        condicoes.append("data_vencimento >= %s")
        params.append(data_inicio)
    if data_fim:
        condicoes.append("data_vencimento <= %s")
        params.append(data_fim)

    where_sql = f"WHERE {' AND '.join(condicoes)}"

    return fetch_all(
        f"""
        SELECT
            categoria,
            tipo,
            ROUND(SUM(valor)::numeric, 2) AS total
        FROM financeiro_lancamentos
        {where_sql}
        GROUP BY categoria, tipo
        ORDER BY total DESC;
        """,
        tuple(params) if params else None,
    )


def criar_lancamento_manual(
    tipo: str,
    categoria: str,
    descricao: str,
    valor: float,
    status: str,
    data_vencimento: date,
    forma_pagamento: str,
    origem_modulo: str,
    usuario_email: str,
) -> int:
    if tipo not in ("RECEITA", "DESPESA"):
        raise ValueError("Tipo de lançamento inválido.")
    if status not in ("PENDENTE", "PAGO"):
        raise ValueError("Status inicial inválido.")
    if origem_modulo not in ("MANUAL", "OPERACIONAL"):
        raise ValueError("Origem inválida para lançamento manual.")
    if forma_pagamento not in FORMAS_PAGAMENTO_VALIDAS:
        raise ValueError("Forma de pagamento inválida.")

    cat_limpa = (categoria or "").strip()
    desc_limpa = (descricao or "").strip()
    if not cat_limpa:
        raise ValueError("Informe a categoria do lançamento.")
    if len(desc_limpa) < 3:
        raise ValueError("Informe uma descrição válida (mínimo de 3 caracteres).")

    val_dec = _arredondar_moeda(Decimal(str(valor)))
    if val_dec <= 0:
        raise ValueError("O valor do lançamento deve ser maior que zero.")

    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO financeiro_lancamentos (
                tipo, categoria, descricao, valor, status,
                data_vencimento, data_pagamento, forma_pagamento,
                origem_modulo, origem_id, usuario_email
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, CASE WHEN %s = 'PAGO' THEN NOW() ELSE NULL END, %s,
                %s, NULL, %s
            )
            RETURNING id;
            """,
            (
                tipo,
                cat_limpa,
                desc_limpa[:180],
                val_dec,
                status,
                data_vencimento,
                status,
                forma_pagamento,
                origem_modulo,
                usuario_email,
            ),
        )
        return cur.fetchone()["id"]


def dar_baixa_lancamento(lancamento_id: int, forma_pagamento: str) -> None:
    if forma_pagamento not in FORMAS_PAGAMENTO_VALIDAS:
        raise ValueError("Forma de pagamento inválida.")

    with get_cursor(commit=True) as cur:
        cur.execute(
            "SELECT id, status FROM financeiro_lancamentos WHERE id = %s FOR UPDATE;",
            (lancamento_id,),
        )
        lanc = cur.fetchone()
        if not lanc:
            raise ValueError("Lançamento financeiro não encontrado.")
        if lanc["status"] != "PENDENTE":
            raise ValueError("Apenas lançamentos com status PENDENTE podem receber baixa.")

        cur.execute(
            """
            UPDATE financeiro_lancamentos
            SET status = 'PAGO', data_pagamento = NOW(), forma_pagamento = %s
            WHERE id = %s;
            """,
            (forma_pagamento, lancamento_id),
        )


def cancelar_lancamento_manual(lancamento_id: int) -> None:
    with get_cursor(commit=True) as cur:
        cur.execute(
            "SELECT id, status, origem_modulo, origem_id FROM financeiro_lancamentos WHERE id = %s FOR UPDATE;",
            (lancamento_id,),
        )
        lanc = cur.fetchone()
        if not lanc:
            raise ValueError("Lançamento não encontrado.")
        if lanc["status"] == "CANCELADO":
            raise ValueError("Este lançamento já está cancelado.")
        if lanc["origem_modulo"] in ("COMPRAS", "VENDAS"):
            raise ValueError(
                f"Este lançamento foi gerado automaticamente pelo módulo {lanc['origem_modulo']} "
                f"(Ref. #{lanc['origem_id']}). Para manter o Estoque e o Caixa sincronizados, "
                f"faça o estorno diretamente na tela de {lanc['origem_modulo'].capitalize()}."
            )

        cur.execute(
            "UPDATE financeiro_lancamentos SET status = 'CANCELADO' WHERE id = %s;",
            (lancamento_id,),
        )


def resumo_painel_executivo() -> dict:
    return fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM vendas WHERE status = 'CONCLUIDA') AS total_vendas,
            (SELECT COALESCE(SUM(valor_total), 0) FROM vendas WHERE status = 'CONCLUIDA') AS faturamento_vendas,
            (SELECT COUNT(*) FROM compras WHERE status = 'CONCLUIDA') AS total_compras,
            (SELECT COUNT(*) FROM ordens_producao WHERE status = 'CONCLUIDA') AS total_producoes,
            (SELECT COUNT(*) FROM itens WHERE ativo = TRUE AND estoque_atual <= estoque_minimo) AS itens_alerta_estoque,
            (SELECT COALESCE(SUM(valor) FILTER (WHERE tipo = 'RECEITA' AND status = 'PAGO'), 0)
                  - COALESCE(SUM(valor) FILTER (WHERE tipo = 'DESPESA' AND status = 'PAGO'), 0)
             FROM financeiro_lancamentos) AS saldo_caixa,
            (SELECT COALESCE(SUM(valor), 0) FROM financeiro_lancamentos WHERE tipo = 'RECEITA' AND status = 'PENDENTE') AS contas_a_receber,
            (SELECT COALESCE(SUM(valor), 0) FROM financeiro_lancamentos WHERE tipo = 'DESPESA' AND status = 'PENDENTE') AS contas_a_pagar;
        """
    )