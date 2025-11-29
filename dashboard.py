# dashboard.py - Painel de Visualizacao do Smart Stock Plus

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime

# Modulos do projeto
import banco_dados
import funcoes 
import graficos_iot

# --- Configuracoes Iniciais do Streamlit ---
st.set_page_config(
    page_title="Smart Stock Plus Dashboard",
    layout="wide",
)

# --- Funcoes de Ajuda para Carregar Dados ---

@st.cache_data(ttl=5) # Cache para recarregar dados a cada 5 segundos
def load_data():
    """Carrega produtos, calcula ROP e retorna dados para o dashboard."""
    
    # Parametros ROP fixos (Nota: Os parametros individuais do produto sao usados se existirem no DB)
    LEAD_TIME_DIAS_DEFAULT = 7 
    ESTOQUE_SEGURANCA_DEFAULT = 15
    
    # Nomes das colunas esperadas (8 COLUNAS)
    COLUNAS_DB = ['id', 'Nome', 'Categoria', 'Quantidade', 'Validade', 'Preco', 'LeadTime', 'EstoqueMin']
    
    try:
        produtos = banco_dados.listar_produtos()
        
        if not produtos:
            return pd.DataFrame(), pd.DataFrame()

        # CORRECAO: Cria DataFrame com os 8 nomes de coluna explicitos
        df = pd.DataFrame(produtos, columns=COLUNAS_DB)
        
        alertas = []
        for index, row in df.iterrows():
            pid = row['id']
            qt = row['Quantidade']
            
            # Tenta usar os parametros ROP do DB, senao usa o default
            lead_time = row['LeadTime'] if row['LeadTime'] else LEAD_TIME_DIAS_DEFAULT
            estoque_min = row['EstoqueMin'] if row['EstoqueMin'] else ESTOQUE_SEGURANCA_DEFAULT
            
            # Chama a logica de alerta de reposicao (funcoes.py)
            alerta_rop = funcoes.gerar_alerta_reposicao(pid, qt, lead_time, estoque_min)
            
            if alerta_rop['alerta']:
                alertas.append({
                    'Produto': row['Nome'],
                    'ROP': alerta_rop['rop'],
                    'Quantidade Atual': qt,
                    'Sugestão Pedido': int(alerta_rop['sugestao_pedido'])
                })
                
        return df, pd.DataFrame(alertas)
        
    except Exception as e:
        # Exibe erro de conexao e retorna DataFrames vazios para nao travar
        st.error(f"Erro ao carregar dados do banco. Por favor, verifique se o recria_banco.py foi executado e se todos os campos estao populados. Erro: {e}")
        return pd.DataFrame(), pd.DataFrame()


# --- Layout do Dashboard ---

st.title("Smart Stock Plus - Painel de Controle")
st.markdown("Monitoramento Inteligente e Alertas de Reposicao.")

df_produtos, df_alertas_rop = load_data()

# 1. Indicadores Chave (KPIs)
col1, col2, col3 = st.columns(3)

col1.metric(label="Total de Produtos Cadastrados", value=df_produtos.shape[0])
# CORRECAO: A coluna 'Quantidade' agora existe no DF
col2.metric(label="Quantidade Total em Estoque", value=df_produtos['Quantidade'].sum()) 
col3.metric(label="Alertas de Reposicao (ROP)", value=df_alertas_rop.shape[0])

st.markdown("---")

# 2. Alertas e Tabela
st.header("Status e Alertas Preditivos")

if not df_alertas_rop.empty:
    st.warning("**ATENCAO:** Produtos abaixo do Ponto de Reposicao (ROP) calculado!")
    st.dataframe(df_alertas_rop.set_index('Produto'), use_container_width=True)
else:
    st.success("Nenhum alerta de reposicao critico no momento.")

# 3. Graficos de Analise
st.markdown("---")
st.header("Analise de Dados de Consumo (Big Data)")

colA, colB = st.columns(2)

# Gráfico de Distribuicao por Categoria
with colB:
    st.markdown("#### Distribuicao por Categoria")
    
    if not df_produtos.empty:
        df_categorias = df_produtos.groupby('Categoria')['Quantidade'].sum().reset_index()
        
        fig2, ax2 = plt.subplots()
        ax2.pie(df_categorias['Quantidade'], labels=df_categorias['Categoria'], autopct='%1.1f%%', startangle=90)
        ax2.axis('equal') 
        ax2.set_title("Distribuicao de Estoque por Categoria") # Adicionado titulo
        
        st.pyplot(fig2)
    else:
        st.info("Nao ha dados de produtos para visualizacao de categoria.")

# Gráfico de Consumo (Séries Temporais - Destaque IoT)
with colA:
    st.markdown("#### Série Temporal de Consumo")
    
    if not df_produtos.empty:
        produto_selecionado = st.selectbox(
            "Selecione um Produto para ver a Serie Temporal:",
            options=df_produtos['Nome'].unique()
        )
        
        pid = df_produtos[df_produtos['Nome'] == produto_selecionado]['id'].iloc[0]
        
        try:
            # Chama a funcao de visualizacao que salva a imagem no disco
            path_grafico = graficos_iot.grafico_consumo_series_temporais(pid, produto_selecionado)
            
            # Exibe a imagem salva
            if path_grafico and os.path.exists(path_grafico):
                st.image(path_grafico)
            else:
                st.info("Inicie a Simulação IoT no aplicativo principal para gerar dados.")
                
        except Exception as e:
            st.error(f"Erro ao carregar o gráfico de Séries Temporais. O Traceback estara no terminal: {e}")
    else:
        st.info("Cadastre produtos para visualizacao.")


st.markdown("---")
st.sidebar.markdown(f"**Ultima Atualizacao:** {datetime.now().strftime('%H:%M:%S')}")