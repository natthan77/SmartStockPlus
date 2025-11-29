from datetime import datetime, timedelta
import banco_dados 

def gerar_sugestao_desconto(validade_str, preco_bruto):
    """
    Calcula uma sugestao de desconto (30% a 80%) para produtos proximos ao vencimento.
    Retorna a porcentagem de desconto sugerida (ex: 50).
    """
    if not preco_bruto or preco_bruto <= 0:
        return 0

    try:
        # Converte a string de validade para objeto datetime
        validade = datetime.strptime(validade_str, '%d/%m/%Y')
    except:
        return 0

    hoje = datetime.now()
    diferenca = validade - hoje
    dias = diferenca.days

    # Definir as faixas de proximidade e o desconto sugerido
    if dias <= 0:
        # CORRIGIDO: Se VENCIDO, o desconto para VENDA é 0. O produto precisa ser descartado.
        return 0 
    elif dias <= 7:
        # Uma semana para vencer
        return 70
    elif dias <= 15:
        # Duas semanas para vencer
        return 50
    elif dias <= 30:
        # Um mes para vencer (desconto minimo)
        return 30
    else:
        # Seguro (mais de um mes)
        return 0
    
def calcular_ponto_de_reposicao(produto_id, lead_time_dias, estoque_seguranca):
    """
    Calcula o Ponto de Reposicao (ROP) usando consumo medio real (Big Data).
    ROP = (Demanda Media Diaria * Lead Time) + Estoque de Seguranca.
    """
    
    # 1. Busca o consumo medio (assumindo 30 dias de analise)
    consumo_medio_diario = banco_dados.obter_consumo_medio_diario(produto_id, dias=30) 
    
    rop = (consumo_medio_diario * lead_time_dias) + estoque_seguranca
    
    return int(round(rop))

def gerar_alerta_reposicao(produto_id, quantidade_atual, lead_time_dias, estoque_seguranca):
    """Verifica se o produto atingiu o ROP e precisa de reposicao."""
    
    rop = calcular_ponto_de_reposicao(produto_id, lead_time_dias, estoque_seguranca)
    
    if quantidade_atual <= rop:
        # Sugestao de Reposicao para retornar ao estoque seguro
        consumo_medio = banco_dados.obter_consumo_medio_diario(produto_id, dias=30)
        sugestao_reposicao = max(0, rop + (consumo_medio * 7) - quantidade_atual)
        
        return {
            "alerta": True,
            "rop": rop,
            "mensagem": f"ABAIXO DO ROP ({rop}).", 
            "sugestao_pedido": sugestao_reposicao
        }
    else:
        return {"alerta": False, "rop": rop, "mensagem": f"Estoque seguro. ROP: {rop}."}

def validar_e_normalizar_iot(valor_bruto_sensor, valor_minimo=0, valor_maximo=1000):
    """
    Validacao basica para detecção de anomalia do sensor (Big Data).
    """
    try:
        valor = float(valor_bruto_sensor)
        
        if valor < valor_minimo or valor > valor_maximo:
            print(f"ANOMALIA: Medicao {valor} fora do range.")
            return False, "Anomalia de Sensor"
            
        return True, "OK"
        
    except ValueError:
        print(f"ERRO: Valor recebido nao e numerico.")
        return False, "Erro de Formato"