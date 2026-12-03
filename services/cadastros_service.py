import psycopg2
from database.connection import execute_query, fetch_all, fetch_one


def _limpar_texto(valor: str | None) -> str | None:
    if valor is None:
        return None
    texto = valor.strip()
    return texto if texto else None


# =========================
# FORNECEDORES
# =========================
def listar_fornecedores(apenas_ativos: bool = False) -> list[dict]:
    filtro = "WHERE ativo = TRUE" if apenas_ativos else ""
    return fetch_all(
        f"""
        SELECT id, nome, cnpj_cpf, telefone, email, ativo, criado_em
        FROM fornecedores
        {filtro}
        ORDER BY nome;
        """
    )


def criar_fornecedor(nome: str, cnpj_cpf: str, telefone: str, email: str) -> None:
    nome_limpo = _limpar_texto(nome)
    if not nome_limpo:
        raise ValueError("O nome do fornecedor é obrigatório.")

    try:
        execute_query(
            """
            INSERT INTO fornecedores (nome, cnpj_cpf, telefone, email)
            VALUES (%s, %s, %s, %s);
            """,
            (
                nome_limpo,
                _limpar_texto(cnpj_cpf),
                _limpar_texto(telefone),
                _limpar_texto(email),
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe um fornecedor cadastrado com este CNPJ/CPF.")


def atualizar_fornecedor(
    fornecedor_id: int,
    nome: str,
    cnpj_cpf: str,
    telefone: str,
    email: str,
    ativo: bool,
) -> None:
    nome_limpo = _limpar_texto(nome)
    if not nome_limpo:
        raise ValueError("O nome do fornecedor é obrigatório.")

    try:
        execute_query(
            """
            UPDATE fornecedores
            SET nome = %s, cnpj_cpf = %s, telefone = %s, email = %s, ativo = %s
            WHERE id = %s;
            """,
            (
                nome_limpo,
                _limpar_texto(cnpj_cpf),
                _limpar_texto(telefone),
                _limpar_texto(email),
                ativo,
                fornecedor_id,
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe outro fornecedor cadastrado com este CNPJ/CPF.")


def excluir_fornecedor(fornecedor_id: int) -> None:
    try:
        execute_query("DELETE FROM fornecedores WHERE id = %s;", (fornecedor_id,))
    except psycopg2.errors.ForeignKeyViolation:
        raise ValueError(
            "Este fornecedor já possui compras vinculadas e não pode ser excluído. "
            "Para mantê-lo fora de uso, desmarque a opção 'Ativo' na edição."
        )


# =========================
# CLIENTES
# =========================
def listar_clientes(apenas_ativos: bool = False) -> list[dict]:
    filtro = "WHERE ativo = TRUE" if apenas_ativos else ""
    return fetch_all(
        f"""
        SELECT id, nome, cpf_cnpj, telefone, email, ativo, criado_em
        FROM clientes
        {filtro}
        ORDER BY nome;
        """
    )


def criar_cliente(nome: str, cpf_cnpj: str, telefone: str, email: str) -> None:
    nome_limpo = _limpar_texto(nome)
    if not nome_limpo:
        raise ValueError("O nome do cliente é obrigatório.")

    try:
        execute_query(
            """
            INSERT INTO clientes (nome, cpf_cnpj, telefone, email)
            VALUES (%s, %s, %s, %s);
            """,
            (
                nome_limpo,
                _limpar_texto(cpf_cnpj),
                _limpar_texto(telefone),
                _limpar_texto(email),
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe um cliente cadastrado com este CPF/CNPJ.")


def atualizar_cliente(
    cliente_id: int,
    nome: str,
    cpf_cnpj: str,
    telefone: str,
    email: str,
    ativo: bool,
) -> None:
    nome_limpo = _limpar_texto(nome)
    if not nome_limpo:
        raise ValueError("O nome do cliente é obrigatório.")

    try:
        execute_query(
            """
            UPDATE clientes
            SET nome = %s, cpf_cnpj = %s, telefone = %s, email = %s, ativo = %s
            WHERE id = %s;
            """,
            (
                nome_limpo,
                _limpar_texto(cpf_cnpj),
                _limpar_texto(telefone),
                _limpar_texto(email),
                ativo,
                cliente_id,
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe outro cliente cadastrado com este CPF/CNPJ.")


def excluir_cliente(cliente_id: int) -> None:
    cliente = fetch_one("SELECT cpf_cnpj FROM clientes WHERE id = %s;", (cliente_id,))
    if cliente and cliente["cpf_cnpj"] == "00000000000":
        raise ValueError("O cliente padrão 'Consumidor Final (Balcão)' não pode ser excluído.")

    try:
        execute_query("DELETE FROM clientes WHERE id = %s;", (cliente_id,))
    except psycopg2.errors.ForeignKeyViolation:
        raise ValueError(
            "Este cliente já possui vendas registradas e não pode ser excluído. "
            "Para mantê-lo fora de uso, desmarque a opção 'Ativo' na edição."
        )


# =========================
# ITENS (INSUMOS E PRODUTOS)
# =========================
def listar_itens(tipo: str | None = None, apenas_ativos: bool = False) -> list[dict]:
    condicoes = []
    params = []
    if tipo in ("INSUMO", "PRODUTO"):
        condicoes.append("tipo = %s")
        params.append(tipo)
    if apenas_ativos:
        condicoes.append("ativo = TRUE")

    where_sql = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    return fetch_all(
        f"""
        SELECT
            id, nome, tipo, categoria, unidade_medida,
            custo_unitario, preco_venda, estoque_atual, estoque_minimo,
            ativo, criado_em
        FROM itens
        {where_sql}
        ORDER BY tipo, nome;
        """,
        tuple(params) if params else None,
    )


def criar_item(
    nome: str,
    tipo: str,
    categoria: str,
    unidade_medida: str,
    custo_unitario: float,
    preco_venda: float,
    estoque_minimo: float,
) -> None:
    nome_limpo = _limpar_texto(nome)
    categoria_limpa = _limpar_texto(categoria)

    if not nome_limpo:
        raise ValueError("O nome do item é obrigatório.")
    if not categoria_limpa:
        raise ValueError("A categoria do item é obrigatória.")
    if custo_unitario < 0 or preco_venda < 0 or estoque_minimo < 0:
        raise ValueError("Custo, preço de venda e estoque mínimo não podem ser negativos.")

    if tipo == "PRODUTO":
        if preco_venda <= 0:
            raise ValueError("Produtos finais devem ter preço de venda maior que zero.")
    else:
        preco_venda = 0.0

    try:
        execute_query(
            """
            INSERT INTO itens (
                nome, tipo, categoria, unidade_medida,
                custo_unitario, preco_venda, estoque_atual, estoque_minimo
            )
            VALUES (%s, %s, %s, %s, %s, %s, 0, %s);
            """,
            (
                nome_limpo,
                tipo,
                categoria_limpa,
                unidade_medida,
                custo_unitario,
                preco_venda,
                estoque_minimo,
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe um item cadastrado com este nome.")


def atualizar_item(
    item_id: int,
    nome: str,
    tipo: str,
    categoria: str,
    unidade_medida: str,
    custo_unitario: float,
    preco_venda: float,
    estoque_minimo: float,
    ativo: bool,
) -> None:
    nome_limpo = _limpar_texto(nome)
    categoria_limpa = _limpar_texto(categoria)

    if not nome_limpo:
        raise ValueError("O nome do item é obrigatório.")
    if not categoria_limpa:
        raise ValueError("A categoria do item é obrigatória.")
    if custo_unitario < 0 or preco_venda < 0 or estoque_minimo < 0:
        raise ValueError("Custo, preço de venda e estoque mínimo não podem ser negativos.")

    if tipo == "PRODUTO":
        if preco_venda <= 0:
            raise ValueError("Produtos finais devem ter preço de venda maior que zero.")
    else:
        preco_venda = 0.0

    try:
        execute_query(
            """
            UPDATE itens
            SET
                nome = %s,
                categoria = %s,
                unidade_medida = %s,
                custo_unitario = %s,
                preco_venda = %s,
                estoque_minimo = %s,
                ativo = %s
            WHERE id = %s;
            """,
            (
                nome_limpo,
                categoria_limpa,
                unidade_medida,
                custo_unitario,
                preco_venda,
                estoque_minimo,
                ativo,
                item_id,
            ),
        )
    except psycopg2.errors.UniqueViolation:
        raise ValueError("Já existe outro item cadastrado com este nome.")

    # Se o custo de um insumo mudou, atualiza o custo dos produtos que usam esse insumo
    if tipo == "INSUMO":
        produtos_afetados = fetch_all(
            "SELECT DISTINCT produto_id FROM fichas_tecnicas WHERE insumo_id = %s;",
            (item_id,),
        )
        for row in produtos_afetados:
            recalcular_custo_produto(row["produto_id"])


def excluir_item(item_id: int) -> None:
    try:
        execute_query("DELETE FROM itens WHERE id = %s;", (item_id,))
    except psycopg2.errors.ForeignKeyViolation:
        raise ValueError(
            "Este item já está vinculado a fichas técnicas, compras, produção ou vendas. "
            "Para mantê-lo fora de uso, desmarque a opção 'Ativo' na edição."
        )


# =========================
# FICHAS TÉCNICAS (RECEITAS)
# =========================
def listar_ficha_tecnica(produto_id: int) -> list[dict]:
    return fetch_all(
        """
        SELECT
            ft.id,
            ft.produto_id,
            ft.insumo_id,
            i.nome AS insumo_nome,
            i.unidade_medida,
            ft.quantidade_necessaria,
            i.custo_unitario,
            ROUND((ft.quantidade_necessaria * i.custo_unitario)::numeric, 2) AS custo_parcial
        FROM fichas_tecnicas ft
        JOIN itens i ON i.id = ft.insumo_id
        WHERE ft.produto_id = %s
        ORDER BY i.nome;
        """,
        (produto_id,),
    )


def recalcular_custo_produto(produto_id: int) -> None:
    execute_query(
        """
        UPDATE itens
        SET custo_unitario = COALESCE(
            (
                SELECT ROUND(SUM(ft.quantidade_necessaria * ins.custo_unitario)::numeric, 2)
                FROM fichas_tecnicas ft
                JOIN itens ins ON ins.id = ft.insumo_id
                WHERE ft.produto_id = %s
            ),
            0
        )
        WHERE id = %s AND tipo = 'PRODUTO';
        """,
        (produto_id, produto_id),
    )


def salvar_ingrediente_ficha(
    produto_id: int, insumo_id: int, quantidade_necessaria: float
) -> None:
    if quantidade_necessaria <= 0:
        raise ValueError("A quantidade necessária deve ser maior que zero.")

    execute_query(
        """
        INSERT INTO fichas_tecnicas (produto_id, insumo_id, quantidade_necessaria)
        VALUES (%s, %s, %s)
        ON CONFLICT (produto_id, insumo_id)
        DO UPDATE SET quantidade_necessaria = EXCLUDED.quantidade_necessaria;
        """,
        (produto_id, insumo_id, quantidade_necessaria),
    )
    recalcular_custo_produto(produto_id)


def remover_ingrediente_ficha(ficha_id: int, produto_id: int) -> None:
    execute_query("DELETE FROM fichas_tecnicas WHERE id = %s;", (ficha_id,))
    recalcular_custo_produto(produto_id)