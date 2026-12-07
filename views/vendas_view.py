from datetime import date
import pandas as pd
import streamlit as st
from services import cadastros_service as cad_svc
from services import vendas_service as vend_svc
from views.ui_theme import render_page_header

FORMAS_PAGAMENTO = ["PIX", "DINHEIRO", "DEBITO", "CREDITO", "BOLETO"]


def _set_feedback(mensagem: str, ultima_venda_id: int | None = None) -> None:
    st.session_state["vendas_feedback"] = mensagem
    if ultima_venda_id is not None:
        st.session_state["ultima_venda_id"] = ultima_venda_id


def _exibir_feedback() -> None:
    msg = st.session_state.pop("vendas_feedback", None)
    if msg:
        st.success(msg)

    ultima_id = st.session_state.get("ultima_venda_id")
    if ultima_id:
        comprovante = vend_svc.gerar_comprovante_texto(ultima_id)
        st.download_button(
            label=f"🧾 Baixar Comprovante da Venda #{ultima_id} (.txt)",
            data=comprovante.encode("utf-8"),
            file_name=f"comprovante_venda_{ultima_id}.txt",
            mime="text/plain",
            key=f"dl_ultima_venda_{ultima_id}",
        )


def _formatar_data_hora(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, utc=True).dt.tz_convert("America/Sao_Paulo").dt.strftime("%d/%m/%Y %H:%M")


