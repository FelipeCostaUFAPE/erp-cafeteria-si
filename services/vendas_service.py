from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from database.connection import fetch_all, fetch_one, get_cursor

FORMAS_PAGAMENTO_VALIDAS = ("PIX", "DINHEIRO", "CREDITO", "DEBITO", "BOLETO")


def _arredondar_moeda(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def listar_vendas(status: str | None = None, limite: int = 100) -> list[dict]:
    condicoes = []
    params = []

    if status in ("CONCLUIDA", "CANCELADA"):
        condicoes.append("v.status = %s")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    return fetch_all(
        f"""
        SELECT
            v.id,
            v.data_venda,
            c.nome AS cliente_nome,
            v.valor_total,
            v.forma_pagamento,
            v.status,
            COALESCE(fl.status, '-') AS status_financeiro,
            fl.data_vencimento,
            v.observacao,
            v.usuario_email
        FROM vendas v
        JOIN clientes c ON c.id = v.cliente_id
        LEFT JOIN financeiro_lancamentos fl
            ON fl.origem_modulo = 'VENDAS' AND fl.origem_id = v.id
        {where_sql}
        ORDER BY v.data_venda DESC, v.id DESC
        LIMIT %s;
        """,
        tuple(params),
    )


def obter_venda_detalhada(venda_id: int) -> dict | None:
    venda = fetch_one(
        """
        SELECT
            v.id,
            v.data_venda,
            c.nome AS cliente_nome,
            c.cpf_cnpj AS cliente_documento,
            v.valor_total,
            v.forma_pagamento,
            v.status,
            COALESCE(fl.status, '-') AS status_financeiro,
            fl.data_vencimento,
            v.observacao,
            v.usuario_email
        FROM vendas v
        JOIN clientes c ON c.id = v.cliente_id
        LEFT JOIN financeiro_lancamentos fl
            ON fl.origem_modulo = 'VENDAS' AND fl.origem_id = v.id
        WHERE v.id = %s;
        """,
        (venda_id,),
    )
    if not venda:
        return None
    venda["itens"] = listar_itens_venda(venda_id)
    return venda


def listar_itens_venda(venda_id: int) -> list[dict]:
    return fetch_all(
        """
        SELECT
            vi.id,
            vi.item_id,
            i.nome AS item_nome,
            i.unidade_medida,
            vi.quantidade,
            vi.preco_unitario,
            vi.custo_unitario_momento,
            vi.subtotal,
            ROUND((vi.subtotal - (vi.quantidade * vi.custo_unitario_momento))::numeric, 2) AS lucro_bruto
        FROM venda_itens vi
        JOIN itens i ON i.id = vi.item_id
        WHERE vi.venda_id = %s
        ORDER BY vi.id;
        """,
        (venda_id,),
    )


def gerar_comprovante_texto(venda_id: int) -> str:
    venda = obter_venda_detalhada(venda_id)
    if not venda:
        return "Venda não encontrada."

    data_fmt = venda["data_venda"].strftime("%d/%m/%Y %H:%M") if venda["data_venda"] else "-"
    linhas = [
        "==========================================",
        "        ERP CAFETERIA & CONFEITARIA       ",
        "           COMPROVANTE DE VENDA           ",
        "==========================================",
        f"Venda Nº: {venda['id']}",
        f"Data/Hora (UTC): {data_fmt}",
        f"Cliente: {venda['cliente_nome']}",
        f"Forma de Pagamento: {venda['forma_pagamento']} ({venda['status_financeiro']})",
        f"Status: {venda['status']}",
        "------------------------------------------",
        "ITENS:",
    ]

    for item in venda["itens"]:
        linhas.append(
            f"- {item['item_nome']} | {float(item['quantidade']):.3f} {item['unidade_medida']} "
            f"x R$ {float(item['preco_unitario']):.2f} = R$ {float(item['subtotal']):.2f}"
        )

    linhas.extend(
        [
            "------------------------------------------",
            f"VALOR TOTAL: R$ {float(venda['valor_total']):.2f}",
            f"Atendente: {venda['usuario_email']}",
        ]
    )
    if venda["observacao"]:
        linhas.append(f"Obs.: {venda['observacao']}")
    linhas.append("==========================================")
    return "\n".join(linhas)


def registrar_venda(
    cliente_id: int,
    itens_carrinho: list[dict],
    forma_pagamento: str,
    status_pagamento: str,
    data_vencimento: date,
    observacao: str,
    usuario_email: str,
) -> int:
    if not itens_carrinho:
        raise ValueError("Adicione pelo menos um produto ao carrinho antes de finalizar a venda.")
    if forma_pagamento not in FORMAS_PAGAMENTO_VALIDAS:
        raise ValueError("Forma de pagamento inválida.")
    if status_pagamento not in ("PAGO", "PENDENTE"):
        raise ValueError("Status financeiro inicial inválido.")

    itens_preparados = []
    valor_total = Decimal("0.00")

    for linha in itens_carrinho:
        qtd = Decimal(str(linha["quantidade"]))
        preco = Decimal(str(linha["preco_unitario"]))
        if qtd <= 0:
            raise ValueError(f"A quantidade de '{linha['nome']}' deve ser maior que zero.")
        if preco < 0:
            raise ValueError(f"O preço unitário de '{linha['nome']}' não pode ser negativo.")

        subtotal = _arredondar_moeda(qtd * preco)
        valor_total += subtotal
        itens_preparados.append(
            {
                "item_id": int(linha["item_id"]),
                "nome": linha["nome"],
                "quantidade": qtd,
                "preco_unitario": _arredondar_moeda(preco),
                "subtotal": subtotal,
            }
        )

    if valor_total <= 0:
        raise ValueError("O valor total da venda deve ser maior que zero.")

    obs_limpa = (observacao or "").strip() or None

    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id, nome FROM clientes WHERE id = %s;", (cliente_id,))
        cliente = cur.fetchone()
        if not cliente:
            raise ValueError("Cliente selecionado não encontrado.")

        # 1. Cabeçalho da venda
        cur.execute(
            """
            INSERT INTO vendas (
                cliente_id, valor_total, forma_pagamento, status, observacao, usuario_email
            )
            VALUES (%s, %s, %s, 'CONCLUIDA', %s, %s)
            RETURNING id;
            """,
            (cliente_id, valor_total, forma_pagamento, obs_limpa, usuario_email),
        )
        venda_id = cur.fetchone()["id"]

        # 2. Validação e baixa de estoque + gravação dos itens
        for item in sorted(itens_preparados, key=lambda x: x["item_id"]):
            cur.execute(
                """
                SELECT id, nome, tipo, estoque_atual, custo_unitario, unidade_medida
                FROM itens
                WHERE id = %s
                FOR UPDATE;
                """,
                (item["item_id"],),
            )
            item_db = cur.fetchone()
            if not item_db or item_db["tipo"] != "PRODUTO":
                raise ValueError(f"Produto '{item['nome']}' inválido para venda.")

            saldo_anterior = Decimal(str(item_db["estoque_atual"]))
            custo_momento = Decimal(str(item_db["custo_unitario"]))
            saldo_posterior = saldo_anterior - item["quantidade"]

            if saldo_posterior < 0:
                raise ValueError(
                    f"Estoque insuficiente para '{item_db['nome']}'. "
                    f"Disponível: {saldo_anterior:.3f} {item_db['unidade_medida']}."
                )

            cur.execute(
                """
                INSERT INTO venda_itens (
                    venda_id, item_id, quantidade,
                    preco_unitario, custo_unitario_momento, subtotal
                )
                VALUES (%s, %s, %s, %s, %s, %s);
                """,
                (
                    venda_id,
                    item["item_id"],
                    item["quantidade"],
                    item["preco_unitario"],
                    custo_momento,
                    item["subtotal"],
                ),
            )

            cur.execute(
                "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
                (saldo_posterior, item["item_id"]),
            )
            cur.execute(
                """
                INSERT INTO estoque_movimentacoes (
                    item_id, tipo_movimento, quantidade,
                    saldo_anterior, saldo_posterior,
                    origem_modulo, origem_id, observacao, usuario_email
                )
                VALUES (%s, 'SAIDA_VENDA', %s, %s, %s, 'VENDAS', %s, %s, %s);
                """,
                (
                    item["item_id"],
                    item["quantidade"],
                    saldo_anterior,
                    saldo_posterior,
                    venda_id,
                    f"Saída referente à Venda #{venda_id} ({cliente['nome']})",
                    usuario_email,
                ),
            )

        # 3. Lançamento automático de Receita no Financeiro
        descricao_fin = f"Venda #{venda_id} — {cliente['nome']}"[:180]
        cur.execute(
            """
            INSERT INTO financeiro_lancamentos (
                tipo, categoria, descricao, valor, status,
                data_vencimento, data_pagamento, forma_pagamento,
                origem_modulo, origem_id, usuario_email
            )
            VALUES (
                'RECEITA', 'Venda de Produtos', %s, %s, %s,
                %s, CASE WHEN %s = 'PAGO' THEN NOW() ELSE NULL END, %s,
                'VENDAS', %s, %s
            );
            """,
            (
                descricao_fin,
                valor_total,
                status_pagamento,
                data_vencimento,
                status_pagamento,
                forma_pagamento,
                venda_id,
                usuario_email,
            ),
        )

    return venda_id


def cancelar_venda(venda_id: int, motivo: str, usuario_email: str) -> None:
    motivo_limpo = (motivo or "").strip()
    if len(motivo_limpo) < 5:
        raise ValueError("Informe o motivo do cancelamento (mínimo de 5 caracteres).")

    with get_cursor(commit=True) as cur:
        cur.execute(
            "SELECT id, status, observacao FROM vendas WHERE id = %s FOR UPDATE;",
            (venda_id,),
        )
        venda = cur.fetchone()
        if not venda:
            raise ValueError("Venda não encontrada.")
        if venda["status"] != "CONCLUIDA":
            raise ValueError("Esta venda já está cancelada.")

        cur.execute(
            "SELECT item_id, quantidade FROM venda_itens WHERE venda_id = %s ORDER BY item_id;",
            (venda_id,),
        )
        itens_venda = cur.fetchall()

        for linha in itens_venda:
            cur.execute(
                "SELECT id, estoque_atual FROM itens WHERE id = %s FOR UPDATE;",
                (linha["item_id"],),
            )
            item_db = cur.fetchone()
            qtd_devolver = Decimal(str(linha["quantidade"]))
            saldo_anterior = Decimal(str(item_db["estoque_atual"]))
            saldo_posterior = saldo_anterior + qtd_devolver

            cur.execute(
                "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
                (saldo_posterior, linha["item_id"]),
            )
            cur.execute(
                """
                INSERT INTO estoque_movimentacoes (
                    item_id, tipo_movimento, quantidade,
                    saldo_anterior, saldo_posterior,
                    origem_modulo, origem_id, observacao, usuario_email
                )
                VALUES (%s, 'AJUSTE_ENTRADA', %s, %s, %s, 'VENDAS', %s, %s, %s);
                """,
                (
                    linha["item_id"],
                    qtd_devolver,
                    saldo_anterior,
                    saldo_posterior,
                    venda_id,
                    f"Devolução por cancelamento da Venda #{venda_id}: {motivo_limpo}",
                    usuario_email,
                ),
            )

        nova_obs = f"{venda['observacao'] + ' | ' if venda['observacao'] else ''}CANCELADA: {motivo_limpo}"
        cur.execute(
            "UPDATE vendas SET status = 'CANCELADA', observacao = %s WHERE id = %s;",
            (nova_obs, venda_id),
        )
        cur.execute(
            """
            UPDATE financeiro_lancamentos
            SET status = 'CANCELADO'
            WHERE origem_modulo = 'VENDAS' AND origem_id = %s;
            """,
            (venda_id,),
        )