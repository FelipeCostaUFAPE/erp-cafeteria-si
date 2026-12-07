import html
import streamlit as st


def aplicar_tema_erp() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --coffee-900: #2C1E18;
    --coffee-800: #4A3222;
    --coffee-700: #6F4E37;
    --coffee-500: #9C7252;
    --caramel-400: #C89B6E;
    --cream-100: #FAF7F2;
    --cream-200: #F3ECE3;
    --cream-300: #E6DACB;
    --surface: #FFFFFF;
    --text-muted: #756054;
    --success-fg: #166534;
    --success-bg: #ECFDF3;
    --warning-fg: #B45309;
    --warning-bg: #FFFBEB;
    --danger-fg: #B91C1C;
    --danger-bg: #FEF2F2;
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--coffee-900);
    font-variant-numeric: tabular-nums;
}

/* Fundo geral com degradê sutil de conforto visual */
.stApp {
    background: linear-gradient(180deg, #FCF9F5 0%, #F7F1E8 100%);
}

/* Barra superior transparente mantendo o botão de recolher sidebar */
header[data-testid="stHeader"] {
    background: transparent !important;
}

#MainMenu, footer {
    visibility: hidden;
}

.stAppDeployButton {
    display: none !important;
}

/* Área principal com respiro confortável */
.block-container {
    padding-top: 2.2rem !important;
    padding-bottom: 3rem !important;
    max-width: 1360px;
}

/* Remove elementos antigos esmaecidos ("fantasma") durante reruns na área principal */
section[data-testid="stMain"] [data-stale="true"],
.main [data-stale="true"] {
    display: none !important;
}

/* =========================
   SIDEBAR MODERNA (BOTÕES)
   ========================= */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F5EEE5 0%, #EBE0D2 100%) !important;
    border-right: 1px solid #E2D5C5 !important;
    min-width: 270px !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.4rem !important;
    padding-left: 1.1rem !important;
    padding-right: 1.1rem !important;
}

section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.45rem !important;
}

section[data-testid="stSidebar"] .stButton > button {
    width: 100% !important;
    min-height: 44px !important;
    padding: 0.55rem 1rem !important;
    border-radius: 12px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-size: 0.94rem !important;
    font-weight: 600 !important;
    position: relative !important;
    overflow: hidden !important;
    transition:
        transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
        box-shadow 0.22s ease,
        background 0.22s ease,
        border-color 0.22s ease !important;
}

section[data-testid="stSidebar"] .stButton > button::after {
    content: "";
    position: absolute;
    top: 0;
    left: -120%;
    width: 65%;
    height: 100%;
    background: linear-gradient(
        90deg,
        transparent,
        rgba(255, 255, 255, 0.28),
        transparent
    );
    transform: skewX(-20deg);
    transition: left 0.55s ease;
    pointer-events: none;
}

section[data-testid="stSidebar"] .stButton > button:hover::after {
    left: 140%;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background: rgba(255, 255, 255, 0.62) !important;
    color: var(--coffee-900) !important;
    border: 1px solid #DFD2C2 !important;
    box-shadow: 0 2px 6px rgba(44, 30, 24, 0.03) !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    background: #FFFFFF !important;
    border-color: var(--coffee-500) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(74, 50, 34, 0.11) !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6F4E37 0%, #4A3222 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid transparent !important;
    box-shadow: 0 6px 16px rgba(74, 50, 34, 0.26) !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 20px rgba(74, 50, 34, 0.34) !important;
}

section[data-testid="stSidebar"] .stButton > button:active {
    transform: scale(0.98) !important;
}

.erp-sidebar-divider {
    border: none;
    border-top: 1px solid #DDD0C0;
    margin: 0.75rem 0;
}

/* =========================
   ABAS EM PÍLULA + ANIMAÇÃO
   ========================= */
.stTabs [role="tablist"],
[data-testid="stTabs"] [role="tablist"] {
    gap: 8px !important;
    padding: 4px 0 10px 0 !important;
    background: transparent !important;
    margin-bottom: 1rem !important;
    align-items: center !important;
}