def _render_nova_venda(usuario_email: str) -> None:
    st.subheader("Registrar Nova Venda (Balcão / Encomenda)")
    st.caption(
        "Ao concluir, o sistema baixa automaticamente os produtos do Estoque, registra o custo no momento "
        "da venda (para análise de margem) e gera a receita no Financeiro."
    )

    clientes = cad_svc.listar_clientes(apenas_ativos=True)
    produtos = cad_svc.listar_itens(tipo="PRODUTO", apenas_ativos=True)

    if not clientes or not produtos:
        st.warning("Cadastre ao menos um **Cliente** e um **Produto Final** ativos em 📋 Cadastros.")
        return

    if "carrinho_venda" not in st.session_state:
        st.session_state["carrinho_venda"] = []

    mapa_cli = {c["nome"]: c for c in clientes}
    nomes_cli = list(mapa_cli.keys())
    idx_padrao = next(
        (idx for idx, c in enumerate(clientes) if c.get("cpf_cnpj") == "00000000000"),
        0,
    )
    cli_label = st.selectbox("Cliente *", nomes_cli, index=idx_padrao, key="venda_cliente_sel")
    cliente = mapa_cli[cli_label]

    st.markdown("#### 1. Adicionar Produtos ao Carrinho")
    mapa_prod = {
        f"{p['nome']} — R$ {float(p['preco_venda']):.2f} (Disp.: {float(p['estoque_atual']):.3f} {p['unidade_medida']})": p
        for p in produtos
    }
    prod_label = st.selectbox("Produto *", list(mapa_prod.keys()), key="venda_prod_sel")
    prod_sel = mapa_prod[prod_label]
    disp = float(prod_sel["estoque_atual"])

    if disp <= 0:
        st.warning(
            f"**{prod_sel['nome']}** está com estoque zerado. "
            "Produza um lote em **🧁 Produção (Operacional)** ou registre uma entrada antes de vender."
        )

    c1, c2, c3 = st.columns([2, 2, 1.5])
    qtd = c1.number_input(
        f"Quantidade ({prod_sel['unidade_medida']}) *",
        min_value=0.001,
        value=min(1.000, disp) if disp > 0 else 1.000,
        step=1.000,
        format="%.3f",
        key=f"venda_qtd_{prod_sel['id']}",
    )
    preco_unit = c2.number_input(
        "Preço Unitário (R$) *",
        min_value=0.01,
        value=max(float(prod_sel["preco_venda"]), 0.01),
        step=0.50,
        format="%.2f",
        key=f"venda_preco_{prod_sel['id']}",
    )
    c3.markdown("<br>", unsafe_allow_html=True)
    if c3.button("➕ Adicionar", use_container_width=True, disabled=(disp <= 0)):
        carrinho = st.session_state["carrinho_venda"]
        if any(linha["item_id"] == prod_sel["id"] for linha in carrinho):
            st.warning("Este produto já está no carrinho. Remova-o abaixo caso queira alterar a quantidade.")
        elif qtd > disp:
            st.error(f"Quantidade acima do saldo disponível ({disp:.3f} {prod_sel['unidade_medida']}).")
        else:
            carrinho.append(
                {
                    "item_id": prod_sel["id"],
                    "nome": prod_sel["nome"],
                    "unidade_medida": prod_sel["unidade_medida"],
                    "quantidade": qtd,
                    "preco_unitario": preco_unit,
                    "subtotal": round(qtd * preco_unit, 2),
                }
            )
            st.rerun()

    st.divider()
    st.markdown("#### 2. Itens no Carrinho")
    carrinho = st.session_state["carrinho_venda"]

    if not carrinho:
        st.info("Carrinho vazio. Adicione os produtos vendidos acima.")
        return

    df_cart = pd.DataFrame(carrinho)[["nome", "quantidade", "unidade_medida", "preco_unitario", "subtotal"]]
    df_cart.columns = ["Produto", "Quantidade", "Unid.", "Preço Unit. (R$)", "Subtotal (R$)"]
    st.dataframe(df_cart, use_container_width=True, hide_index=True)

    total_venda = sum(linha["subtotal"] for linha in carrinho)
    col_rem, col_limpar, col_total = st.columns([2, 1.2, 1.5])

    with col_rem:
        nomes_cart = [f"{idx + 1}. {l['nome']}" for idx, l in enumerate(carrinho)]
        rem_sel = st.selectbox("Remover item do carrinho", nomes_cart, key="venda_rem_sel")
        if st.button("🗑️ Remover selecionado", use_container_width=True):
            carrinho.pop(nomes_cart.index(rem_sel))
            st.rerun()

    with col_limpar:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Limpar Carrinho", use_container_width=True):
            st.session_state["carrinho_venda"] = []
            st.rerun()

    with col_total:
        st.metric("Total da Venda", f"R$ {total_venda:.2f}")

    st.divider()
    st.markdown("#### 3. Pagamento e Finalização")

    with st.form("form_finalizar_venda"):
        f1, f2, f3 = st.columns(3)
        forma_pag = f1.selectbox("Forma de Pagamento *", FORMAS_PAGAMENTO)
        status_pag = f2.selectbox(
            "Situação no Financeiro *",
            ["PAGO", "PENDENTE"],
            format_func=lambda s: "Recebido na Hora (Pago)" if s == "PAGO" else "A Receber (Pendente)",
        )
        vencimento = f3.date_input("Data de Vencimento / Recebimento *", value=date.today())
        observacao = st.text_input("Observação (opcional — ex.: Pedido para viagem / Encomenda)")

        if st.form_submit_button("✅ Finalizar Venda", type="primary", use_container_width=True):
            try:
                venda_id = vend_svc.registrar_venda(
                    cliente_id=cliente["id"],
                    itens_carrinho=carrinho,
                    forma_pagamento=forma_pag,
                    status_pagamento=status_pag,
                    data_vencimento=vencimento,
                    observacao=observacao,
                    usuario_email=usuario_email,
                )
                st.session_state["carrinho_venda"] = []
                _set_feedback(
                    f"Venda #{venda_id} registrada com sucesso! Estoque baixado e receita lançada no Financeiro.",
                    ultima_venda_id=venda_id,
                )
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _render_historico_vendas(usuario_email: str) -> None:
    st.subheader("Histórico de Vendas")

    filtro = st.radio("Filtrar por status", ["Todas", "CONCLUIDA", "CANCELADA"], horizontal=True, key="filtro_vendas")
    vendas = vend_svc.listar_vendas(status=None if filtro == "Todas" else filtro)

    if not vendas:
        st.info("Nenhuma venda registrada para este filtro.")
        return

    df = pd.DataFrame(vendas)
    df["data_venda"] = _formatar_data_hora(df["data_venda"])
    df["data_vencimento"] = pd.to_datetime(df["data_vencimento"], errors="coerce").dt.strftime("%d/%m/%Y").fillna("-")
    df_view = df[
        [
            "id",
            "data_venda",
            "cliente_nome",
            "valor_total",
            "forma_pagamento",
            "status",
            "status_financeiro",
            "data_vencimento",
            "usuario_email",
        ]
    ]
    df_view.columns = [
        "ID",
        "Data/Hora",
        "Cliente",
        "Total (R$)",
        "Pagamento",
        "Status Venda",
        "Financeiro",
        "Vencimento",
        "Atendente",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### Detalhes, Comprovante e Estorno")

    mapa_v = {
        f"Venda #{v['id']} — {v['cliente_nome']} — R$ {float(v['valor_total']):.2f} [{v['status']}]": v
        for v in vendas
    }
    v_label = st.selectbox("Selecione uma venda para inspecionar", list(mapa_v.keys()))
    v_sel = mapa_v[v_label]

    itens_v = vend_svc.listar_itens_venda(v_sel["id"])
    if itens_v:
        lucro_total = sum(float(i["lucro_bruto"]) for i in itens_v)
        receita_total = float(v_sel["valor_total"])
        margem_pct = (lucro_total / receita_total * 100) if receita_total > 0 else 0.0

        c1, c2, c3 = st.columns(3)
        c1.metric("Valor da Venda", f"R$ {receita_total:.2f}")
        c2.metric("Lucro Bruto Estimado", f"R$ {lucro_total:.2f}")
        c3.metric("Margem Bruta", f"{margem_pct:.1f}%")

        df_it = pd.DataFrame(itens_v)[
            [
                "item_nome",
                "quantidade",
                "unidade_medida",
                "preco_unitario",
                "custo_unitario_momento",
                "subtotal",
                "lucro_bruto",
            ]
        ]
        df_it.columns = [
            "Produto",
            "Qtd.",
            "Unid.",
            "Preço Unit. (R$)",
            "Custo na Venda (R$)",
            "Subtotal (R$)",
            "Lucro Bruto (R$)",
        ]
        st.dataframe(df_it, use_container_width=True, hide_index=True)

    if v_sel["observacao"]:
        st.caption(f"Observação: {v_sel['observacao']}")

    comprovante_txt = vend_svc.gerar_comprovante_texto(v_sel["id"])
    st.download_button(
        label=f"🧾 Baixar Comprovante da Venda #{v_sel['id']} (.txt)",
        data=comprovante_txt.encode("utf-8"),
        file_name=f"comprovante_venda_{v_sel['id']}.txt",
        mime="text/plain",
        key=f"dl_hist_venda_{v_sel['id']}",
    )

    if v_sel["status"] == "CONCLUIDA":
        with st.expander("⚠️ Cancelar Venda (Devolver Produtos ao Estoque e Cancelar Receita)"):
            st.caption("O cancelamento devolve os produtos vendidos ao estoque e marca o lançamento financeiro como CANCELADO.")
            with st.form(f"form_cancelar_venda_{v_sel['id']}"):
                motivo = st.text_input("Motivo do cancelamento *")
                if st.form_submit_button("Confirmar Cancelamento", type="primary"):
                    try:
                        vend_svc.cancelar_venda(v_sel["id"], motivo, usuario_email)
                        _set_feedback(f"Venda #{v_sel['id']} cancelada com estorno no Estoque e Financeiro.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def render_vendas(usuario_email: str) -> None:
    render_page_header("🛍️ Vendas", "Registre pedidos, emita comprovantes e integre automaticamente estoque e receitas.", "Frente Comercial")
    _exibir_feedback()

    tab_nova, tab_hist = st.tabs(["🛒 Nova Venda", "📜 Histórico e Comprovantes"])
    with tab_nova:
        _render_nova_venda(usuario_email)
    with tab_hist:
        _render_historico_vendas(usuario_email)