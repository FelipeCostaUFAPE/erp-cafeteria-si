from datetime import date, timedelta
import pandas as pd
import streamlit as st
from services import financeiro_service as fin_svc
from views.ui_theme import render_page_header

FORMAS_PAGAMENTO = ["PIX", "DINHEIRO", "DEBITO", "CREDITO", "BOLETO"]
CATEGORIAS_DESPESA = [
    "Aluguel",
    "Energia / Água / Gás",
    "Salários e Encargos",
    "Manutenção de Equipamentos",
    "Embalagens e Descartáveis",
    "Marketing e Divulgação",
    "Impostos e Taxas",
    "Outras Despesas",
]
CATEGORIAS_RECEITA = [
    "Eventos e Coffee Break",
    "Taxa de Entrega",
    "Aporte / Capital",
    "Outras Receitas",
]


def _set_feedback(mensagem: str) -> None:
    st.session_state["financeiro_feedback"] = mensagem


def _exibir_feedback() -> None:
    msg = st.session_state.pop("financeiro_feedback", None)
    if msg:
        st.success(msg)


def _formatar_timestamp_seguro(serie: pd.Series) -> pd.Series:
    dt = pd.to_datetime(serie, utc=True, errors="coerce")
    if dt.isna().all():
        return pd.Series(["-"] * len(serie), index=serie.index)
    return dt.dt.tz_convert("America/Sao_Paulo").dt.strftime("%d/%m/%Y %H:%M").fillna("-")


def _formatar_data_segura(serie: pd.Series) -> pd.Series:
    dt = pd.to_datetime(serie, errors="coerce")
    if dt.isna().all():
        return pd.Series(["-"] * len(serie), index=serie.index)
    return dt.dt.strftime("%d/%m/%Y").fillna("-")


