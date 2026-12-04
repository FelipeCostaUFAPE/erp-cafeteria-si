from decimal import Decimal, ROUND_HALF_UP
from database.connection import fetch_all, get_cursor


def _arredondar_moeda(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def simular_producao(produto_id: int, quantidade_produzida: float) -> list[dict]:
    qtd = Decimal(str(quantidade_produzida))
    if qtd <= 0:
        return []

    return fetch_all(
        """
        SELECT
            ft.insumo_id,
            i.nome AS insumo_nome,
            i.unidade_medida,
            ft.quantidade_necessaria AS qtd_por_unidade,
            ROUND((ft.quantidade_necessaria * %s)::numeric, 3) AS qtd_total_necessaria,
            i.estoque_atual,
            ROUND((i.estoque_atual - (ft.quantidade_necessaria * %s))::numeric, 3) AS saldo_pos_producao,
            i.custo_unitario,
            ROUND((ft.quantidade_necessaria * %s * i.custo_unitario)::numeric, 2) AS custo_parcial,
            (i.estoque_atual >= (ft.quantidade_necessaria * %s)) AS estoque_suficiente
        FROM fichas_tecnicas ft
        JOIN itens i ON i.id = ft.insumo_id
        WHERE ft.produto_id = %s
        ORDER BY i.nome;
        """,
        (qtd, qtd, qtd, qtd, produto_id),
    )


def listar_ordens_producao(status: str | None = None, limite: int = 100) -> list[dict]:
    condicoes = []
    params = []

    if status in ("CONCLUIDA", "CANCELADA"):
        condicoes.append("op.status = %s")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    params.append(limite)

    return fetch_all(
        f"""
        SELECT
            op.id,
            op.data_producao,
            op.produto_id,
            p.nome AS produto_nome,
            p.unidade_medida,
            op.quantidade_produzida,
            op.custo_total_estimado,
            op.status,
            op.observacao,
            op.usuario_email
        FROM ordens_producao op
        JOIN itens p ON p.id = op.produto_id
        {where_sql}
        ORDER BY op.data_producao DESC, op.id DESC
        LIMIT %s;
        """,
        tuple(params),
    )


def listar_insumos_ordem(producao_id: int) -> list[dict]:
    return fetch_all(
        """
        SELECT
            pi.id,
            pi.insumo_id,
            i.nome AS insumo_nome,
            i.unidade_medida,
            pi.quantidade_consumida,
            pi.custo_unitario_momento,
            ROUND((pi.quantidade_consumida * pi.custo_unitario_momento)::numeric, 2) AS custo_subtotal
        FROM producao_insumos pi
        JOIN itens i ON i.id = pi.insumo_id
        WHERE pi.producao_id = %s
        ORDER BY i.nome;
        """,
        (producao_id,),
    )


def registrar_ordem_producao(
    produto_id: int,
    quantidade_produzida: float,
    observacao: str,
    usuario_email: str,
) -> int:
    qtd_prod = Decimal(str(quantidade_produzida))
    if qtd_prod <= 0:
        raise ValueError("A quantidade a produzir deve ser maior que zero.")

    obs_limpa = (observacao or "").strip() or None

    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            SELECT id, nome, tipo, ativo, estoque_atual, custo_unitario, unidade_medida
            FROM itens
            WHERE id = %s
            FOR UPDATE;
            """,
            (produto_id,),
        )
        produto = cur.fetchone()
        if not produto or produto["tipo"] != "PRODUTO":
            raise ValueError("Produto final inválido ou não encontrado.")
        if not produto["ativo"]:
            raise ValueError("Este produto está inativo e não pode ser produzido.")

        cur.execute(
            """
            SELECT insumo_id, quantidade_necessaria
            FROM fichas_tecnicas
            WHERE produto_id = %s
            ORDER BY insumo_id;
            """,
            (produto_id,),
        )
        ficha = cur.fetchall()
        if not ficha:
            raise ValueError(
                f"O produto '{produto['nome']}' não possui Ficha Técnica cadastrada. "
                "Cadastre os insumos da receita em 📋 Cadastros antes de produzir."
            )

        insumos_consumo = []
        faltantes = []
        custo_total = Decimal("0.00")

        for linha in ficha:
            cur.execute(
                """
                SELECT id, nome, estoque_atual, custo_unitario, unidade_medida
                FROM itens
                WHERE id = %s
                FOR UPDATE;
                """,
                (linha["insumo_id"],),
            )
            insumo_db = cur.fetchone()
            qtd_consumir = (Decimal(str(linha["quantidade_necessaria"])) * qtd_prod).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
            saldo_ant = Decimal(str(insumo_db["estoque_atual"]))
            custo_unit = Decimal(str(insumo_db["custo_unitario"]))

            if saldo_ant < qtd_consumir:
                faltantes.append(
                    f"{insumo_db['nome']} (precisa de {qtd_consumir:.3f} {insumo_db['unidade_medida']}, "
                    f"disponível: {saldo_ant:.3f})"
                )
            else:
                custo_total += _arredondar_moeda(qtd_consumir * custo_unit)
                insumos_consumo.append(
                    {
                        "insumo_id": insumo_db["id"],
                        "nome": insumo_db["nome"],
                        "qtd_consumir": qtd_consumir,
                        "saldo_anterior": saldo_ant,
                        "saldo_posterior": saldo_ant - qtd_consumir,
                        "custo_unitario": custo_unit,
                    }
                )

        if faltantes:
            raise ValueError("Estoque de insumos insuficiente para produzir este lote: " + "; ".join(faltantes) + ".")

        # 1. Cabeçalho da Ordem de Produção
        cur.execute(
            """
            INSERT INTO ordens_producao (
                produto_id, quantidade_produzida, custo_total_estimado,
                status, observacao, usuario_email
            )
            VALUES (%s, %s, %s, 'CONCLUIDA', %s, %s)
            RETURNING id;
            """,
            (produto_id, qtd_prod, custo_total, obs_limpa, usuario_email),
        )
        producao_id = cur.fetchone()["id"]

        # 2. Baixa dos insumos consumidos
        for ins in insumos_consumo:
            cur.execute(
                """
                INSERT INTO producao_insumos (
                    producao_id, insumo_id, quantidade_consumida, custo_unitario_momento
                )
                VALUES (%s, %s, %s, %s);
                """,
                (producao_id, ins["insumo_id"], ins["qtd_consumir"], ins["custo_unitario"]),
            )
            cur.execute(
                "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
                (ins["saldo_posterior"], ins["insumo_id"]),
            )
            cur.execute(
                """
                INSERT INTO estoque_movimentacoes (
                    item_id, tipo_movimento, quantidade,
                    saldo_anterior, saldo_posterior,
                    origem_modulo, origem_id, observacao, usuario_email
                )
                VALUES (%s, 'SAIDA_PRODUCAO', %s, %s, %s, 'PRODUCAO', %s, %s, %s);
                """,
                (
                    ins["insumo_id"],
                    ins["qtd_consumir"],
                    ins["saldo_anterior"],
                    ins["saldo_posterior"],
                    producao_id,
                    f"Consumo na Ordem de Produção #{producao_id} ({produto['nome']})",
                    usuario_email,
                ),
            )

        # 3. Entrada do produto final no estoque + atualização de custo médio
        saldo_ant_prod = Decimal(str(produto["estoque_atual"]))
        custo_ant_prod = Decimal(str(produto["custo_unitario"]))
        saldo_pos_prod = saldo_ant_prod + qtd_prod
        custo_unit_lote = _arredondar_moeda(custo_total / qtd_prod)

        if saldo_ant_prod > 0 and custo_ant_prod > 0:
            novo_custo_prod = _arredondar_moeda(
                ((saldo_ant_prod * custo_ant_prod) + custo_total) / saldo_pos_prod
            )
        else:
            novo_custo_prod = custo_unit_lote

        cur.execute(
            "UPDATE itens SET estoque_atual = %s, custo_unitario = %s WHERE id = %s;",
            (saldo_pos_prod, novo_custo_prod, produto_id),
        )
        cur.execute(
            """
            INSERT INTO estoque_movimentacoes (
                item_id, tipo_movimento, quantidade,
                saldo_anterior, saldo_posterior,
                origem_modulo, origem_id, observacao, usuario_email
            )
            VALUES (%s, 'ENTRADA_PRODUCAO', %s, %s, %s, 'PRODUCAO', %s, %s, %s);
            """,
            (
                produto_id,
                qtd_prod,
                saldo_ant_prod,
                saldo_pos_prod,
                producao_id,
                f"Entrada referente à Ordem de Produção #{producao_id}",
                usuario_email,
            ),
        )

    return producao_id


def cancelar_ordem_producao(producao_id: int, motivo: str, usuario_email: str) -> None:
    motivo_limpo = (motivo or "").strip()
    if len(motivo_limpo) < 5:
        raise ValueError("Informe o motivo do cancelamento (mínimo de 5 caracteres).")

    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            SELECT id, produto_id, quantidade_produzida, status, observacao
            FROM ordens_producao
            WHERE id = %s
            FOR UPDATE;
            """,
            (producao_id,),
        )
        ordem = cur.fetchone()
        if not ordem:
            raise ValueError("Ordem de produção não encontrada.")
        if ordem["status"] != "CONCLUIDA":
            raise ValueError("Esta ordem de produção já está cancelada.")

        # Verifica se o produto produzido ainda está em estoque para poder estornar
        cur.execute(
            "SELECT id, nome, estoque_atual, unidade_medida FROM itens WHERE id = %s FOR UPDATE;",
            (ordem["produto_id"],),
        )
        prod_db = cur.fetchone()
        qtd_prod = Decimal(str(ordem["quantidade_produzida"]))
        saldo_ant_prod = Decimal(str(prod_db["estoque_atual"]))
        saldo_pos_prod = saldo_ant_prod - qtd_prod

        if saldo_pos_prod < 0:
            raise ValueError(
                f"Não é possível cancelar a Produção #{producao_id}: parte do estoque de '{prod_db['nome']}' "
                f"já foi vendida ou baixada (saldo atual: {saldo_ant_prod:.3f} {prod_db['unidade_medida']})."
            )

        # Estorna a entrada do produto final
        cur.execute(
            "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
            (saldo_pos_prod, prod_db["id"]),
        )
        cur.execute(
            """
            INSERT INTO estoque_movimentacoes (
                item_id, tipo_movimento, quantidade,
                saldo_anterior, saldo_posterior,
                origem_modulo, origem_id, observacao, usuario_email
            )
            VALUES (%s, 'AJUSTE_SAIDA', %s, %s, %s, 'PRODUCAO', %s, %s, %s);
            """,
            (
                prod_db["id"],
                qtd_prod,
                saldo_ant_prod,
                saldo_pos_prod,
                producao_id,
                f"Estorno de produto por cancelamento da Produção #{producao_id}: {motivo_limpo}",
                usuario_email,
            ),
        )

        # Devolve os insumos consumidos ao estoque
        cur.execute(
            "SELECT insumo_id, quantidade_consumida FROM producao_insumos WHERE producao_id = %s ORDER BY insumo_id;",
            (producao_id,),
        )
        insumos_ordem = cur.fetchall()

        for linha in insumos_ordem:
            cur.execute(
                "SELECT id, estoque_atual FROM itens WHERE id = %s FOR UPDATE;",
                (linha["insumo_id"],),
            )
            ins_db = cur.fetchone()
            qtd_devolver = Decimal(str(linha["quantidade_consumida"]))
            saldo_ant_ins = Decimal(str(ins_db["estoque_atual"]))
            saldo_pos_ins = saldo_ant_ins + qtd_devolver

            cur.execute(
                "UPDATE itens SET estoque_atual = %s WHERE id = %s;",
                (saldo_pos_ins, ins_db["id"]),
            )
            cur.execute(
                """
                INSERT INTO estoque_movimentacoes (
                    item_id, tipo_movimento, quantidade,
                    saldo_anterior, saldo_posterior,
                    origem_modulo, origem_id, observacao, usuario_email
                )
                VALUES (%s, 'AJUSTE_ENTRADA', %s, %s, %s, 'PRODUCAO', %s, %s, %s);
                """,
                (
                    ins_db["id"],
                    qtd_devolver,
                    saldo_ant_ins,
                    saldo_pos_ins,
                    producao_id,
                    f"Devolução de insumo por cancelamento da Produção #{producao_id}: {motivo_limpo}",
                    usuario_email,
                ),
            )

        nova_obs = f"{ordem['observacao'] + ' | ' if ordem['observacao'] else ''}CANCELADA: {motivo_limpo}"
        cur.execute(
            "UPDATE ordens_producao SET status = 'CANCELADA', observacao = %s WHERE id = %s;",
            (nova_obs, producao_id),
        )