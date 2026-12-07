from datetime import date
import pandas as pd
import streamlit as st
from services import cadastros_service as cad_svc
from services import compras_service as comp_svc
from views.ui_theme import render_page_header

FORMAS_PAGAMENTO = ["PIX", "BOLETO", "DINHEIRO", "DEBITO", "CREDITO"]


def _set_feedback(mensagem: str) -> None:
    st.session_state["compras_feedback"] = mensagem


def _exibir_feedback() -> None:
    msg = st.session_state.pop("compras_feedback", None)
    if msg:
        st.success(msg)


def _formatar_data_hora(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, utc=True).dt.tz_convert("America/Sao_Paulo").dt.strftime("%d/%m/%Y %H:%M")


def _render_nova_compra(usuario_email: str) -> None:
    st.subheader("Registrar Nova Compra")
    st.caption(
        "Ao finalizar, o sistema registra a compra, dá entrada no Estoque, atualiza o "
        "custo médio dos insumos (e receitas vinculadas) e lança a despesa no Financeiro."
    )

    fornecedores = cad_svc.listar_fornecedores(apenas_ativos=True)
    itens = cad_svc.listar_itens(apenas_ativos=True)

    if not fornecedores or not itens:
        st.warning("Cadastre ao menos um **Fornecedor** e um **Item (Insumo/Produto)** ativos em 📋 Cadastros.")
        return

    if "carrinho_compra" not in st.session_state:
        st.session_state["carrinho_compra"] = []

    mapa_forn = {f"{f['nome']}": f for f in fornecedores}
    forn_label = st.selectbox("Fornecedor *", list(mapa_forn.keys()), key="compra_fornecedor")
    fornecedor = mapa_forn[forn_label]

    st.markdown("#### 1. Adicionar Itens ao Carrinho")
    mapa_itens = {
        f"[{i['tipo']}] {i['nome']} ({i['unidade_medida']}) — Estoque: {float(i['estoque_atual']):.3f}": i
        for i in itens
    }
    item_label = st.selectbox("Selecione o item *", list(mapa_itens.keys()), key="compra_item_sel")
    item_sel = mapa_itens[item_label]

    c1, c2, c3 = st.columns([2, 2, 1.5])
    qtd = c1.number_input(
        f"Quantidade ({item_sel['unidade_medida']}) *",
        min_value=0.001,
        value=1.000,
        step=1.000,
        format="%.3f",
        key=f"compra_qtd_{item_sel['id']}",
    )
    custo_unit = c2.number_input(
        "Custo Unitário (R$) *",
        min_value=0.01,
        value=max(float(item_sel["custo_unitario"]), 0.01),
        step=0.50,
        format="%.2f",
        key=f"compra_custo_{item_sel['id']}",
    )
    c3.markdown("<br>", unsafe_allow_html=True)
    if c3.button("➕ Adicionar", use_container_width=True):
        carrinho = st.session_state["carrinho_compra"]
        if any(linha["item_id"] == item_sel["id"] for linha in carrinho):
            st.warning("Este item já está no carrinho. Remova-o abaixo se quiser alterar quantidade ou custo.")
        else:
            carrinho.append(
                {
                    "item_id": item_sel["id"],
                    "nome": item_sel["nome"],
                    "unidade_medida": item_sel["unidade_medida"],
                    "quantidade": qtd,
                    "custo_unitario": custo_unit,
                    "subtotal": round(qtd * custo_unit, 2),
                }
            )
            st.rerun()

    st.divider()
    st.markdown("#### 2. Itens no Carrinho")
    carrinho = st.session_state["carrinho_compra"]

    if not carrinho:
        st.info("O carrinho de compra está vazio. Adicione um ou mais itens acima.")
        return

    df_cart = pd.DataFrame(carrinho)[["nome", "quantidade", "unidade_medida", "custo_unitario", "subtotal"]]
    df_cart.columns = ["Item", "Quantidade", "Unid.", "Custo Unit. (R$)", "Subtotal (R$)"]
    st.dataframe(df_cart, use_container_width=True, hide_index=True)

    total_compra = sum(linha["subtotal"] for linha in carrinho)
    col_rem, col_limpar, col_total = st.columns([2, 1.2, 1.5])

    with col_rem:
        nomes_cart = [f"{idx + 1}. {l['nome']}" for idx, l in enumerate(carrinho)]
        rem_sel = st.selectbox("Remover item do carrinho", nomes_cart, key="compra_rem_sel")
        if st.button("🗑️ Remover selecionado", use_container_width=True):
            idx_rem = nomes_cart.index(rem_sel)
            carrinho.pop(idx_rem)
            st.rerun()

    with col_limpar:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Limpar Carrinho", use_container_width=True):
            st.session_state["carrinho_compra"] = []
            st.rerun()

    with col_total:
        st.metric("Valor Total da Compra", f"R$ {total_compra:.2f}")

    st.divider()
    st.markdown("#### 3. Dados Financeiros e Confirmação")

    with st.form("form_finalizar_compra"):
        f1, f2, f3 = st.columns(3)
        status_pag = f1.selectbox(
            "Situação no Financeiro *",
            ["PENDENTE", "PAGO"],
            format_func=lambda s: "Pendente (Conta a Pagar)" if s == "PENDENTE" else "Pago (Baixa Imediata)",
        )
        forma_pag = f2.selectbox("Forma de Pagamento *", FORMAS_PAGAMENTO)
        vencimento = f3.date_input("Data de Vencimento *", value=date.today())
        observacao = st.text_input("Observação / Nº Nota Fiscal (opcional)")

        if st.form_submit_button("✅ Finalizar Compra", type="primary", use_container_width=True):
            try:
                compra_id = comp_svc.registrar_compra(
                    fornecedor_id=fornecedor["id"],
                    itens_carrinho=carrinho,
                    data_vencimento=vencimento,
                    status_pagamento=status_pag,
                    forma_pagamento=forma_pag,
                    observacao=observacao,
                    usuario_email=usuario_email,
                )
                st.session_state["carrinho_compra"] = []
                _set_feedback(
                    f"Compra #{compra_id} registrada com sucesso! Estoque atualizado e despesa lançada no Financeiro."
                )
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _render_historico_compras(usuario_email: str) -> None:
    st.subheader("Histórico de Compras")

    filtro = st.radio("Filtrar por status", ["Todas", "CONCLUIDA", "CANCELADA"], horizontal=True)
    compras = comp_svc.listar_compras(status=None if filtro == "Todas" else filtro)

    if not compras:
        st.info("Nenhuma compra registrada para este filtro.")
        return

    df = pd.DataFrame(compras)
    df["data_compra"] = _formatar_data_hora(df["data_compra"])
    df["data_vencimento"] = pd.to_datetime(df["data_vencimento"]).dt.strftime("%d/%m/%Y")
    df_view = df[
        [
            "id",
            "data_compra",
            "fornecedor_nome",
            "valor_total",
            "status",
            "status_financeiro",
            "data_vencimento",
            "forma_pagamento",
            "usuario_email",
        ]
    ]
    df_view.columns = [
        "ID",
        "Data/Hora",
        "Fornecedor",
        "Total (R$)",
        "Status Compra",
        "Financeiro",
        "Vencimento",
        "Pagamento",
        "Responsável",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### Detalhes e Estorno de Compra")

    mapa_comp = {
        f"Compra #{c['id']} — {c['fornecedor_nome']} — R$ {float(c['valor_total']):.2f} [{c['status']}]": c
        for c in compras
    }
    comp_label = st.selectbox("Selecione uma compra para inspecionar", list(mapa_comp.keys()))
    comp_sel = mapa_comp[comp_label]

    itens_comp = comp_svc.listar_itens_compra(comp_sel["id"])
    if itens_comp:
        df_it = pd.DataFrame(itens_comp)[["item_nome", "quantidade", "unidade_medida", "custo_unitario", "subtotal"]]
        df_it.columns = ["Item", "Quantidade", "Unid.", "Custo Unit. (R$)", "Subtotal (R$)"]
        st.dataframe(df_it, use_container_width=True, hide_index=True)

    if comp_sel["observacao"]:
        st.caption(f"Observação: {comp_sel['observacao']}")

    if comp_sel["status"] == "CONCLUIDA":
        with st.expander("⚠️ Cancelar Compra (Estornar Estoque e Financeiro)"):
            st.caption(
                "O cancelamento reverte a entrada no estoque e cancela o lançamento no Financeiro. "
                "Só é permitido se os insumos ainda estiverem disponíveis em saldo."
            )
            with st.form(f"form_cancelar_compra_{comp_sel['id']}"):
                motivo = st.text_input("Motivo do cancelamento *")
                if st.form_submit_button("Confirmar Cancelamento", type="primary"):
                    try:
                        comp_svc.cancelar_compra(comp_sel["id"], motivo, usuario_email)
                        _set_feedback(f"Compra #{comp_sel['id']} cancelada com estorno no Estoque e Financeiro.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def render_compras(usuario_email: str) -> None:
    render_page_header("🛒 Compras", "Registre aquisições com entrada automática no estoque, recálculo de custo e conta a pagar.", "Suprimentos")
    _exibir_feedback()

    tab_nova, tab_hist = st.tabs(["➕ Nova Compra", "📜 Histórico e Estornos"])
    with tab_nova:
        _render_nova_compra(usuario_email)
    with tab_hist:
        _render_historico_compras(usuario_email)