.stTabs [role="tablist"] [aria-selected],
[data-testid="stTabs"] [role="tablist"] [aria-selected] {
    width: fit-content !important;
    height: auto !important;
    min-height: 0 !important;
    padding: 0.42rem 1.05rem !important;
    margin-bottom: 0 !important;
    border-radius: 999px !important;
    background: rgba(255, 255, 255, 0.72) !important;
    border: 1px solid #E5D9CA !important;
    color: var(--text-muted) !important;
    transition:
        transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
        background 0.22s ease,
        color 0.2s ease,
        box-shadow 0.22s ease,
        border-color 0.22s ease,
        filter 0.2s ease !important;
}

.stTabs [role="tablist"] [aria-selected] p,
[data-testid="stTabs"] [role="tablist"] [aria-selected] p {
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: inherit !important;
    margin: 0 !important;
    line-height: 1.25 !important;
}

/* Hover apenas nas abas não selecionadas */
.stTabs [role="tablist"] [aria-selected="false"]:hover,
[data-testid="stTabs"] [role="tablist"] [aria-selected="false"]:hover {
    background: #FFFFFF !important;
    border-color: var(--coffee-500) !important;
    color: var(--coffee-900) !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(74, 50, 34, 0.08) !important;
}

/* Aba selecionada */
.stTabs [role="tablist"] [aria-selected="true"],
[data-testid="stTabs"] [role="tablist"] [aria-selected="true"] {
    background: linear-gradient(135deg, #6F4E37 0%, #4A3222 100%) !important;
    border-color: transparent !important;
    color: #FFFFFF !important;
    box-shadow: 0 5px 14px rgba(74, 50, 34, 0.24) !important;
}

/* Mantém o degradê marrom e texto branco ao passar o mouse na aba ativa */
.stTabs [role="tablist"] [aria-selected="true"]:hover,
[data-testid="stTabs"] [role="tablist"] [aria-selected="true"]:hover {
    background: linear-gradient(135deg, #6F4E37 0%, #4A3222 100%) !important;
    border-color: transparent !important;
    color: #FFFFFF !important;
    filter: brightness(1.06);
    transform: translateY(-1px);
    box-shadow: 0 7px 18px rgba(74, 50, 34, 0.30) !important;
}

.stTabs [role="tablist"] [aria-selected="true"] *,
[data-testid="stTabs"] [role="tablist"] [aria-selected="true"] * {
    color: #FFFFFF !important;
}

/* Remove as linhas (indicador marrom da aba ativa e linha cinza inferior) */
.stTabs [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"],
[data-testid="stTabs"] [data-baseweb="tab-border"],
.stTabs [role="tablist"] > div:empty,
[data-testid="stTabs"] [role="tablist"] > div:empty,
.stTabs [role="tablist"] + div:empty,
[data-testid="stTabs"] [role="tablist"] + div:empty,
.stTabs [role="tablist"] [aria-selected] > div:empty,
.stTabs [role="tablist"] [aria-selected] > span:empty {
    display: none !important;
    height: 0 !important;
    background: transparent !important;
}

.stTabs [role="tablist"]::before,
.stTabs [role="tablist"]::after,
.stTabs [role="tablist"] [aria-selected]::before,
.stTabs [role="tablist"] [aria-selected]::after,
[data-testid="stTabs"] [role="tablist"]::before,
[data-testid="stTabs"] [role="tablist"]::after,
[data-testid="stTabs"] [role="tablist"] [aria-selected]::before,
[data-testid="stTabs"] [role="tablist"] [aria-selected]::after {
    display: none !important;
    content: none !important;
}

[data-testid="stTabs"] [role="tablist"],
[data-testid="stTabs"] :has(> [role="tablist"]) {
    border-bottom: none !important;
    box-shadow: none !important;
}

@keyframes erpTabFadeIn {
    from {
        opacity: 0;
        transform: translateY(6px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.stTabs [role="tabpanel"],
[data-testid="stTabs"] [role="tabpanel"] {
    animation: erpTabFadeIn 0.24s ease-out;
}

/* =========================
   CARDS DE MÉTRICAS NATIVAS
   ========================= */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid #EAE0D5;
    border-radius: 16px;
    padding: 1.15rem 1.25rem !important;
    box-shadow: 0 4px 18px rgba(44, 30, 24, 0.04);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(44, 30, 24, 0.07);
}

[data-testid="stMetricLabel"] p {
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

[data-testid="stMetricValue"] {
    font-size: 1.65rem !important;
    font-weight: 800 !important;
    color: var(--coffee-900) !important;
    letter-spacing: -0.02em;
}

/* =========================
   FORMULÁRIOS, EXPANDERS, TABELAS E GRÁFICOS
   ========================= */
[data-testid="stForm"] {
    background: var(--surface);
    border: 1px solid #EAE0D5 !important;
    border-radius: 16px !important;
    padding: 1.4rem 1.5rem !important;
    box-shadow: 0 4px 18px rgba(44, 30, 24, 0.04);
}

[data-testid="stExpander"] {
    background: var(--surface);
    border: 1px solid #EAE0D5 !important;
    border-radius: 16px !important;
    box-shadow: 0 3px 12px rgba(44, 30, 24, 0.03);
    overflow: hidden;
}

[data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: var(--coffee-900) !important;
    padding: 0.9rem 1.1rem !important;
}

[data-testid="stDataFrame"] {
    background: var(--surface);
    border: 1px solid #EAE0D5;
    border-radius: 14px;
    padding: 4px;
    box-shadow: 0 4px 16px rgba(44, 30, 24, 0.035);
}

[data-testid="stVegaLiteChart"] {
    background: var(--surface) !important;
    border: 1px solid #EAE0D5 !important;
    border-radius: 16px !important;
    padding: 0 !important;
    overflow: hidden !important;
    box-sizing: border-box !important;
    box-shadow: 0 4px 18px rgba(44, 30, 24, 0.04) !important;
}

/* =========================
   INPUTS E SELECTS (BORDA ÚNICA E ALTURA CONFORTÁVEL)
   ========================= */
/* Remove bordas e fundos duplicados nos elementos internos */
.stTextInput [data-baseweb="base-input"],
.stNumberInput [data-baseweb="base-input"],
.stDateInput [data-baseweb="base-input"],
.stTextArea [data-baseweb="base-input"],
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
    color: var(--coffee-900) !important;
}

/* Container externo único para todos os campos */
.stTextInput [data-baseweb="input"],
.stNumberInput [data-baseweb="input"],
.stDateInput [data-baseweb="input"],
.stSelectbox [data-baseweb="select"] > div {
    min-height: 46px !important;
    background-color: #FCFBF9 !important;
    border: 1px solid #DDD0C1 !important;
    border-radius: 11px !important;
    box-shadow: none !important;
    overflow: hidden !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
}

.stSelectbox [data-baseweb="select"] > div {
    align-items: center !important;
    padding-left: 0.35rem !important;
}

.stTextArea [data-baseweb="textarea"] {
    background-color: #FCFBF9 !important;
    border: 1px solid #DDD0C1 !important;
    border-radius: 11px !important;
    box-shadow: none !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
}

/* Espaçamento interno do texto nos campos mais altos */
.stTextInput input,
.stNumberInput input,
.stDateInput input {
    min-height: 44px !important;
    padding: 0.55rem 0.9rem !important;
    font-size: 0.94rem !important;
}

/* Botões - / + do NumberInput alinhados à nova altura */
.stNumberInput [data-baseweb="input"] button {
    height: 44px !important;
    background: transparent !important;
    border: none !important;
    border-left: 1px solid #EAE0D5 !important;
    border-radius: 0 !important;
    color: var(--coffee-800) !important;
}

.stNumberInput [data-baseweb="input"] button:hover {
    background: #F4ECE2 !important;
}

/* Foco único e limpo */
.stTextInput [data-baseweb="input"]:focus-within,
.stNumberInput [data-baseweb="input"]:focus-within,
.stDateInput [data-baseweb="input"]:focus-within,
.stTextArea [data-baseweb="textarea"]:focus-within,
.stSelectbox [data-baseweb="select"] > div:focus-within {
    border-color: var(--coffee-700) !important;
    box-shadow: 0 0 0 3px rgba(111, 78, 55, 0.14) !important;
    background-color: #FFFFFF !important;
}

/* =========================
   BOTÕES COM DEGRADÊ
   ========================= */
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6F4E37 0%, #4A3222 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 11px !important;
    min-height: 44px !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.25rem !important;
    box-shadow: 0 4px 14px rgba(74, 50, 34, 0.24) !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease, filter 0.15s ease !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 7px 20px rgba(74, 50, 34, 0.30) !important;
    filter: brightness(1.06);
}

.stButton > button[kind="secondary"],
.stDownloadButton > button {
    background: #FFFFFF !important;
    color: var(--coffee-800) !important;
    border: 1px solid #DDD0C1 !important;
    border-radius: 11px !important;
    min-height: 44px !important;
    font-weight: 600 !important;
    transition: all 0.15s ease !important;
}

.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {
    border-color: var(--coffee-700) !important;
    background: #FAF5EE !important;
}

/* Alertas mais suaves e arredondados */
[data-testid="stAlert"] {
    border-radius: 12px !important;
    border-width: 1px !important;
}

/* =========================
   COMPONENTES CUSTOMIZADOS
   ========================= */
.erp-hero {
    background: linear-gradient(135deg, #4A3222 0%, #6F4E37 58%, #9A6E4D 100%);
    border-radius: 20px;
    padding: 1.75rem 2rem;
    color: #FFFFFF;
    margin-bottom: 1.5rem;
    box-shadow: 0 12px 30px rgba(74, 50, 34, 0.16);
    position: relative;
    overflow: hidden;
}

.erp-hero::after {
    content: "";
    position: absolute;
    top: -40px;
    right: -40px;
    width: 220px;
    height: 220px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(255, 255, 255, 0.16) 0%, rgba(255, 255, 255, 0) 70%);
    pointer-events: none;
}

.erp-hero-badge {
    display: inline-block;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.24);
    backdrop-filter: blur(6px);
    color: #FDF7F0;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0.28rem 0.75rem;
    border-radius: 999px;
    margin-bottom: 0.7rem;
}

.erp-hero h1 {
    margin: 0 !important;
    padding: 0 !important;
    font-size: 1.75rem !important;
    font-weight: 800 !important;
    color: #FFFFFF !important;
    letter-spacing: -0.02em;
    line-height: 1.25 !important;
}

.erp-hero p {
    margin: 0.45rem 0 0 0 !important;
    color: rgba(255, 248, 240, 0.86) !important;
    font-size: 0.95rem !important;
}

.erp-page-header {
    background: #FFFFFF;
    border: 1px solid #EAE0D5;
    border-left: 5px solid #6F4E37;
    border-radius: 16px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 4px 16px rgba(44, 30, 24, 0.04);
}

.erp-page-tag {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #9C7252;
    margin-bottom: 0.25rem;
}

.erp-page-header h2 {
    margin: 0 !important;
    padding: 0 !important;
    font-size: 1.5rem !important;
    font-weight: 800 !important;
    color: #2C1E18 !important;
    letter-spacing: -0.02em;
}

.erp-page-header p {
    margin: 0.3rem 0 0 0 !important;
    color: #756054 !important;
    font-size: 0.9rem !important;
}

.erp-kpi-card {
    background: #FFFFFF;
    border: 1px solid #EAE0D5;
    border-radius: 16px;
    padding: 1.2rem 1.3rem;
    box-shadow: 0 4px 18px rgba(44, 30, 24, 0.04);
    height: 100%;
    position: relative;
    overflow: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.erp-kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(44, 30, 24, 0.07);
}

.erp-kpi-bar {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
}

.erp-kpi-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.55rem;
}

.erp-kpi-label {
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #756054;
}

.erp-kpi-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    background: #F6EFE7;
}

.erp-kpi-value {
    font-size: 1.65rem;
    font-weight: 800;
    color: #2C1E18;
    letter-spacing: -0.02em;
    line-height: 1.2;
}

.erp-kpi-sub {
    margin-top: 0.45rem;
    font-size: 0.8rem;
    font-weight: 500;
    color: #756054;
}

.erp-section-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #2C1E18;
    margin: 0.4rem 0 0.75rem 0;
    display: flex;
    align-items: center;
    gap: 0.45rem;
}

