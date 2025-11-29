import matplotlib.pyplot as plt
import os
import sqlite3
from datetime import datetime

# Importa o módulo de conexão com o banco de dados
import banco_dados 

def grafico_estoque(produtos):
    """
    Função original: Gera um gráfico de barras simples do estoque atual.
    """
    nomes = [p[1] for p in produtos]
    quantidades = [p[3] for p in produtos]

    plt.figure(figsize=(8, 4))
    plt.bar(nomes, quantidades)
    plt.xlabel("Produtos")
    plt.ylabel("Quantidade")
    plt.title("Estoque Atual")
    plt.xticks(rotation=45, ha='right') # Adicionado rotação para melhor visualização
    plt.tight_layout()

    caminho = "graficos_salvos/grafico_estoque.png"
    os.makedirs("graficos_salvos", exist_ok=True)
    plt.savefig(caminho)
    plt.close() # Melhor prática: fechar a figura após salvar
    # plt.show() # Descomente se quiser que a janela apareça automaticamente
    return caminho


def gerar_grafico_categoria():
    """
    NOVA FUNÇÃO: Gera um gráfico de pizza mostrando a distribuição de itens por categoria.
    """
    try:
        conn = banco_dados.conectar()
        cursor = conn.cursor()
        
        # Consulta para agrupar e somar a quantidade por categoria
        cursor.execute("""
            SELECT categoria, SUM(quantidade) 
            FROM produtos 
            GROUP BY categoria
            HAVING SUM(quantidade) > 0 
            ORDER BY SUM(quantidade) DESC
        """)
        dados = cursor.fetchall()
        conn.close()

        if not dados:
            print("Não há dados no estoque para gerar o gráfico de categoria.")
            return

        # Prepara dados para o gráfico de pizza
        categorias = [d[0] if d[0] else 'Sem Categoria' for d in dados]
        quantidades = [d[1] for d in dados]
        
        # Plotagem
        plt.figure(figsize=(8, 8))
        # Adiciona a porcentagem dentro de cada fatia
        plt.pie(quantidades, labels=categorias, autopct='%1.1f%%', startangle=90, 
                wedgeprops={'edgecolor': 'black'})
        
        plt.title("Distribuição de Estoque por Categoria")
        plt.axis('equal') # Garante que o gráfico de pizza seja circular
        plt.tight_layout()
        
        # Salva o gráfico com um timestamp
        caminho_img = os.path.join("graficos_salvos", f"grafico_categoria_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        os.makedirs("graficos_salvos", exist_ok=True)
        plt.savefig(caminho_img)
        plt.close()
        
        print(f"Gráfico de Categoria salvo em: {caminho_img}")

    except sqlite3.OperationalError as e:
        print(f"❌ Erro SQL ao gerar gráfico de categoria: {e}. A tabela 'produtos' pode estar incorreta.")
    except Exception as e:
        print(f"❌ Erro ao gerar gráfico de categoria: {e}")

# Exemplo de execução direta (apenas para teste)
if __name__ == "__main__":
    print("Execute pelo interface.py após iniciar a simulação IoT.")
    # Exemplo de chamada da função original para teste (descomente se necessário)
    # grafico_estoque([ (1, "Arroz", "Comida", 10, "2026-01-01") ])