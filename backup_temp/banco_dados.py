import sqlite3
from datetime import datetime

DB_PATH = "dados/smartstock.db"

def conectar():
    return sqlite3.connect(DB_PATH)

def criar_tabelas():
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                categoria TEXT,
                quantidade INTEGER,
                validade TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                produto_id INTEGER,
                acao TEXT,
                data TEXT,
                FOREIGN KEY (produto_id) REFERENCES produtos (id)
            )
        """)
        conn.commit()

def inserir_produto(nome, categoria, quantidade, validade):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO produtos (nome, categoria, quantidade, validade) VALUES (?, ?, ?, ?)",
                       (nome, categoria, quantidade, validade))
        conn.commit()

def listar_produtos():
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM produtos")
        return cursor.fetchall()

def atualizar_produto(produto_id, nome, categoria, quantidade, validade):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE produtos
            SET nome = ?, categoria = ?, quantidade = ?, validade = ?
            WHERE id = ?
        """, (nome, categoria, quantidade, validade, produto_id))
        conn.commit()

def remover_produto(produto_id):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        conn.commit()

def registrar_historico(produto_id, acao):
    with conectar() as conn:
        cursor = conn.cursor()
        data = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        cursor.execute("INSERT INTO historico (produto_id, acao, data) VALUES (?, ?, ?)",
                       (produto_id, acao, data))
        conn.commit()
