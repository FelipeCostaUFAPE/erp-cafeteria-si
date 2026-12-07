import pandas as pd
import streamlit as st
from services import cadastros_service as cad_svc
from services import producao_service as prod_svc
from views.ui_theme import render_page_header


def _set_feedback(mensagem: str) -> None:
    st.session_state["producao_feedback"] = mensagem


def _exibir_feedback() -> None:
    msg = st.session_state.pop("producao_feedback", None)
    if msg:
        st.success(msg)


def _formatar_data_hora(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, utc=True).dt.tz_convert("America/Sao_Paulo").dt.strftime("%d/%m/%Y %H:%M")


def _render_nova_producao(usuario_email: str) -> None:
    st.subheader("Registrar Ordem de Produção (Lote)")
    st.caption(
        "Selecione o produto final e a quantidade do lote. O sistema calcula automaticamente os insumos "
        "da Ficha Técnica, verifica disponibilidade e executa a baixa e entrada no Estoque em conjunto."
    )

    produtos = cad_svc.listar_itens(tipo="PRODUTO", apenas_ativos=True)
    if not produtos:
        st.warning("Cadastre ao menos um **Produto Final** ativo em 📋 Cadastros.")
        return

    mapa_prod = {
        f"{p['nome']} ({p['unidade_medida']}) — Estoque atual: {float(p['estoque_atual']):.3f}": p
        for p in produtos
    }

    c1, c2 = st.columns([2.5, 1.5])
    prod_label = c1.selectbox("Produto a Produzir *", list(mapa_prod.keys()), key="prod_op_sel")
    produto = mapa_prod[prod_label]
    qtd_produzir = c2.number_input(
        f"Quantidade do Lote ({produto['unidade_medida']}) *",
        min_value=0.100,
        value=10.000,
        step=1.000,
        format="%.3f",
        key=f"prod_qtd_{produto['id']}",
    )

    simulacao = prod_svc.simular_producao(produto["id"], qtd_produzir)

    if not simulacao:
        st.warning(
            f"O produto **{produto['nome']}** ainda não possui Ficha Técnica cadastrada. "
            "Acesse **📋 Cadastros → 📖 Fichas Técnicas (Receitas)** para definir os ingredientes."
        )
        return

    custo_lote = sum(float(r["custo_parcial"]) for r in simulacao)
    custo_unit_lote = custo_lote / qtd_produzir if qtd_produzir > 0 else 0.0
    todos_disponiveis = all(r["estoque_suficiente"] for r in simulacao)

    m1, m2, m3 = st.columns(3)
    m1.metric("Custo Total do Lote", f"R$ {custo_lote:.2f}")
    m2.metric("Custo Unitário Estimado", f"R$ {custo_unit_lote:.2f}")
    m3.metric("Disponibilidade de Insumos", "✅ Liberada" if todos_disponiveis else "❌ Insuficiente")

    st.markdown("#### Prévia de Consumo de Insumos")
    df_sim = pd.DataFrame(simulacao)
    df_sim["status"] = df_sim["estoque_suficiente"].apply(lambda ok: "🟢 OK" if ok else "🔴 Falta Estoque")
    df_view = df_sim[
        [
            "status",
            "insumo_nome",
            "qtd_por_unidade",
            "qtd_total_necessaria",
            "estoque_atual",
            "saldo_pos_producao",
            "unidade_medida",
            "custo_parcial",
        ]
    ]
    df_view.columns = [
        "Situação",
        "Insumo",
        "Por Unid.",
        "Total Necessário",
        "Estoque Atual",
        "Saldo Pós-Lote",
        "Unid.",
        "Custo (R$)",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    if not todos_disponiveis:
        st.error(
            "Há insumos com estoque insuficiente para este lote. "
            "Registre uma compra em **🛒 Compras** ou reduza a quantidade produzida."
        )

    with st.form("form_confirmar_producao"):
        observacao = st.text_input("Observação do Lote (opcional — ex.: Fornada da manhã / Turno 1)")
        confirmar = st.form_submit_button(
            "✅ Confirmar Produção e Movimentar Estoque",
            type="primary",
            use_container_width=True,
            disabled=not todos_disponiveis,
        )
        if confirmar:
            try:
                op_id = prod_svc.registrar_ordem_producao(
                    produto_id=produto["id"],
                    quantidade_produzida=qtd_produzir,
                    observacao=observacao,
                    usuario_email=usuario_email,
                )
                _set_feedback(
                    f"Ordem de Produção #{op_id} concluída! Insumos baixados e "
                    f"+{qtd_produzir:.3f} {produto['unidade_medida']} de '{produto['nome']}' adicionados ao Estoque."
                )
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _render_historico_producao(usuario_email: str) -> None:
    st.subheader("Histórico de Ordens de Produção")

    filtro = st.radio("Filtrar por status", ["Todas", "CONCLUIDA", "CANCELADA"], horizontal=True, key="filtro_op")
    ordens = prod_svc.listar_ordens_producao(status=None if filtro == "Todas" else filtro)

    if not ordens:
        st.info("Nenhuma ordem de produção registrada para este filtro.")
        return

    df = pd.DataFrame(ordens)
    df["data_producao"] = _formatar_data_hora(df["data_producao"])
    df_view = df[
        [
            "id",
            "data_producao",
            "produto_nome",
            "quantidade_produzida",
            "unidade_medida",
            "custo_total_estimado",
            "status",
            "usuario_email",
        ]
    ]
    df_view.columns = [
        "ID",
        "Data/Hora",
        "Produto",
        "Qtd. Produzida",
        "Unid.",
        "Custo Lote (R$)",
        "Status",
        "Responsável",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### Detalhes e Estorno de Ordem de Produção")

    mapa_op = {
        f"OP #{o['id']} — {o['produto_nome']} ({float(o['quantidade_produzida']):.3f} {o['unidade_medida']}) [{o['status']}]": o
        for o in ordens
    }
    op_label = st.selectbox("Selecione uma ordem para inspecionar", list(mapa_op.keys()))
    op_sel = mapa_op[op_label]

    insumos_op = prod_svc.listar_insumos_ordem(op_sel["id"])
    if insumos_op:
        df_ins = pd.DataFrame(insumos_op)[
            ["insumo_nome", "quantidade_consumida", "unidade_medida", "custo_unitario_momento", "custo_subtotal"]
        ]
        df_ins.columns = ["Insumo Consumido", "Quantidade", "Unid.", "Custo Unit. na Época (R$)", "Custo Total (R$)"]
        st.dataframe(df_ins, use_container_width=True, hide_index=True)

    if op_sel["observacao"]:
        st.caption(f"Observação: {op_sel['observacao']}")

    if op_sel["status"] == "CONCLUIDA":
        with st.expander("⚠️ Cancelar Ordem de Produção (Devolver Insumos e Estornar Produto)"):
            st.caption(
                "O cancelamento remove o lote do estoque do produto final e devolve os insumos consumidos. "
                "Só é permitido se o produto ainda estiver disponível em estoque."
            )
            with st.form(f"form_cancelar_op_{op_sel['id']}"):
                motivo = st.text_input("Motivo do cancelamento *")
                if st.form_submit_button("Confirmar Cancelamento", type="primary"):
                    try:
                        prod_svc.cancelar_ordem_producao(op_sel["id"], motivo, usuario_email)
                        _set_feedback(f"Ordem de Produção #{op_sel['id']} cancelada e saldos estornados no Estoque.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


def render_producao(usuario_email: str) -> None:
    render_page_header("🧁 Produção (Operacional)", "Execute lotes pela ficha técnica com baixa automática de insumos e entrada do produto final.", "Chão de Fábrica")
    _exibir_feedback()

    tab_nova, tab_hist = st.tabs(["🔥 Nova Ordem de Produção", "📜 Histórico e Estornos"])
    with tab_nova:
        _render_nova_producao(usuario_email)
    with tab_hist:
        _render_historico_producao(usuario_email)