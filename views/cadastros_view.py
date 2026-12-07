import pandas as pd
import streamlit as st
from services import cadastros_service as svc
from views.ui_theme import render_page_header

UNIDADES = ["un", "kg", "g", "L", "ml", "pct", "cx"]
CATEGORIAS_INSUMO = [
    "Grãos e Café",
    "Laticínios",
    "Farinhas e Secos",
    "Açúcares e Chocolates",
    "Frutas e Recheios",
    "Embalagens",
    "Outros Insumos",
]
CATEGORIAS_PRODUTO = [
    "Cafés e Bebidas Quentes",
    "Bebidas Geladas",
    "Bolos e Tortas",
    "Doces e Sobremesas",
    "Salgados e Lanches",
    "Revenda",
]


def _set_feedback(mensagem: str) -> None:
    st.session_state["cadastros_feedback"] = mensagem


def _exibir_feedback() -> None:
    msg = st.session_state.pop("cadastros_feedback", None)
    if msg:
        st.success(msg)


def _render_tab_fornecedores() -> None:
    st.subheader("Fornecedores")

    fornecedores = svc.listar_fornecedores()
    if fornecedores:
        df = pd.DataFrame(fornecedores)[["id", "nome", "cnpj_cpf", "telefone", "email", "ativo"]]
        df.columns = ["ID", "Nome", "CNPJ/CPF", "Telefone", "E-mail", "Ativo"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum fornecedor cadastrado ainda.")

    col_novo, col_edit = st.columns(2)

    with col_novo:
        with st.expander("➕ Novo Fornecedor", expanded=not bool(fornecedores)):
            with st.form("form_novo_fornecedor", clear_on_submit=True):
                nome = st.text_input("Nome / Razão Social *")
                cnpj_cpf = st.text_input("CNPJ ou CPF")
                telefone = st.text_input("Telefone")
                email = st.text_input("E-mail")
                if st.form_submit_button("Salvar Fornecedor", type="primary", use_container_width=True):
                    try:
                        svc.criar_fornecedor(nome, cnpj_cpf, telefone, email)
                        _set_feedback(f"Fornecedor '{nome.strip()}' cadastrado com sucesso.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with col_edit:
        with st.expander("✏️ Editar ou Excluir Fornecedor"):
            if not fornecedores:
                st.caption("Cadastre um fornecedor primeiro para editar.")
            else:
                opcoes = {f"{f['id']} — {f['nome']}": f for f in fornecedores}
                selecionado = st.selectbox("Selecione o fornecedor", list(opcoes.keys()), key="sel_edit_forn")
                forn = opcoes[selecionado]

                with st.form(f"form_edit_forn_{forn['id']}"):
                    nome_e = st.text_input("Nome / Razão Social *", value=forn["nome"])
                    cnpj_e = st.text_input("CNPJ ou CPF", value=forn["cnpj_cpf"] or "")
                    tel_e = st.text_input("Telefone", value=forn["telefone"] or "")
                    email_e = st.text_input("E-mail", value=forn["email"] or "")
                    ativo_e = st.checkbox("Ativo", value=bool(forn["ativo"]))

                    if st.form_submit_button("Atualizar Fornecedor", type="primary", use_container_width=True):
                        try:
                            svc.atualizar_fornecedor(forn["id"], nome_e, cnpj_e, tel_e, email_e, ativo_e)
                            _set_feedback(f"Fornecedor '{nome_e.strip()}' atualizado.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

                if st.button("🗑️ Excluir Fornecedor", key=f"del_forn_{forn['id']}", use_container_width=True):
                    try:
                        svc.excluir_fornecedor(forn["id"])
                        _set_feedback(f"Fornecedor '{forn['nome']}' excluído.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def _render_tab_clientes() -> None:
    st.subheader("Clientes")

    clientes = svc.listar_clientes()
    if clientes:
        df = pd.DataFrame(clientes)[["id", "nome", "cpf_cnpj", "telefone", "email", "ativo"]]
        df.columns = ["ID", "Nome", "CPF/CNPJ", "Telefone", "E-mail", "Ativo"]
        st.dataframe(df, use_container_width=True, hide_index=True)

    col_novo, col_edit = st.columns(2)

    with col_novo:
        with st.expander("➕ Novo Cliente", expanded=False):
            with st.form("form_novo_cliente", clear_on_submit=True):
                nome = st.text_input("Nome do Cliente *")
                cpf_cnpj = st.text_input("CPF ou CNPJ")
                telefone = st.text_input("Telefone")
                email = st.text_input("E-mail")
                if st.form_submit_button("Salvar Cliente", type="primary", use_container_width=True):
                    try:
                        svc.criar_cliente(nome, cpf_cnpj, telefone, email)
                        _set_feedback(f"Cliente '{nome.strip()}' cadastrado com sucesso.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with col_edit:
        with st.expander("✏️ Editar ou Excluir Cliente"):
            if not clientes:
                st.caption("Nenhum cliente disponível.")
            else:
                opcoes = {f"{c['id']} — {c['nome']}": c for c in clientes}
                selecionado = st.selectbox("Selecione o cliente", list(opcoes.keys()), key="sel_edit_cli")
                cli = opcoes[selecionado]

                with st.form(f"form_edit_cli_{cli['id']}"):
                    nome_e = st.text_input("Nome do Cliente *", value=cli["nome"])
                    cpf_e = st.text_input("CPF ou CNPJ", value=cli["cpf_cnpj"] or "")
                    tel_e = st.text_input("Telefone", value=cli["telefone"] or "")
                    email_e = st.text_input("E-mail", value=cli["email"] or "")
                    ativo_e = st.checkbox("Ativo", value=bool(cli["ativo"]))

                    if st.form_submit_button("Atualizar Cliente", type="primary", use_container_width=True):
                        try:
                            svc.atualizar_cliente(cli["id"], nome_e, cpf_e, tel_e, email_e, ativo_e)
                            _set_feedback(f"Cliente '{nome_e.strip()}' atualizado.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

                if st.button("🗑️ Excluir Cliente", key=f"del_cli_{cli['id']}", use_container_width=True):
                    try:
                        svc.excluir_cliente(cli["id"])
                        _set_feedback(f"Cliente '{cli['nome']}' excluído.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def _render_tab_itens() -> None:
    st.subheader("Insumos e Produtos Finais")
    st.caption(
        "Regra de negócio: novos itens começam com estoque 0. As entradas ocorrem pelos módulos "
        "de Compras, Produção ou Ajuste de Estoque para manter o histórico auditável."
    )

    filtro_tipo = st.radio(
        "Filtrar visualização",
        ["Todos", "INSUMO", "PRODUTO"],
        horizontal=True,
        key="filtro_tipo_itens",
    )
    itens = svc.listar_itens(tipo=None if filtro_tipo == "Todos" else filtro_tipo)

    if itens:
        df = pd.DataFrame(itens)[
            [
                "id",
                "nome",
                "tipo",
                "categoria",
                "unidade_medida",
                "custo_unitario",
                "preco_venda",
                "estoque_atual",
                "estoque_minimo",
                "ativo",
            ]
        ]
        df.columns = [
            "ID",
            "Nome",
            "Tipo",
            "Categoria",
            "Unid.",
            "Custo Unit. (R$)",
            "Preço Venda (R$)",
            "Estoque Atual",
            "Estoque Mín.",
            "Ativo",
        ]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum item cadastrado para este filtro.")

    todos_itens = svc.listar_itens()
    col_novo, col_edit = st.columns(2)

    with col_novo:
        with st.expander("➕ Novo Insumo ou Produto", expanded=not bool(todos_itens)):
            tipo_novo = st.selectbox("Tipo do Item *", ["INSUMO", "PRODUTO"], key="tipo_novo_item")
            categorias = CATEGORIAS_INSUMO if tipo_novo == "INSUMO" else CATEGORIAS_PRODUTO

            with st.form("form_novo_item", clear_on_submit=True):
                nome = st.text_input("Nome do Item * (ex.: Café em Grãos, Bolo de Cenoura)")
                c1, c2 = st.columns(2)
                categoria = c1.selectbox("Categoria *", categorias)
                unidade = c2.selectbox("Unidade de Medida *", UNIDADES)

                c3, c4, c5 = st.columns(3)
                custo = c3.number_input("Custo Unit. (R$)", min_value=0.0, step=0.50, format="%.2f")
                preco = c4.number_input(
                    "Preço Venda (R$)",
                    min_value=0.0,
                    step=0.50,
                    format="%.2f",
                    disabled=(tipo_novo == "INSUMO"),
                )
                est_min = c5.number_input("Estoque Mínimo", min_value=0.0, step=1.0, format="%.3f")

                if st.form_submit_button("Salvar Item", type="primary", use_container_width=True):
                    try:
                        svc.criar_item(nome, tipo_novo, categoria, unidade, custo, preco, est_min)
                        _set_feedback(f"{tipo_novo.capitalize()} '{nome.strip()}' cadastrado com sucesso.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with col_edit:
        with st.expander("✏️ Editar ou Excluir Item"):
            if not todos_itens:
                st.caption("Cadastre um item primeiro para editar.")
            else:
                opcoes = {f"{i['id']} — [{i['tipo']}] {i['nome']}": i for i in todos_itens}
                selecionado = st.selectbox("Selecione o item", list(opcoes.keys()), key="sel_edit_item")
                item = opcoes[selecionado]

                categorias_e = CATEGORIAS_INSUMO if item["tipo"] == "INSUMO" else CATEGORIAS_PRODUTO
                if item["categoria"] not in categorias_e:
                    categorias_e = [item["categoria"]] + categorias_e
                unidades_e = UNIDADES if item["unidade_medida"] in UNIDADES else [item["unidade_medida"]] + UNIDADES

                with st.form(f"form_edit_item_{item['id']}"):
                    nome_e = st.text_input("Nome *", value=item["nome"])
                    c1, c2 = st.columns(2)
                    cat_e = c1.selectbox("Categoria *", categorias_e, index=categorias_e.index(item["categoria"]))
                    un_e = c2.selectbox("Unidade *", unidades_e, index=unidades_e.index(item["unidade_medida"]))

                    c3, c4, c5 = st.columns(3)
                    custo_e = c3.number_input(
                        "Custo Unit. (R$)",
                        min_value=0.0,
                        value=float(item["custo_unitario"]),
                        step=0.50,
                        format="%.2f",
                    )
                    preco_e = c4.number_input(
                        "Preço Venda (R$)",
                        min_value=0.0,
                        value=float(item["preco_venda"]),
                        step=0.50,
                        format="%.2f",
                        disabled=(item["tipo"] == "INSUMO"),
                    )
                    est_min_e = c5.number_input(
                        "Estoque Mínimo",
                        min_value=0.0,
                        value=float(item["estoque_minimo"]),
                        step=1.0,
                        format="%.3f",
                    )
                    ativo_e = st.checkbox("Ativo", value=bool(item["ativo"]))

                    if st.form_submit_button("Atualizar Item", type="primary", use_container_width=True):
                        try:
                            svc.atualizar_item(
                                item["id"],
                                nome_e,
                                item["tipo"],
                                cat_e,
                                un_e,
                                custo_e,
                                preco_e,
                                est_min_e,
                                ativo_e,
                            )
                            _set_feedback(f"Item '{nome_e.strip()}' atualizado.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

                if st.button("🗑️ Excluir Item", key=f"del_item_{item['id']}", use_container_width=True):
                    try:
                        svc.excluir_item(item["id"])
                        _set_feedback(f"Item '{item['nome']}' excluído.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def _render_tab_fichas_tecnicas() -> None:
    st.subheader("Fichas Técnicas (Receitas)")
    st.caption(
        "Defina os insumos consumidos para produzir 1 unidade de cada produto final. "
        "O módulo de Produção usará essa receita para dar baixa automática no estoque."
    )

    produtos = svc.listar_itens(tipo="PRODUTO", apenas_ativos=True)
    insumos = svc.listar_itens(tipo="INSUMO", apenas_ativos=True)

    if not produtos or not insumos:
        st.warning(
            "Cadastre ao menos um **PRODUTO** e um **INSUMO** ativos na aba anterior "
            "para montar as receitas."
        )
        return

    mapa_produtos = {f"{p['nome']} ({p['unidade_medida']})": p for p in produtos}
    prod_label = st.selectbox("Selecione o Produto Final", list(mapa_produtos.keys()), key="sel_prod_ficha")
    produto = mapa_produtos[prod_label]

    ficha = svc.listar_ficha_tecnica(produto["id"])
    custo_receita = sum(float(r["custo_parcial"]) for r in ficha)
    preco_venda = float(produto["preco_venda"])
    margem_valor = preco_venda - custo_receita
    margem_pct = (margem_valor / preco_venda * 100) if preco_venda > 0 else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Custo Estimado da Receita", f"R$ {custo_receita:.2f}")
    m2.metric("Preço de Venda", f"R$ {preco_venda:.2f}")
    m3.metric("Margem Bruta Estimada", f"{margem_pct:.1f}%", delta=f"R$ {margem_valor:.2f}")

    if ficha:
        df = pd.DataFrame(ficha)[
            ["insumo_nome", "quantidade_necessaria", "unidade_medida", "custo_unitario", "custo_parcial"]
        ]
        df.columns = ["Insumo", "Qtd. por Unidade", "Unid.", "Custo Unit. Insumo (R$)", "Custo na Receita (R$)"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Este produto ainda não possui insumos vinculados na ficha técnica.")

    col_add, col_rem = st.columns(2)

    with col_add:
        with st.form(f"form_add_ingrediente_{produto['id']}", clear_on_submit=True):
            st.markdown("**Adicionar / Atualizar Insumo na Receita**")
            mapa_insumos = {
                f"{i['nome']} ({i['unidade_medida']}) — R$ {float(i['custo_unitario']):.2f}": i
                for i in insumos
            }
            ins_label = st.selectbox("Insumo *", list(mapa_insumos.keys()))
            qtd = st.number_input(
                "Quantidade consumida por 1 unidade do produto *",
                min_value=0.001,
                step=0.05,
                format="%.3f",
            )
            if st.form_submit_button("Salvar na Receita", type="primary", use_container_width=True):
                try:
                    insumo = mapa_insumos[ins_label]
                    svc.salvar_ingrediente_ficha(produto["id"], insumo["id"], qtd)
                    _set_feedback(f"Insumo '{insumo['nome']}' salvo na receita de '{produto['nome']}'.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with col_rem:
        st.markdown("**Remover Insumo da Receita**")
        if not ficha:
            st.caption("Nenhum insumo para remover.")
        else:
            mapa_rem = {f"{r['insumo_nome']} ({r['quantidade_necessaria']} {r['unidade_medida']})": r for r in ficha}
            rem_label = st.selectbox("Escolha o insumo", list(mapa_rem.keys()), key=f"sel_rem_{produto['id']}")
            if st.button("🗑️ Remover da Receita", key=f"btn_rem_{produto['id']}", use_container_width=True):
                try:
                    item_ficha = mapa_rem[rem_label]
                    svc.remover_ingrediente_ficha(item_ficha["id"], produto["id"])
                    _set_feedback(f"Insumo '{item_ficha['insumo_nome']}' removido da receita.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


def render_cadastros() -> None:
    render_page_header("📋 Cadastros", "Gerencie fornecedores, clientes, insumos, produtos finais e fichas técnicas.", "Base de Dados")
    _exibir_feedback()

    tab_forn, tab_cli, tab_itens, tab_fichas = st.tabs(
        [
            "🚚 Fornecedores",
            "👥 Clientes",
            "📦 Insumos e Produtos",
            "📖 Fichas Técnicas (Receitas)",
        ]
    )

    with tab_forn:
        _render_tab_fornecedores()
    with tab_cli:
        _render_tab_clientes()
    with tab_itens:
        _render_tab_itens()
    with tab_fichas:
        _render_tab_fichas_tecnicas()