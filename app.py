import pandas as pd
import streamlit as st
from services.auth_service import get_current_user, registrar_acesso_usuario
from services import estoque_service as est_svc
from services import financeiro_service as fin_svc
from views.cadastros_view import render_cadastros
from views.compras_view import render_compras
from views.estoque_view import render_estoque
from views.financeiro_view import render_financeiro
from views.producao_view import render_producao
from views.ui_theme import (
    aplicar_tema_erp,
    render_hero_header,
    render_kpi_card,
    render_login_card,
    render_sidebar_identity,
)
from views.vendas_view import render_vendas

st.set_page_config(
    page_title="ERP Cafeteria & Confeitaria",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)

aplicar_tema_erp()

MODULOS = [
    "🏠  Início",
    "📋  Cadastros",
    "🛒  Compras",
    "🧁  Produção",
    "🛍️  Vendas",
    "📦  Estoque",
    "💰  Financeiro",
]


def _selecionar_modulo(nome_modulo: str) -> None:
    st.session_state["modulo_ativo"] = nome_modulo


def _formatar_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_login():
    _, col_centro, _ = st.columns([1.2, 1.8, 1.2])
    with col_centro:
        render_login_card()
        if st.button("🔐 Entrar com Google", type="primary", use_container_width=True):
            st.login()


def render_home(usuario_db: dict):
    primeiro_nome = (usuario_db["nome"] or "Gestor").split()[0]
    render_hero_header(
        titulo=f"Olá, {primeiro_nome} — Central Operacional",
        subtitulo="Acompanhe os registros recentes e as pendências da rotina diária pelo menu lateral.",
        badge="ERP Cafeteria & Confeitaria • Banco Online",
    )

    try:
        kpi = fin_svc.resumo_painel_executivo()
        alertas_est = int(kpi["itens_alerta_estoque"])
        total_pendente = float(kpi["contas_a_pagar"]) + float(kpi["contas_a_receber"])

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card(
                label="Vendas Registradas",
                valor=str(kpi["total_vendas"]),
                subtexto="Pedidos concluídos no balcão/encomenda",
                icone="🛍️",
                tom="coffee",
            )
        with c2:
            render_kpi_card(
                label="Ordens de Produção",
                valor=str(kpi["total_producoes"]),
                subtexto=f"{kpi['total_compras']} compra(s) de insumos registrada(s)",
                icone="🧁",
                tom="neutral",
            )
        with c3:
            render_kpi_card(
                label="Alertas de Estoque",
                valor=str(alertas_est),
                subtexto="Itens zerados ou abaixo do mínimo",
                icone="⚠️",
                tom="danger" if alertas_est > 0 else "success",
            )
        with c4:
            render_kpi_card(
                label="Contas Pendentes",
                valor=_formatar_moeda(total_pendente),
                subtexto=f"A pagar: {_formatar_moeda(float(kpi['contas_a_pagar']))}",
                icone="📅",
                tom="warning" if total_pendente > 0 else "success",
            )

        st.markdown("<div style='height: 22px'></div>", unsafe_allow_html=True)

        col_esq, col_dir = st.columns(2, gap="large")
        with col_esq:
            st.markdown('<div class="erp-section-title">⚠️ Alertas de Reposição de Estoque</div>', unsafe_allow_html=True)
            criticos = est_svc.listar_saldos_estoque(apenas_abaixo_minimo=True)
            if not criticos:
                st.success("Todos os itens ativos estão acima do estoque mínimo.")
            else:
                df_crit = pd.DataFrame(criticos)[["nome", "tipo", "estoque_atual", "estoque_minimo", "unidade_medida"]]
                df_crit.columns = ["Item", "Tipo", "Atual", "Mínimo", "Unid."]
                st.dataframe(df_crit, use_container_width=True, hide_index=True)

        with col_dir:
            st.markdown('<div class="erp-section-title">📅 Próximas Contas Pendentes</div>', unsafe_allow_html=True)
            pendentes = fin_svc.listar_lancamentos(status="PENDENTE", limite=10)
            if not pendentes:
                st.success("Nenhuma conta pendente no Financeiro.")
            else:
                df_p = pd.DataFrame(pendentes)
                df_p["venc"] = pd.to_datetime(df_p["data_vencimento"]).dt.strftime("%d/%m/%Y")
                df_p = df_p[["tipo", "descricao", "valor", "venc"]]
                df_p.columns = ["Tipo", "Descrição", "Valor (R$)", "Vencimento"]
                st.dataframe(df_p, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Erro ao carregar a Central Operacional: {e}")


def main():
    user = get_current_user()

    if not user or not user.is_logged_in:
        render_login()
        return

    if "usuario_db" not in st.session_state or st.session_state["usuario_db"]["email"] != user.email:
        try:
            st.session_state["usuario_db"] = registrar_acesso_usuario(
                email=user.email,
                nome=user.name or user.email,
            )
        except Exception as e:
            st.error(f"Erro ao registrar acesso no banco de dados: {e}")
            st.stop()

    if "modulo_ativo" not in st.session_state:
        st.session_state["modulo_ativo"] = MODULOS[0]

    usuario_db = st.session_state["usuario_db"]

    with st.sidebar:
        render_sidebar_identity(usuario_db["nome"], usuario_db["email"])

        for item in MODULOS:
            ativo = st.session_state["modulo_ativo"] == item
            st.button(
                item,
                key=f"nav_{item}",
                type="primary" if ativo else "secondary",
                use_container_width=True,
                on_click=_selecionar_modulo,
                args=(item,),
            )

        st.markdown("<hr class='erp-sidebar-divider'>", unsafe_allow_html=True)
        if st.button("🚪  Sair da conta", key="btn_logout", use_container_width=True):
            st.session_state.clear()
            st.logout()
            st.stop()

    modulo = st.session_state.get("modulo_ativo", MODULOS[0])

    if modulo == "🏠  Início":
        render_home(usuario_db)
    elif modulo == "📋  Cadastros":
        render_cadastros()
    elif modulo == "🛒  Compras":
        render_compras(usuario_db["email"])
    elif modulo == "🧁  Produção":
        render_producao(usuario_db["email"])
    elif modulo == "🛍️  Vendas":
        render_vendas(usuario_db["email"])
    elif modulo == "📦  Estoque":
        render_estoque(usuario_db["email"])
    elif modulo == "💰  Financeiro":
        render_financeiro(usuario_db["email"])


if __name__ == "__main__":
    main()