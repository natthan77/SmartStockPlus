import sqlite3
from datetime import datetime
from datetime import timedelta

DB_PATH = "dados/smartstock.db"

def conectar():
    return sqlite3.connect(DB_PATH)

def criar_tabelas():
    with conectar() as conn:
        cursor = conn.cursor()
        # Tabela de produtos (ESTOQUE PRINCIPAL) - ATUALIZADA COM NOVOS CAMPOS
        cursor.execute(""" 
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                categoria TEXT,
                quantidade INTEGER,
                validade TEXT,
                preco REAL,                         -- Preco de custo/venda
                lead_time_dias INTEGER,             -- Lead Time para ROP
                estoque_seguranca_minimo INTEGER    -- Estoque Minimo para ROP
            )
        """)
        # Tabela de histórico (para registro de entradas/saídas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                produto_id INTEGER,
                acao TEXT,
                data TEXT,
                FOREIGN KEY (produto_id) REFERENCES produtos (id)
            )
        """)
        # Tabela para ingestão de Big Data/Séries Temporais (IoT)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS medicoes_iot (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                produto_id INTEGER,
                data_hora TEXT NOT NULL,
                valor_bruto REAL NOT NULL, 
                unidade TEXT,
                FOREIGN KEY (produto_id) REFERENCES produtos (id)
            )
        """)
        conn.commit()

# --- Funções CRUD Completas ---

def inserir_produto(nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo):
    """Insere um novo produto com todos os 8 campos."""
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO produtos 
                (nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo))
            conn.commit()
    except Exception as e:
        print(f"Erro ao inserir produto: {e}")

def listar_produtos():
    """Seleciona todas as 8 colunas para uso na interface e analise."""
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo FROM produtos")
            return cursor.fetchall()
    except sqlite3.OperationalError as e:
        print(f"Erro SQL ao listar produtos: {e}. Execute recria_banco.py.")
        return [] 
    except Exception as e:
        print(f"Erro de conexão/leitura: {e}")
        return []

def obter_produto_por_id(produto_id):
    """NOVO: Obtém todos os 8 campos de um produto pelo seu ID (Essencial para Edição)."""
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo 
                FROM produtos 
                WHERE id = ?
            """, (produto_id,))
            return cursor.fetchone()
    except Exception as e:
        print(f"Erro ao obter produto por ID: {e}")
        return None


def atualizar_produto(produto_id, nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo):
    """Atualiza um produto com todos os 8 campos."""
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE produtos
                SET nome = ?, categoria = ?, quantidade = ?, validade = ?,
                    preco = ?, lead_time_dias = ?, estoque_seguranca_minimo = ?
                WHERE id = ?
            """, (nome, categoria, quantidade, validade, preco, lead_time_dias, estoque_seguranca_minimo, produto_id))
            conn.commit()
    except Exception as e:
        print(f"Erro ao atualizar produto: {e}")

def remover_produto(produto_id):
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
            conn.commit()
    except Exception as e:
        print(f"Erro ao remover produto: {e}")
    
def registrar_historico(produto_id, acao):
    data = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO historico (produto_id, acao, data) VALUES (?, ?, ?)",
                           (produto_id, acao, data))
            conn.commit()
    except Exception as e:
        print(f"Erro ao registrar histórico: {e}")

def atualizar_quantidade(produto_id, nova_quantidade):
    """Função otimizada para apenas atualizar a quantidade (usada por 'Ajustar Estoque')."""
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE produtos
            SET quantidade = ?
            WHERE id = ?
        """, (nova_quantidade, produto_id))
        conn.commit()


# --- FUNÇÕES IOT E ANÁLISE ---

def obter_produto_id_por_nome(nome_produto):
    """Retorna o ID de um produto para uso em funções de IoT/Histórico."""
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM produtos WHERE nome = ?", (nome_produto,))
        resultado = cursor.fetchone()
        return resultado[0] if resultado else None

def registrar_medicao_iot(produto_id, valor_bruto, unidade="UN"):
    """Função dedicada à ingestão de dados brutos do sensor IoT."""
    with conectar() as conn:
        cursor = conn.cursor()
        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3] 
        cursor.execute("""
            INSERT INTO medicoes_iot (produto_id, data_hora, valor_bruto, unidade)
            VALUES (?, ?, ?, ?)
        """, (produto_id, data_hora, valor_bruto, unidade))
        conn.commit()

def obter_consumo_medio_diario(produto_id, dias=30):
    """Calcula a demanda média diária usando os dados brutos da IoT para o cálculo do ROP."""
    data_limite = (datetime.now() - timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                MIN(valor_bruto), 
                MAX(valor_bruto)
            FROM medicoes_iot
            WHERE produto_id = ? AND data_hora >= ?
        """, (produto_id, data_limite))
        
        resultado = cursor.fetchone()
        if resultado and resultado[0] is not None and resultado[1] is not None:
            consumo_total = resultado[1] - resultado[0] 
            return max(0.01, consumo_total / dias) 
        return 0.01