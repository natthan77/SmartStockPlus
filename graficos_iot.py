import matplotlib.pyplot as plt
import pandas as pd
import sqlite3
import os
import random
from datetime import datetime

# Importa a função de conexão do seu módulo
import banco_dados 

# Garante que a pasta de salvamento exista
os.makedirs("graficos_salvos", exist_ok=True)


def gerar_grafico_iot():
    """
    Sua função original: Gera o gráfico de séries temporais de Temperatura e Umidade 
    a partir do log_iot.csv (para IoT Ambiental).
    """
    caminho_log = "dados/log_iot.csv"
    
    if not os.path.exists(caminho_log):
        # Cria o arquivo e retorna (Não há dados ainda)
        with open(caminho_log, "w") as f:
            f.write("tempo,temperatura,umidade\n")
        return None

    tempos_str, temperaturas, umidades = [], [], []

    # Lê o arquivo CSV
    with open(caminho_log, "r") as f:
        next(f)  # pula cabeçalho
        for linha in f:
            if not linha.strip():
                continue
            try:
                t, temp, umi = linha.strip().split(",")
                tempos_str.append(t)
                temperaturas.append(float(temp))
                umidades.append(float(umi))
            except ValueError:
                continue # Ignora linhas com dados mal formados

    if not tempos_str:
        return None

    # Plotagem
    plt.figure(figsize=(10, 5))
    plt.plot(tempos_str, temperaturas, label="Temperatura (°C)", color="red", linestyle='-')
    plt.plot(tempos_str, umidades, label="Umidade (%)", color="blue", linestyle='--')
    
    plt.title("Monitoramento IoT Ambiental")
    plt.xlabel("Tempo (Hora:Minuto:Segundo)")
    plt.ylabel("Leituras")
    plt.legend()
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    # Salvar gráfico
    caminho_img = "graficos_salvos/grafico_iot_ambiente.png" # Nome ligeiramente alterado para distinção
    os.makedirs("graficos_salvos", exist_ok=True)
    plt.savefig(caminho_img)
    plt.close()

    return caminho_img


def grafico_consumo_series_temporais(produto_id, nome_produto):
    """
    Função NOVO BIG DATA: Gera um gráfico de séries temporais do valor_bruto
    para um produto específico, usando os dados da tabela medicoes_iot.
    """
    try:
        conn = banco_dados.conectar()
        query = f"""
            SELECT data_hora, valor_bruto
            FROM medicoes_iot
            WHERE produto_id = {produto_id}
            ORDER BY data_hora
        """
        df = pd.read_sql_query(query, conn)
        conn.close()

        if df.empty:
            print(f"Aviso: Não há dados de consumo IoT para o produto '{nome_produto}'.")
            return

        df['data_hora'] = pd.to_datetime(df['data_hora'])
        df = df.set_index('data_hora')

        # Plota a série temporal da medição bruta do sensor (Peso/Quantidade)
        plt.figure(figsize=(12, 6))
        plt.plot(df.index, df['valor_bruto'], 
                 label=f'Medição Bruta (Peso/Qtde) de {nome_produto}', 
                 color='#0d6efd', linewidth=2)
        
        plt.title(f'Série Temporal de Estoque em Tempo Real: {nome_produto} (Big Data IoT)', 
                  fontsize=14)
        plt.xlabel('Data e Hora da Medição', fontsize=12)
        plt.ylabel('Valor do Sensor (Kg ou Unidades)', fontsize=12)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend()
        plt.xticks(rotation=30, ha='right')
        plt.tight_layout()
        
        # Salva o gráfico
        filename = f"grafico_consumo_iot_{nome_produto.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = os.path.join("graficos_salvos", filename)
        plt.savefig(path)
        plt.close()
        return path

    except Exception as e:
        print(f"Erro ao gerar gráfico de Séries Temporais: {e}")
        return None