def _render_fluxo_e_extrato() -> None:
    st.subheader("Fluxo de Caixa e Extrato Consolidado")

    hoje = date.today()
    c1, c2, c3, c4, c5 = st.columns([1.2, 1.2, 1.2, 1.2, 1.2])
    usar_periodo = c1.checkbox("Filtrar por vencimento", value=False)
    data_ini = c2.date_input("De", value=hoje - timedelta(days=30), disabled=not usar_periodo)
    data_fim = c3.date_input("Até", value=hoje + timedelta(days=30), disabled=not usar_periodo)
    filtro_tipo = c4.selectbox("Tipo", ["Todos", "RECEITA", "DESPESA"])
    filtro_status = c5.selectbox("Status", ["Todos", "PAGO", "PENDENTE", "CANCELADO"])

    filtro_origem = st.radio(
        "Módulo de Origem",
        ["Todos", "VENDAS", "COMPRAS", "OPERACIONAL", "MANUAL"],
        horizontal=True,
    )

    dt_i = data_ini if usar_periodo else None
    dt_f = data_fim if usar_periodo else None

    resumo = fin_svc.resumo_financeiro(dt_i, dt_f)

    if resumo["pagar_vencidas"] > 0:
        st.error(f"Atenção: há **{resumo['pagar_vencidas']}** conta(s) a pagar vencida(s)!")
    if resumo["receber_vencidas"] > 0:
        st.warning(f"Atenção: há **{resumo['receber_vencidas']}** conta(s) a receber em atraso.")

    k1, k2, k3 = st.columns(3)
    k1.metric("Receitas Realizadas (Caixa)", f"R$ {float(resumo['receitas_pagas']):.2f}")
    k2.metric("Despesas Pagas (Caixa)", f"R$ {float(resumo['despesas_pagas']):.2f}")
    k3.metric("Saldo Realizado em Caixa", f"R$ {float(resumo['saldo_realizado']):.2f}")

    k4, k5, k6 = st.columns(3)
    k4.metric("Contas a Receber (Pendente)", f"R$ {float(resumo['a_receber']):.2f}")
    k5.metric("Contas a Pagar (Pendente)", f"R$ {float(resumo['a_pagar']):.2f}")
    k6.metric("Saldo Projetado", f"R$ {float(resumo['saldo_projetado']):.2f}")

    st.divider()

    lancamentos = fin_svc.listar_lancamentos(
        tipo=None if filtro_tipo == "Todos" else filtro_tipo,
        status=None if filtro_status == "Todos" else filtro_status,
        origem_modulo=None if filtro_origem == "Todos" else filtro_origem,
        data_inicio=dt_i,
        data_fim=dt_f,
    )

    if not lancamentos:
        st.info("Nenhum lançamento financeiro encontrado para os filtros aplicados.")
        return

    df = pd.DataFrame(lancamentos)
    df["data_vencimento_fmt"] = _formatar_data_segura(df["data_vencimento"])
    df["data_pagamento_fmt"] = _formatar_timestamp_seguro(df["data_pagamento"])
    df["origem_id_fmt"] = df["origem_id"].fillna("-").astype(str).str.replace(r"\.0$", "", regex=True)

    df_view = df[
        [
            "id",
            "tipo",
            "categoria",
            "descricao",
            "valor",
            "status",
            "data_vencimento_fmt",
            "data_pagamento_fmt",
            "forma_pagamento",
            "origem_modulo",
            "origem_id_fmt",
            "usuario_email",
        ]
    ]
    df_view.columns = [
        "ID",
        "Tipo",
        "Categoria",
        "Descrição",
        "Valor (R$)",
        "Status",
        "Vencimento",
        "Data Pagamento",
        "Forma Pag.",
        "Origem",
        "Ref. ID",
        "Usuário",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    csv_bytes = df_view.to_csv(index=False, sep=";").encode("utf-8-sig")
    st.download_button(
        label="📥 Exportar Extrato Financeiro (.csv)",
        data=csv_bytes,
        file_name="extrato_financeiro_erp.csv",
        mime="text/csv",
    )

    st.divider()
    st.markdown("#### Totais por Categoria (Ativos)")
    categorias = fin_svc.resumo_por_categoria(dt_i, dt_f)
    if categorias:
        df_cat = pd.DataFrame(categorias)
        df_cat["total"] = df_cat["total"].astype(float)

        spec_grafico = {
            "background": "transparent",
            "autosize": {"type": "fit", "contains": "padding"},
            "height": 340,
            "padding": {"top": 24, "left": 24, "right": 28, "bottom": 20},
            "mark": {
                "type": "bar",
                "cornerRadiusTopLeft": 8,
                "cornerRadiusTopRight": 8,
            },
            "encoding": {
                "x": {
                    "field": "categoria",
                    "type": "nominal",
                    "title": None,
                    "scale": {"paddingInner": 0.35, "paddingOuter": 0.25},
                    "axis": {
                        "labelAngle": 0,
                        "labelFont": "Plus Jakarta Sans",
                        "labelFontSize": 12,
                        "labelColor": "#2C1E18",
                        "labelLimit": 220,
                        "labelPadding": 10,
                        "domainColor": "#E6DACB",
                        "tickSize": 0,
                    },
                },
                "xOffset": {"field": "tipo"},
                "y": {
                    "field": "total",
                    "type": "quantitative",
                    "title": "Valor (R$)",
                    "axis": {
                        "format": ",.2f",
                        "labelFont": "Plus Jakarta Sans",
                        "labelFontSize": 11,
                        "labelColor": "#756054",
                        "titleFont": "Plus Jakarta Sans",
                        "titleFontSize": 12,
                        "titleColor": "#756054",
                        "titlePadding": 10,
                        "gridColor": "#F0E8DE",
                        "domain": False,
                        "tickSize": 0,
                    },
                },
                "color": {
                    "field": "tipo",
                    "type": "nominal",
                    "title": None,
                    "scale": {
                        "domain": ["RECEITA", "DESPESA"],
                        "range": ["#2E7D5B", "#6F4E37"],
                    },
                    "legend": {
                        "orient": "top",
                        "direction": "horizontal",
                        "labelFont": "Plus Jakarta Sans",
                        "labelFontSize": 12,
                        "labelColor": "#2C1E18",
                        "symbolType": "circle",
                        "offset": 14,
                    },
                },
                "tooltip": [
                    {"field": "categoria", "type": "nominal", "title": "Categoria"},
                    {"field": "tipo", "type": "nominal", "title": "Tipo"},
                    {"field": "total", "type": "quantitative", "title": "Total (R$)", "format": ",.2f"},
                ],
            },
            "config": {
                "view": {"stroke": None},
            },
        }
        st.vega_lite_chart(df_cat, spec_grafico, use_container_width=True)


def _render_baixas_pendentes() -> None:
    st.subheader("Baixa de Contas a Pagar e a Receber")
    st.caption("Confirme o pagamento ou recebimento de lançamentos pendentes para atualizar o saldo em caixa.")

    pendentes = fin_svc.listar_lancamentos(status="PENDENTE")
    if not pendentes:
        st.success("Não há contas pendentes no momento.")
        return

    df = pd.DataFrame(pendentes)
    df["data_vencimento_fmt"] = _formatar_data_segura(df["data_vencimento"])
    df_view = df[
        [
            "id",
            "tipo",
            "categoria",
            "descricao",
            "valor",
            "data_vencimento_fmt",
            "forma_pagamento",
            "origem_modulo",
        ]
    ]
    df_view.columns = [
        "ID",
        "Tipo",
        "Categoria",
        "Descrição",
        "Valor (R$)",
        "Vencimento",
        "Forma Prevista",
        "Origem",
    ]
    st.dataframe(df_view, use_container_width=True, hide_index=True)

    st.divider()
    mapa_pend = {
        f"#{p['id']} [{p['tipo']}] {p['descricao']} — R$ {float(p['valor']):.2f} (Venc.: {p['data_vencimento'].strftime('%d/%m/%Y')})": p
        for p in pendentes
    }
    sel_label = st.selectbox("Selecione a conta para dar baixa *", list(mapa_pend.keys()), key="sel_baixa_fin")
    conta = mapa_pend[sel_label]

    forma_atual = conta["forma_pagamento"] if conta["forma_pagamento"] in FORMAS_PAGAMENTO else "PIX"

    with st.form(f"form_baixa_{conta['id']}"):
        forma_conf = st.selectbox(
            "Forma de Pagamento / Recebimento Confirmada *",
            FORMAS_PAGAMENTO,
            index=FORMAS_PAGAMENTO.index(forma_atual),
        )
        rotulo_btn = "✅ Confirmar Recebimento" if conta["tipo"] == "RECEITA" else "✅ Confirmar Pagamento"
        if st.form_submit_button(rotulo_btn, type="primary", use_container_width=True):
            try:
                fin_svc.dar_baixa_lancamento(conta["id"], forma_conf)
                _set_feedback(f"Lançamento #{conta['id']} ({conta['descricao']}) baixado como PAGO.")
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _render_lancamento_manual(usuario_email: str) -> None:
    st.subheader("Novo Lançamento Manual / Despesa Operacional")
    st.caption(
        "Use esta aba para despesas fixas (aluguel, energia, gás, salários) ou receitas avulsas "
        "que não vieram diretamente de uma compra ou venda."
    )

    c_tipo, c_orig = st.columns(2)
    tipo = c_tipo.selectbox("Tipo *", ["DESPESA", "RECEITA"], key="fin_manual_tipo")
    origem = c_orig.selectbox(
        "Classificação de Origem *",
        ["OPERACIONAL", "MANUAL"] if tipo == "DESPESA" else ["MANUAL", "OPERACIONAL"],
        format_func=lambda o: "Operacional (Custo Fixo / Estrutura)" if o == "OPERACIONAL" else "Manual (Avulso)",
    )

    categorias = CATEGORIAS_DESPESA if tipo == "DESPESA" else CATEGORIAS_RECEITA

    with st.form("form_lancamento_manual", clear_on_submit=True):
        f1, f2 = st.columns(2)
        categoria = f1.selectbox("Categoria *", categorias)
        valor = f2.number_input("Valor (R$) *", min_value=0.01, value=50.00, step=10.00, format="%.2f")

        descricao = st.text_input("Descrição * (ex.: Conta de energia — Dez/2026)")

        f3, f4, f5 = st.columns(3)
        status = f3.selectbox(
            "Situação *",
            ["PENDENTE", "PAGO"],
            format_func=lambda s: "Pendente (A Pagar / A Receber)" if s == "PENDENTE" else "Pago / Recebido",
        )
        forma_pag = f4.selectbox("Forma de Pagamento *", FORMAS_PAGAMENTO)
        vencimento = f5.date_input("Data de Vencimento *", value=date.today())

        if st.form_submit_button("💾 Salvar Lançamento", type="primary", use_container_width=True):
            try:
                lanc_id = fin_svc.criar_lancamento_manual(
                    tipo=tipo,
                    categoria=categoria,
                    descricao=descricao,
                    valor=valor,
                    status=status,
                    data_vencimento=vencimento,
                    forma_pagamento=forma_pag,
                    origem_modulo=origem,
                    usuario_email=usuario_email,
                )
                _set_feedback(f"Lançamento #{lanc_id} ({tipo}) registrado com sucesso.")
                st.rerun()
            except Exception as e:
                st.error(str(e))

    st.divider()
    with st.expander("⚠️ Cancelar Lançamento Manual / Operacional"):
        st.caption(
            "Apenas lançamentos manuais ou operacionais podem ser cancelados aqui. "
            "Lançamentos de Compras e Vendas devem ser estornados em seus respectivos módulos."
        )
        ativos_manuais = [
            l
            for l in fin_svc.listar_lancamentos()
            if l["status"] != "CANCELADO" and l["origem_modulo"] in ("MANUAL", "OPERACIONAL")
        ]
        if not ativos_manuais:
            st.info("Nenhum lançamento manual/operacional ativo para cancelar.")
        else:
            mapa_canc = {
                f"#{l['id']} [{l['tipo']}] {l['descricao']} — R$ {float(l['valor']):.2f} ({l['status']})": l
                for l in ativos_manuais
            }
            sel_canc = st.selectbox("Selecione o lançamento", list(mapa_canc.keys()), key="sel_canc_fin")
            if st.button("🗑️ Cancelar Lançamento Selecionado", use_container_width=True):
                try:
                    alvo = mapa_canc[sel_canc]
                    fin_svc.cancelar_lancamento_manual(alvo["id"])
                    _set_feedback(f"Lançamento #{alvo['id']} marcado como CANCELADO.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


def render_financeiro(usuario_email: str) -> None:
    render_page_header("💰 Financeiro", "Controle fluxo de caixa, baixas de contas a pagar/receber e despesas operacionais.", "Controladoria")
    _exibir_feedback()

    tab_fluxo, tab_baixas, tab_manual = st.tabs(
        ["📊 Fluxo de Caixa e Extrato", "✅ Baixa de Contas Pendentes", "➕ Lançamento Manual"]
    )
    with tab_fluxo:
        _render_fluxo_e_extrato()
    with tab_baixas:
        _render_baixas_pendentes()
    with tab_manual:
        _render_lancamento_manual(usuario_email)