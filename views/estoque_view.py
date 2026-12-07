import pandas as pd
import streamlit as st
from services import cadastros_service as cad_svc
from services import estoque_service as est_svc
from views.ui_theme import render_page_header


def _set_feedback(mensagem: str) -> None:
    st.session_state["estoque_feedback"] = mensagem


def _exibir_feedback() -> None:
    msg = st.session_state.pop("estoque_feedback", None)
    if msg:
        st.success(msg)


def _formatar_data_hora(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, utc=True).dt.tz_convert("America/Sao_Paulo").dt.strftime("%d/%m/%Y %H:%M")


def _rotulo_situacao(sit: str) -> str:
    if sit == "ZERADO":
        return "🔴 Zerado"
    if sit == "ABAIXO_MINIMO":
        return "🟡 Abaixo do Mínimo"
    return "🟢 Normal"


def _render_posicao_estoque() -> None:
    st.subheader("Posição Atual de Estoque")

    c1, c2 = st.columns([2, 2])
    filtro_tipo = c1.radio("Filtrar por tipo", ["Todos", "INSUMO", "PRODUTO"], horizontal=True)
    apenas_criticos = c2.checkbox("Mostrar apenas itens abaixo do mínimo ou zerados", value=False)

    saldos = est_svc.listar_saldos_estoque(
        tipo=None if filtro_tipo == "Todos" else filtro_tipo,
        apenas_abaixo_minimo=apenas_criticos,
    )

    criticos = [s for s in saldos if s["situacao"] in ("ZERADO", "ABAIXO_MINIMO")]
    if criticos and not apenas_criticos:
        st.warning(f"Atenção: há **{len(criticos)}** item(ns) zerado(s) ou abaixo do estoque mínimo.")

    if not saldos:
        st.info("Nenhum item encontrado para o filtro selecionado.")
        return

    df = pd.DataFrame(saldos)
    df["situacao"] = df["situacao"].apply(_rotulo_situacao)
    df_view = df[
        [
            "situacao",
            "nome",
            "tipo",
            "categoria",
            "estoque_atual",
            "estoque_minimo",
            "unidade_medida",
            "custo_unitario",
            "valor_estoque",
        ]
    ]
    df_view.columns = [
        "Situação",
        "Item",
        "Tipo",
        "Categoria",
        "Estoque Atual",
        "Estoque Mín.",
        "Unid.",
        "Custo Unit. (R$)",
        "Valor em Estoque (R$)",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)


def _render_ajuste_manual(usuario_email: str) -> None:
    st.subheader("Ajuste Manual de Estoque (Inventário / Perdas)")
    st.caption(
        "Use esta tela para registrar quebras, vencimentos, consumo interno ou acertos de contagem física. "
        "Toda movimentação exige justificativa e fica gravada no extrato de auditoria."
    )

    itens = cad_svc.listar_itens(apenas_ativos=True)
    if not itens:
        st.warning("Cadastre itens em 📋 Cadastros antes de realizar ajustes.")
        return

    mapa_itens = {
        f"[{i['tipo']}] {i['nome']} — Saldo atual: {float(i['estoque_atual']):.3f} {i['unidade_medida']}": i
        for i in itens
    }
    item_label = st.selectbox("Selecione o item *", list(mapa_itens.keys()), key="ajuste_item_sel")
    item_sel = mapa_itens[item_label]

    with st.form("form_ajuste_estoque", clear_on_submit=True):
        c1, c2 = st.columns(2)
        tipo_ajuste = c1.selectbox(
            "Tipo de Ajuste *",
            ["AJUSTE_SAIDA", "AJUSTE_ENTRADA"],
            format_func=lambda t: (
                "Saída (Perda / Quebra / Vencimento)" if t == "AJUSTE_SAIDA" else "Entrada (Inventário / Bonificação)"
            ),
        )
        qtd = c2.number_input(
            f"Quantidade ({item_sel['unidade_medida']}) *",
            min_value=0.001,
            value=1.000,
            step=0.500,
            format="%.3f",
        )
        observacao = st.text_input("Justificativa obrigatória * (ex.: Leite vencido descartado / Acerto de contagem)")

        if st.form_submit_button("Registrar Ajuste", type="primary", use_container_width=True):
            try:
                est_svc.registrar_ajuste_manual(
                    item_id=item_sel["id"],
                    tipo_movimento=tipo_ajuste,
                    quantidade=qtd,
                    observacao=observacao,
                    usuario_email=usuario_email,
                )
                _set_feedback(f"Ajuste de estoque registrado para '{item_sel['nome']}'.")
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _render_extrato_movimentacoes() -> None:
    st.subheader("Extrato Imutável de Movimentações")

    itens = cad_svc.listar_itens()
    mapa_itens = {"Todos os itens": None}
    for i in itens:
        mapa_itens[f"[{i['tipo']}] {i['nome']}"] = i["id"]

    c1, c2, c3 = st.columns(3)
    item_filtro = c1.selectbox("Item", list(mapa_itens.keys()))
    origem_filtro = c2.selectbox("Módulo de Origem", ["Todos", "COMPRAS", "PRODUCAO", "VENDAS", "ESTOQUE"])
    tipo_filtro = c3.selectbox(
        "Tipo de Movimento",
        [
            "Todos",
            "ENTRADA_COMPRA",
            "ENTRADA_PRODUCAO",
            "SAIDA_PRODUCAO",
            "SAIDA_VENDA",
            "AJUSTE_ENTRADA",
            "AJUSTE_SAIDA",
        ],
    )

    movs = est_svc.listar_movimentacoes(
        item_id=mapa_itens[item_filtro],
        origem_modulo=None if origem_filtro == "Todos" else origem_filtro,
        tipo_movimento=None if tipo_filtro == "Todos" else tipo_filtro,
    )

    if not movs:
        st.info("Nenhuma movimentação registrada para os filtros selecionados.")
        return

    df = pd.DataFrame(movs)
    df["criado_em"] = _formatar_data_hora(df["criado_em"])
    df["origem_id"] = df["origem_id"].fillna("-").astype(str).str.replace(r"\.0$", "", regex=True)
    df_view = df[
        [
            "id",
            "criado_em",
            "item_nome",
            "tipo_movimento",
            "quantidade",
            "unidade_medida",
            "saldo_anterior",
            "saldo_posterior",
            "origem_modulo",
            "origem_id",
            "observacao",
            "usuario_email",
        ]
    ]
    df_view.columns = [
        "ID",
        "Data/Hora",
        "Item",
        "Movimento",
        "Qtd.",
        "Unid.",
        "Saldo Ant.",
        "Saldo Pós.",
        "Origem",
        "Ref. ID",
        "Observação",
        "Usuário",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)


def render_estoque(usuario_email: str) -> None:
    render_page_header("📦 Estoque", "Monitore saldos em tempo real, itens críticos e extrato auditável de movimentações.", "Inventário")
    _exibir_feedback()

    resumo = est_svc.resumo_estoque()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Itens Ativos", resumo["total_itens"])
    m2.metric("Abaixo do Mínimo", resumo["itens_baixo"])
    m3.metric("Zerados", resumo["itens_zerados"])
    m4.metric("Valor Total em Estoque", f"R$ {float(resumo['valor_total']):.2f}")

    st.divider()
    tab_pos, tab_ajuste, tab_ext = st.tabs(
        ["📊 Posição Atual", "⚖️ Ajuste Manual", "🧾 Extrato de Movimentações"]
    )
    with tab_pos:
        _render_posicao_estoque()
    with tab_ajuste:
        _render_ajuste_manual(usuario_email)
    with tab_ext:
        _render_extrato_movimentacoes()