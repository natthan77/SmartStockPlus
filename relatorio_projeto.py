# relatorio_projeto.py
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime
import os

OUT_DIR = "relatorios"

INSTITUICAO = "Unifavip Wyden"
NOME_PROJETO = "SmartStock Plus - Sistema Inteligente de Estoque"
INTEGRANTES = "Nathan Alberto (substitua se quiser)"
ORIENTADOR = "Anderson Bispo (substitua)"
CIDADE = "Caruaru, PE"
ANO = "2025.2"

SECOES = {
    "Diagnóstico e Teorização": (
        "O projeto SmartStock Plus foi desenvolvido para auxiliar proprietários de pequenos comércios "
        "no controle de estoque. O sistema integra conceitos de Big Data e IoT de forma simples."
    ),
    "Planejamento e Desenvolvimento": (
        "Desenvolvimento em etapas: especificação, implementação em Python com SQLite, criação de interface, "
        "simulação IoT e geração de relatórios e gráficos."
    ),
    "Metodologia": (
        "Metodologia incremental: cada módulo foi testado isoladamente antes da integração final. "
        "Foram usadas as bibliotecas pandas, matplotlib e reportlab."
    ),
    "Resultados e Discussão": (
        "O sistema permite cadastrar produtos, gerar gráficos, simular eventos IoT, criar relatórios em PDF e CSV, "
        "e fornece alertas de validade e estoque baixo. O principal diferencial é a integração entre coleta (IoT), "
        "armazenamento (SQLite) e análise (gráficos/relatórios)."
    ),
    "Considerações Finais": (
        "Futuras melhorias: integração com sensores reais (MQTT), backup em nuvem, autenticação e interface web."
    )
}

def gerar_projeto_pdf():
    os.makedirs(OUT_DIR, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    arquivo = os.path.join(OUT_DIR, f"relatorio_projeto_{now}.pdf")
    c = canvas.Canvas(arquivo, pagesize=A4)
    largura, altura = A4

    # capa
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(largura/2, altura - 120, INSTITUICAO)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(largura/2, altura - 160, NOME_PROJETO)
    c.setFont("Helvetica", 12)
    c.drawCentredString(largura/2, altura - 200, f"Integrantes: {INTEGRANTES}")
    c.drawCentredString(largura/2, altura - 220, f"Orientador: {ORIENTADOR}")
    c.drawCentredString(largura/2, 60, f"{ANO} - {CIDADE}")

    c.showPage()
    y = altura - 40
    for titulo, texto in SECOES.items():
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, y, titulo)
        y -= 18
        c.setFont("Helvetica", 11)
        text_obj = c.beginText(40, y)
        text_obj.setLeading(14)
        words = texto.split(" ")
        line = ""
        max_width = largura - 80
        for w in words:
            if c.stringWidth(line + " " + w, "Helvetica", 11) < max_width:
                line = (line + " " + w).strip()
            else:
                text_obj.textLine(line)
                line = w
        if line:
            text_obj.textLine(line)
        c.drawText(text_obj)
        y = text_obj.getY() - 20
        if y < 80:
            c.showPage()
            y = altura - 40

    c.save()
    return arquivo

if __name__ == "__main__":
    path = gerar_projeto_pdf()
    print("Relatório do projeto salvo em:", path)
