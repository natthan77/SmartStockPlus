# SmartStock Plus

Sistema Inteligente de Controle de Estoque desenvolvido em Python, integrando princípios de Big Data e Indústria 4.0, com visualização em Dashboard Web.

## 1. Tecnologias & Aplicação

* **Tópicos de Big Data em Python:** Uso da biblioteca `pandas` para análise de **Séries Temporais** (`medicoes_iot`) e cálculo da **Demanda Média** ($D_{média}$), que fundamenta as decisões preditivas (ROP).
* **IoT, Indústria 4.0 e Cloud:** Simulação de sensores de peso para coleta de dados em **tempo real**, integração de lógica de **Ponto de Reposição Otimizado (ROP)** e arquitetura preparada para comunicação **MQTT**.
* **Inteligência de Negócios:** Análise de validade e sugestão de **desconto dinâmico** para redução de perdas.
* **Visualização:** Interface Desktop (Tkinter) para gestão e Dashboard Web (Streamlit) para monitoramento.

## 2. Instalação de Dependências

Para instalar todas as bibliotecas necessárias, execute o comando (certifique-se de que o `pip` esteja atualizado):

```bash
pip install -r requirements.txt
O projeto é dividido em dois módulos principais. Certifique-se de executar o passo 1 para iniciar o sistema:

## 3. Como Rodar o Projeto


A. Preparação e Aplicação Desktop (Em um Terminal)
Preparação do Banco: Execute este script para garantir que o banco de dados tenha as 8 colunas necessárias para o projeto (ROP/Preço):

Bash

python recria_banco.py
Iniciar a Interface: Execute o arquivo principal da aplicação:

Bash

python main.py
Iniciar o Fluxo IoT: Na janela do aplicativo, clique em "Iniciar IoT" para começar a alimentar o banco de dados com dados de consumo para as análises ROP.

B. Dashboard Web (Visualização em Tempo Real)
Execute o Streamlit (Em um NOVO terminal separado):

Bash

streamlit run dashboard.py
(O dashboard abrirá automaticamente em seu navegador, exibindo os alertas de ROP e os gráficos de Séries Temporais.)