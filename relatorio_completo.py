# relatorio_completo.py
import os
import sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime

DB_PATH = os.path.join("dados", "smartstock.db")
GRAF_DIR = "graficos_salvos"
OUT_DIR = "relatorios"

def gerar_relatorio_completo():
    os.makedirs(OUT_DIR, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    arquivo = os.path.join(OUT_DIR, f"relatorio_completo_{now}.pdf")
    c = canvas.Canvas(arquivo, pagesize=A4)
    largura, altura = A4

    # Capa simples
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(largura/2, altura - 80, "Relatório - SmartStock Plus")
    c.setFont("Helvetica", 12)
    c.drawCentredString(largura/2, altura - 100, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    # Conectar DB
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT nome, categoria, quantidade, validade FROM estoque")
    produtos = cursor.fetchall()
    conn.close()

    c.showPage()
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, altura - 50, "Produtos cadastrados:")
    y = altura - 70
    c.setFont("Helvetica", 10)
    for p in produtos:
        linha = f"- {p[0]} | Cat: {p[1]} | Qtde: {p[2]} | Validade: {p[3]}"
        c.drawString(40, y, linha)
        y -= 14
        if y < 80:
            c.showPage()
            y = altura - 50

    # inserir até 2 gráficos recentes
    c.showPage()
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, altura - 50, "Gráficos recentes:")
    graficos = []
    if os.path.exists(GRAF_DIR):
        files = [f for f in os.listdir(GRAF_DIR) if f.endswith(".png")]
        files.sort(reverse=True)
        graficos = files[:2]
    y = altura - 120
    for g in graficos:
        caminho = os.path.join(GRAF_DIR, g)
        try:
            c.drawImage(caminho, 40, y-200, width=500, height=200)
            y -= 220
            if y < 120:
                c.showPage()
                y = altura - 120
        except:
            continue

    c.save()
    return arquivo