.erp-sidebar-brand {
    background: linear-gradient(135deg, #4A3222 0%, #6F4E37 100%);
    border-radius: 16px;
    padding: 0.95rem 1rem;
    color: #FFFFFF;
    margin-bottom: 0.85rem;
    text-align: center;
    box-shadow: 0 8px 20px rgba(74, 50, 34, 0.18);
}

.erp-sidebar-brand-title {
    font-size: 1.08rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    color: #FFFFFF;
}

.erp-user-card {
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid #E2D5C5;
    border-radius: 14px;
    padding: 0.75rem 0.85rem;
    display: flex;
    align-items: center;
    gap: 0.7rem;
    margin-bottom: 1rem;
}

.erp-user-avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: linear-gradient(135deg, #C89B6E 0%, #6F4E37 100%);
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.88rem;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.erp-user-name {
    font-size: 0.85rem;
    font-weight: 700;
    color: #2C1E18;
    line-height: 1.2;
}

.erp-user-email {
    font-size: 0.73rem;
    color: #756054;
    word-break: break-all;
}

.erp-login-card {
    background: #FFFFFF;
    border: 1px solid #EAE0D5;
    border-radius: 22px;
    overflow: hidden;
    box-shadow: 0 18px 45px rgba(44, 30, 24, 0.09);
    margin-top: 3rem;
    margin-bottom: 1.25rem;
}

.erp-login-banner {
    background: linear-gradient(135deg, #3D271A 0%, #6F4E37 65%, #A77A56 100%);
    padding: 2.2rem 2rem 1.9rem 2rem;
    color: #FFFFFF;
    text-align: center;
}

.erp-login-logo {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.25);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.7rem;
    margin-bottom: 0.9rem;
}

.erp-login-title {
    margin: 0;
    font-size: 1.5rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.02em;
    line-height: 1.25;
}

.erp-login-banner p {
    margin: 0.4rem 0 0 0 !important;
    font-size: 0.88rem !important;
    color: rgba(255, 245, 235, 0.85) !important;
}

.erp-login-body {
    padding: 1.5rem 2rem;
    text-align: center;
    color: #6B574B;
    font-size: 0.92rem;
    line-height: 1.55;
}
</style>
        """,
        unsafe_allow_html=True,
    )


def render_hero_header(titulo: str, subtitulo: str, badge: str = "ERP Cafeteria & Confeitaria") -> None:
    st.markdown(
        f"""
<div class="erp-hero">
    <div class="erp-hero-badge">{html.escape(badge)}</div>
    <h1>{html.escape(titulo)}</h1>
    <p>{html.escape(subtitulo)}</p>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(titulo: str, subtitulo: str, tag: str = "Módulo do Sistema") -> None:
    st.markdown(
        f"""
<div class="erp-page-header">
    <div class="erp-page-tag">{html.escape(tag)}</div>
    <h2>{html.escape(titulo)}</h2>
    <p>{html.escape(subtitulo)}</p>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    valor: str,
    subtexto: str = "",
    icone: str = "📊",
    tom: str = "coffee",
) -> None:
    gradientes = {
        "coffee": "linear-gradient(90deg, #6F4E37, #C89B6E)",
        "success": "linear-gradient(90deg, #166534, #34D399)",
        "warning": "linear-gradient(90deg, #B45309, #F59E0B)",
        "danger": "linear-gradient(90deg, #B91C1C, #F87171)",
        "neutral": "linear-gradient(90deg, #57453A, #A89080)",
    }
    barra = gradientes.get(tom, gradientes["coffee"])

    st.markdown(
        f"""
<div class="erp-kpi-card">
    <div class="erp-kpi-bar" style="background: {barra};"></div>
    <div class="erp-kpi-top">
        <span class="erp-kpi-label">{html.escape(label)}</span>
        <span class="erp-kpi-icon">{icone}</span>
    </div>
    <div class="erp-kpi-value">{html.escape(valor)}</div>
    <div class="erp-kpi-sub">{html.escape(subtexto)}</div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_identity(nome: str, email: str) -> None:
    partes = [p for p in (nome or "U").strip().split() if p]
    iniciais = (partes[0][0] + (partes[-1][0] if len(partes) > 1 else "")).upper()

    st.markdown(
        f"""
<div class="erp-sidebar-brand">
    <div class="erp-sidebar-brand-title">☕ ERP Cafeteria</div>
</div>
<div class="erp-user-card">
    <div class="erp-user-avatar">{html.escape(iniciais)}</div>
    <div>
        <div class="erp-user-name">{html.escape(nome)}</div>
        <div class="erp-user-email">{html.escape(email)}</div>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_login_card() -> None:
    st.markdown(
        """
<div class="erp-login-card">
    <div class="erp-login-banner">
        <div class="erp-login-logo">☕</div>
        <div class="erp-login-title">ERP Cafeteria & Confeitaria</div>
        <p>Sistema de Gestão</p>
    </div>
    <div class="erp-login-body">
        Entre com sua conta Google autorizada para acessar o sistema.
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )