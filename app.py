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
from views.vendas_view import render_vendas

st.set_page_config(
    page_title="ERP Cafeteria & Confeitaria",
    page_icon="☕",
    layout="wide",
)


def render_login():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## ☕ ERP Cafeteria & Confeitaria")
        st.caption("Sistema Integrado de Gestão — Sistemas de Informação (UFAPE 2026.2)")
        st.divider()
        st.info("Faça login com sua conta Google autorizada para acessar os módulos do sistema.")
        if st.button("Entrar com Google", type="primary", use_container_width=True):
            st.login()


def render_home(usuario_db: dict):
    st.title("☕ Painel Executivo — ERP Cafeteria & Confeitaria")
    st.caption(f"Usuário autenticado: **{usuario_db['nome']}** ({usuario_db['email']})")

    try:
        kpi = fin_svc.resumo_painel_executivo()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Saldo em Caixa", f"R$ {float(kpi['saldo_caixa']):.2f}")
        c2.metric("Faturamento em Vendas", f"R$ {float(kpi['faturamento_vendas']):.2f}", f"{kpi['total_vendas']} venda(s)")
        c3.metric("Contas a Pagar", f"R$ {float(kpi['contas_a_pagar']):.2f}")
        c4.metric("Contas a Receber", f"R$ {float(kpi['contas_a_receber']):.2f}")

        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Compras Concluídas", kpi["total_compras"])
        c6.metric("Ordens de Produção", kpi["total_producoes"])
        c7.metric("Itens em Alerta de Estoque", kpi["itens_alerta_estoque"])
        c8.metric("Status do Banco", "Conectado")

        st.divider()

        col_esq, col_dir = st.columns(2)
        with col_esq:
            st.subheader("⚠️ Alertas de Reposição de Estoque")
            criticos = est_svc.listar_saldos_estoque(apenas_abaixo_minimo=True)
            if not criticos:
                st.success("Todos os itens ativos estão acima do estoque mínimo.")
            else:
                df_crit = pd.DataFrame(criticos)[["nome", "tipo", "estoque_atual", "estoque_minimo", "unidade_medida"]]
                df_crit.columns = ["Item", "Tipo", "Atual", "Mínimo", "Unid."]
                st.dataframe(df_crit, use_container_width=True, hide_index=True)

        with col_dir:
            st.subheader("📅 Próximas Contas Pendentes")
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
        st.error(f"Erro ao carregar indicadores do painel: {e}")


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

    usuario_db = st.session_state["usuario_db"]

    with st.sidebar:
        st.markdown("### ☕ ERP Cafeteria")
        st.caption(f"👤 {usuario_db['nome']}")
        st.caption(f"📧 {usuario_db['email']}")
        st.divider()

        modulo = st.radio(
            "Navegação",
            [
                "🏠 Início",
                "📋 Cadastros",
                "🛒 Compras",
                "🧁 Produção (Operacional)",
                "🛍️ Vendas",
                "📦 Estoque",
                "💰 Financeiro",
            ],
        )

        st.divider()
        if st.button("Sair", use_container_width=True):
            st.session_state.clear()
            st.logout()

    if modulo == "🏠 Início":
        render_home(usuario_db)
    elif modulo == "📋 Cadastros":
        render_cadastros()
    elif modulo == "🛒 Compras":
        render_compras(usuario_db["email"])
    elif modulo == "🧁 Produção (Operacional)":
        render_producao(usuario_db["email"])
    elif modulo == "🛍️ Vendas":
        render_vendas(usuario_db["email"])
    elif modulo == "📦 Estoque":
        render_estoque(usuario_db["email"])
    elif modulo == "💰 Financeiro":
        render_financeiro(usuario_db["email"])


if __name__ == "__main__":
    main()