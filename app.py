import streamlit as st
from database.connection import testar_conexao
from services.auth_service import get_current_user, registrar_acesso_usuario
from views.cadastros_view import render_cadastros
from views.compras_view import render_compras
from views.estoque_view import render_estoque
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
    st.title("☕ Painel Inicial — ERP Cafeteria & Confeitaria")
    st.success(f"Bem-vindo(a), **{usuario_db['nome']}**! Login Google e banco de dados ativos.")

    try:
        status = testar_conexao()
        col1, col2, col3 = st.columns(3)
        col1.metric("Conexão PostgreSQL (Supabase)", "Conectado")
        col2.metric("Tabelas Ativas no Banco", status["total_tabelas"])
        col3.metric("Clientes Cadastrados", status["total_clientes"])
    except Exception as e:
        st.error(f"Erro ao consultar o banco de dados: {e}")

    st.divider()
    st.subheader("Módulos do Sistema (1ª VA)")
    st.markdown(
        """
        * **Cadastros:** Fornecedores, Clientes, Insumos, Produtos Finais e Fichas Técnicas (Receitas)
        * **Compras:** Aquisição de insumos com entrada automática no Estoque e conta a pagar no Financeiro
        * **Produção (Operacional):** Registro de lotes com baixa automática de insumos e entrada de produtos
        * **Vendas:** Pedidos de clientes com baixa no Estoque, comprovante e lançamento no Financeiro
        * **Estoque:** Saldos em tempo real, alerta de mínimo e histórico imutável de movimentações
        * **Financeiro:** Contas a pagar, contas a receber, baixas e fluxo de caixa consolidado
        """
    )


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
    else:
        st.title(modulo)
        st.info("Módulo em construção — será implementado na próxima etapa.")


if __name__ == "__main__":
    main()