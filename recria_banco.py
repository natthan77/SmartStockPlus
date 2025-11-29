# recria_banco.py
import os
import sqlite3

DB_DIR = "dados"
DB_PATH = os.path.join(DB_DIR, "smartstock.db")

def remover_banco():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("Banco antigo removido:", DB_PATH)
    else:
        print("Nenhum banco antigo encontrado. Será criado um novo.")

def criar_banco_novo():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # tabela estoque com as colunas necessárias
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS estoque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT,
            quantidade INTEGER NOT NULL,
            validade TEXT
        )
    ''')

    # tabela historico para registrar entradas/saidas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produto_id INTEGER,
            nome TEXT,
            tipo TEXT,        -- 'entrada' ou 'saida'
            quantidade INTEGER,
            timestamp TEXT
        )
    ''')

    conn.commit()
    conn.close()
    print("Novo banco criado em:", DB_PATH)

if __name__ == "__main__":
    confirmar = input("Tem certeza que quer recriar o banco (dados antigos serão perdidos)? (sim/nao): ").strip().lower()
    if confirmar in ("sim", "s"):
        remover_banco()
        criar_banco_novo()
    else:
        print("Operação cancelada.")
