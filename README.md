# ☕ ERP Cafeteria & Confeitaria

Sistema Integrado de Gestão (ERP) desenvolvido para a disciplina de **Sistemas de Informação** — Bacharelado em Ciência da Computação (UFAPE).

A aplicação integra os principais processos operacionais e financeiros de uma cafeteria/confeitaria em um único banco de dados relacional, garantindo rastreabilidade ponta a ponta entre **Cadastros, Compras, Produção, Vendas, Estoque e Financeiro**.

---

## 🛠️ Stack Tecnológica

* **Linguagem:** Python 3.12+
* **Interface e Servidor Web:** Streamlit
* **Autenticação:** Google OAuth 2.0 via `st.login()` + Authlib / HTTPX
* **Banco de Dados:** PostgreSQL (hospedado no Supabase) via `psycopg2-binary`
* **Manipulação de Dados:** Pandas

---

## 🏗️ Arquitetura do Projeto

O projeto adota separação em camadas para isolar regras de negócio, acesso a dados e interface:

```text
erp-cafeteria-si/
├── .streamlit/
│   ├── config.toml                # Paleta de cores e tema base
│   └── secrets.toml.example       # Modelo de credenciais (sem senhas reais)
├── database/
│   ├── connection.py              # Gestão de conexões e transações SQL
│   └── schema.sql                 # Script DDL completo das 13 tabelas e índices
├── services/
│   ├── auth_service.py            # Autenticação Google e registro de acessos
│   ├── cadastros_service.py       # CRUD de Fornecedores, Clientes, Itens e Receitas
│   ├── compras_service.py         # Compras, custo médio ponderado e estornos
│   ├── estoque_service.py         # Posição de saldos, ajustes e auditoria
│   ├── producao_service.py        # Ordens de produção com baixa pela ficha técnica
│   ├── vendas_service.py          # Vendas, margem bruta, comprovante e estornos
│   └── financeiro_service.py      # Fluxo de caixa, baixas e lançamentos manuais
├── views/
│   ├── ui_theme.py                # Design System centralizado (CSS e componentes)
│   ├── cadastros_view.py
│   ├── compras_view.py
│   ├── estoque_view.py
│   ├── producao_view.py
│   ├── vendas_view.py
│   └── financeiro_view.py
├── app.py                         # Ponto de entrada, controle de sessão e navegação
└── requirements.txt               # Dependências Python
```

---

## ⚙️ Módulos e Principais Regras de Negócio

1. **Autenticação (Google OAuth):** acesso restrito a contas autenticadas, com registro automático de último acesso na tabela `usuarios`.
2. **Cadastros:** CRUD completo de Fornecedores, Clientes, Insumos, Produtos Finais e Fichas Técnicas (Receitas). Novos itens iniciam com estoque zero (alterações de saldo só ocorrem via módulos operacionais), registros com histórico não podem ser excluídos (apenas inativados) e o custo dos produtos é recalculado automaticamente a partir da receita.
3. **Compras:** carrinho de múltiplos itens com gravação em transação atômica (`FOR UPDATE`), entrada automática no Estoque, cálculo de **custo médio ponderado** (atualizando receitas vinculadas), criação automática da **Despesa / Conta a Pagar** no Financeiro e cancelamento com estorno seguro.
4. **Produção (Operacional):** simulação prévia de consumo de insumos pela Ficha Técnica, bloqueio de produção quando falta estoque, baixa automática de insumos + entrada do lote produzido em transação única e estorno seguro.
5. **Vendas:** carrinho com seleção rápida de *Consumidor Final (Balcão)* ou cliente cadastrado, validação de saldo disponível, registro do custo no momento da venda (cálculo de margem bruta), geração automática de **Receita** no Financeiro e emissão de comprovante (`.txt`).
6. **Estoque:** visão em tempo real com alertas de itens zerados ou abaixo do mínimo, ajustes manuais auditáveis com justificativa obrigatória (sem permitir saldo negativo) e extrato imutável de todas as movimentações.
7. **Financeiro:** fluxo de caixa consolidado (realizado vs. projetado), alertas de vencimento, baixa de contas pendentes, lançamentos manuais/operacionais, gráfico por categoria e exportação em `.csv`. Lançamentos originados de Compras ou Vendas só podem ser cancelados pelo módulo de origem para manter a integridade entre caixa e estoque.

---

## 🚀 Como Executar Localmente

### 1. Pré-requisitos
* Python 3.11 ou superior
* Banco de dados PostgreSQL (local ou Supabase)
* Credenciais OAuth 2.0 (Web Application) no Google Cloud Console

### 2. Criar o banco de dados
Execute o script `database/schema.sql` no seu banco PostgreSQL (ou no **SQL Editor** do Supabase). Ele cria as 13 tabelas, restrições `CHECK`, índices e o cliente padrão `Consumidor Final (Balcão)`.

### 3. Configurar o ambiente virtual e dependências
No terminal, dentro da raiz do projeto:

```bash
python -m venv .venv
```

Ative o ambiente virtual:
* **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
* **Linux / macOS:** `source .venv/bin/activate`

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

### 4. Configurar credenciais locais
Copie o arquivo `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha:
* `[database].url`: string de conexão PostgreSQL;
* `[auth]`: `client_id`, `client_secret`, `cookie_secret` (string aleatória) e `redirect_uri` (`http://localhost:8501/oauth2callback`).

> **Segurança:** o arquivo `.streamlit/secrets.toml` está listado no `.gitignore` e não deve ser versionado nem incluído em pacotes de entrega.

### 5. Iniciar a aplicação

```bash
python -m streamlit run app.py
```

Acesse no navegador: `http://localhost:8501`.