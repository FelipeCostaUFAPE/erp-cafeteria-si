from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from database.connection import fetch_all, get_cursor


def _arredondar_moeda(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def listar_compras(status: str | None = None, limite: int = 100) -> list[dict]:
    condicoes = []
    params = []

    if status in ("CONCLUIDA", "CANCELADA"):
        condicoes.append("c.status = %s")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    return fetch_all(
        f"""
        SELECT
            c.id,
            c.data_compra,
            f.nome AS fornecedor_nome,
            c.valor_total,
            c.status,
            COALESCE(fl.status, '-') AS status_financeiro,
            fl.data_vencimento,
            fl.forma_pagamento,
            c.observacao,
            c.usuario_email
        FROM compras c
        JOIN fornecedores f ON f.id = c.fornecedor_id
        LEFT JOIN financeiro_lancamentos fl
            ON fl.origem_modulo = 'COMPRAS' AND fl.origem_id = c.id
        {where_sql}
        ORDER BY c.data_compra DESC, c.id DESC
        LIMIT %s;
        """,
        tuple(params),
    )


def listar_itens_compra(compra_id: int) -> list[dict]:
    return fetch_all(
        """
        SELECT
            ci.id,
            ci.item_id,
            i.nome AS item_nome,
            i.unidade_medida,
            ci.quantidade,
            ci.custo_unitario,
            ci.subtotal
        FROM compra_itens ci
        JOIN itens i ON i.id = ci.item_id
        WHERE ci.compra_id = %s
        ORDER BY ci.id;
        """,
        (compra_id,),
    )


def registrar_compra(
    fornecedor_id: int,
    itens_carrinho: list[dict],
    data_vencimento: date,
    status_pagamento: str,
    forma_pagamento: str,
    observacao: str,
    usuario_email: str,
) -> int:
    if not itens_carrinho:
        raise ValueError("Adicione pelo menos um item ao carrinho antes de finalizar a compra.")
    if status_pagamento not in ("PENDENTE", "PAGO"):
        raise ValueError("Status financeiro inicial inválido.")

    itens_preparados = []
    valor_total = Decimal("0.00")

    for linha in itens_carrinho:
        qtd = Decimal(str(linha["quantidade"]))
        custo = Decimal(str(linha["custo_unitario"]))
        if qtd <= 0:
            raise ValueError(f"A quantidade de '{linha['nome']}' deve ser maior que zero.")
        if custo < 0:
            raise ValueError(f"O custo unitário de '{linha['nome']}' não pode ser negativo.")

        subtotal = _arredondar_moeda(qtd * custo)
        valor_total += subtotal
        itens_preparados.append(
            {
                "item_id": int(linha["item_id"]),
                "nome": linha["nome"],
                "quantidade": qtd,
                "custo_unitario": _arredondar_moeda(custo),
                "subtotal": subtotal,
            }
        )

    if valor_total <= 0:
        raise ValueError("O valor total da compra deve ser maior que zero para gerar o lançamento financeiro.")

    obs_limpa = (observacao or "").strip() or None

    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id, nome FROM fornecedores WHERE id = %s;", (fornecedor_id,))
        fornecedor = cur.fetchone()
        if not fornecedor:
            raise ValueError("Fornecedor selecionado não encontrado.")

        # 1. Cabeçalho da compra
        cur.execute(
            """
            INSERT INTO compras (
                fornecedor_id, valor_total, status, observacao, usuario_email
            )
            VALUES (%s, %s, 'CONCLUIDA', %s, %s)
            RETURNING id;
            """,
            (fornecedor_id, valor_total, obs_limpa, usuario_email),
        )
        compra_id = cur.fetchone()["id"]

        insumos_atualizados = set()

        # 2. Itens da compra + entrada no estoque + custo médio ponderado
        for item in itens_preparados:
            cur.execute(
                """
                SELECT id, nome, tipo, estoque_atual, custo_unitario
                FROM itens
                WHERE id = %s
                FOR UPDATE;
                """,
                (item["item_id"],),
            )
            item_db = cur.fetchone()
            if not item_db:
                raise ValueError(f"Item ID {item['item_id']} não encontrado.")

            cur.execute(
                """
                INSERT INTO compra_itens (
                    compra_id, item_id, quantidade, custo_unitario, subtotal
                )
                VALUES (%s, %s, %s, %s, %s);
                """,
                (
                    compra_id,
                    item["item_id"],
                    item["quantidade"],
                    item["custo_unitario"],
                    item["subtotal"],
                ),
            )

            saldo_anterior = Decimal(str(item_db["estoque_atual"]))
            custo_atual = Decimal(str(item_db["custo_unitario"]))
            saldo_posterior = saldo_anterior + item["quantidade"]

            if saldo_anterior > 0 and custo_atual > 0:
                novo_custo = _arredondar_moeda(
                    ((saldo_anterior * custo_atual) + (item["quantidade"] * item["custo_unitario"]))
                    / saldo_posterior
                )
            else:
                novo_custo = item["custo_unitario"]

            cur.execute(
                """
                UPDATE itens
                SET estoque_atual = %s, custo_unitario = %s
                WHERE id = %s;
                """,
                (saldo_posterior, novo_custo, item["item_id"]),
            )

            cur.execute(
                """
                INSERT INTO estoque_movimentacoes (
                    item_id, tipo_movimento, quantidade,
                    saldo_anterior, saldo_posterior,
                    origem_modulo, origem_id, observacao, usuario_email
                )
                VALUES (%s, 'ENTRADA_COMPRA', %s, %s, %s, 'COMPRAS', %s, %s, %s);
                """,
                (
                    item["item_id"],
                    item["quantidade"],
                    saldo_anterior,
                    saldo_posterior,
                    compra_id,
                    f"Entrada referente à Compra #{compra_id} ({fornecedor['nome']})",
                    usuario_email,
                ),
            )

            if item_db["tipo"] == "INSUMO":
                insumos_atualizados.add(item["item_id"])

        # 3. Recalcula automaticamente o custo das receitas que usam insumos comprados
        if insumos_atualizados:
            cur.execute(
                """
                SELECT DISTINCT produto_id
                FROM fichas_tecnicas
                WHERE insumo_id = ANY(%s);
                """,
                (list(insumos_atualizados),),
            )
            produtos_afetados = cur.fetchall()
            for prod in produtos_afetados:
                cur.execute(
                    """
                    UPDATE itens
                    SET custo_unitario = COALESCE(
                        (
                            SELECT ROUND(SUM(ft.quantidade_necessaria * ins.custo_unitario)::numeric, 2)
                            FROM fichas_tecnicas ft
                            JOIN itens ins ON ins.id = ft.insumo_id
                            WHERE ft.produto_id = %s
                        ),
                        0
                    )
                    WHERE id = %s AND tipo = 'PRODUTO';
                    """,
                    (prod["produto_id"], prod["produto_id"]),
                )

        # 4. Lançamento automático no Financeiro (Contas a Pagar / Despesa)
        descricao_fin = f"Compra #{compra_id} — {fornecedor['nome']}"[:180]
        cur.execute(
            """
            INSERT INTO financeiro_lancamentos (
                tipo, categoria, descricao, valor, status,
                data_vencimento, data_pagamento, forma_pagamento,
                origem_modulo, origem_id, usuario_email
            )
            VALUES (
                'DESPESA', 'Compra de Insumos', %s, %s, %s,
                %s, CASE WHEN %s = 'PAGO' THEN NOW() ELSE NULL END, %s,
                'COMPRAS', %s, %s
            );
            """,
            (
                descricao_fin,
                valor_total,
                status_pagamento,
                data_vencimento,
                status_pagamento,
                forma_pagamento,
                compra_id,
                usuario_email,
            ),
        )

    return compra_id


def cancelar_compra(compra_id: int, motivo: str, usuario_email: str) -> None:
    motivo_limpo = (motivo or "").strip()
    if len(motivo_limpo) < 5:
        raise ValueError("Informe o motivo do cancelamento (mínimo de 5 caracteres).")

    with get_cursor(commit=True) as cur:
        cur.execute(
            "SELECT id, status, observacao FROM compras WHERE id = %s FOR UPDATE;",
            (compra_id,),
        )
        compra = cur.fetchone()
        if not compra:
            raise ValueError("Compra não encontrada.")
        if compra["status"] != "CONCLUIDA":
            raise ValueError("Esta compra já está cancelada.")

        cur.execute(
            """
            SELECT item_id, quantidade
            FROM compra_itens
            WHERE compra_id = %s;
            """,
            (compra_id,),
        )
        itens_compra = cur.fetchall()

        for linha in itens_compra:
            cur.execute(
                """
                SELECT id, nome, estoque_atual, unidade_medida
                FROM itens
                WHERE id = %s
                FOR UPDATE;
                """,
                (linha["item_id"],),
            )
            item_db = cur.fetchone()
            saldo_anterior = Decimal(str(item_db["estoque_atual"]))
            qtd = Decimal(str(linha["quantidade"]))
            saldo_posterior = saldo_anterior - qtd

            if saldo_posterior < 0:
                raise ValueError(
                    f"Não é possível cancelar a Compra #{compra_id}: o item '{item_db['nome']}' "
                    f"já foi parcialmente consumido (saldo atual: {saldo_anterior:.3f} {item_db['unidade_medida']})."
                )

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
                VALUES (%s, 'AJUSTE_SAIDA', %s, %s, %s, 'COMPRAS', %s, %s, %s);
                """,
                (
                    linha["item_id"],
                    qtd,
                    saldo_anterior,
                    saldo_posterior,
                    compra_id,
                    f"Estorno por cancelamento da Compra #{compra_id}: {motivo_limpo}",
                    usuario_email,
                ),
            )

        nova_obs = f"{compra['observacao'] + ' | ' if compra['observacao'] else ''}CANCELADA: {motivo_limpo}"
        cur.execute(
            "UPDATE compras SET status = 'CANCELADA', observacao = %s WHERE id = %s;",
            (nova_obs, compra_id),
        )
        cur.execute(
            """
            UPDATE financeiro_lancamentos
            SET status = 'CANCELADO'
            WHERE origem_modulo = 'COMPRAS' AND origem_id = %s;
            """,
            (compra_id,),
        )