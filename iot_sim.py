import random
import time
from datetime import datetime
import banco_dados # Para registrar a medição no DB

# SIMULAÇÃO DO ESTOQUE INICIAL em MEMÓRIA
# Mapeamento ID do Produto: (Peso/Quantidade Máxima, Taxa de Consumo Médio)
PRODUTOS_MONITORADOS = {
    # Supondo que você crie estes IDs no seu recria_banco.py
    1: (50.0, 0.25, "KG"), # Cimento 
    2: (100, 1.5, "UN") # Parafusos
}

# Estado mutável do estoque (para simulação de consumo)
ESTADO_ATUAL = {
    1: 45.0, 
    2: 90.0
}

def simular_consumo():
    global ESTADO_ATUAL
    
    for produto_id, (max_val, taxa_consumo, unidade) in PRODUTOS_MONITORADOS.items():
        # Simula consumo aleatório (pode ser negativo para simular adição)
        consumo = random.uniform(0.1, taxa_consumo) 
        
        # O novo estado é o atual menos o consumo
        novo_estado = max(0.0, ESTADO_ATUAL[produto_id] - consumo)
        
        # Simulação de reposição aleatória para manter o consumo rodando
        if novo_estado < max_val * 0.1: # Se estiver em 10% do limite, repõe 80%
            novo_estado = max_val * 0.8 
            
        ESTADO_ATUAL[produto_id] = novo_estado
        
        # -----------------------------------------------------------
        # INGESTÃO DE DADOS (Substitui o salvamento em CSV)
        # -----------------------------------------------------------
        try:
            # Chama a função de ingestão que salva na tabela medicoes_iot
            banco_dados.registrar_medicao_iot(produto_id, novo_estado, unidade)
        except Exception as e:
            # É importante que o simulador continue, mesmo que a gravação falhe.
            print(f"Erro ao registrar IoT no DB: {e}")
            
    # Adicione a função 'publicar_iot_mqtt' aqui se quiser simular a comunicação Cloud
    # ...
    
    # print(f"✅ Dados IoT simulados para consumo e registrados no DB.")

def simular_iot():
    """Função chamada pelo interface.py"""
    simular_consumo()
    # CSV Log de Temp/Umid removido, pois o foco é o consumo no DB.
    # Se quiser manter o log de Temp/Umid, insira a lógica CSV aqui,
    # mas ajuste o `graficos_iot.py` para ler o DB para o consumo principal.