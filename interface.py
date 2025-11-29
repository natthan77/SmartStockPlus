# interface.py - Smart Stock Plus (Versão Integrada FINAL e Corrigida)
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, date
import threading
import os
import time

# Módulos do projeto
import banco_dados
import graficos_estoque
import graficos_iot
import relatorio_completo
import relatorio_projeto
import iot_sim
import funcoes  # Importa funções de análise, ROP e DESCONTO

# Tema cores
BG = "#eef3f7"
FRAME_BG = "#ffffff"
BTN_PRIMARY = "#2d9cdb"
BTN_WARN = "#f0a500"
BTN_DANGER = "#e85d75"
BTN_OK = "#198754"
TEXT_COLOR = "#222222"

# utilitários de data
def parse_data_input(text):
    """Aceita 'DD/MM/YYYY' ou 'YYYY-MM-DD' -> retorna ISO 'YYYY-MM-DD' ou None."""
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(text, fmt).date()
            return dt.strftime("%Y-%m-%d")
        except Exception:
            continue
    return None

def format_data_display(iso_text):
    """Recebe 'YYYY-MM-DD' -> retorna 'DD/MM/YYYY' (ou string vazia)."""
    if not iso_text:
        return ""
    try:
        dt = datetime.strptime(iso_text, "%Y-%m-%d").date()
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return iso_text

def validade_text(iso_text):
    """Retorna texto amigável sobre validade: 'Vence em X dias' ou 'Venceu há X dias'."""
    if not iso_text:
        return ""
    try:
        dt = datetime.strptime(iso_text, "%Y-%m-%d").date()
        hoje = date.today()
        dias = (dt - hoje).days
        if dias < 0:
            return f"Venceu há {abs(dias)} dias"
        if dias == 0:
            return "Vence hoje"
        return f"Vence em {dias} dias"
    except Exception:
        return ""

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Stock Plus")
        self.geometry("1400x740") # Ajustado para caber mais colunas
        self.configure(bg=BG)
        self._iot_running = False
        self._iot_thread = None
        self._lock = threading.Lock()

        # garantir DB (agora cria as 3 tabelas: produtos, historico, medicoes_iot)
        try:
            banco_dados.criar_tabelas()
        except Exception as e:
            messagebox.showerror("Erro DB", f"Não foi possível criar as tabelas do DB: {e}")
        
        self._build_ui()
        self.show_table() 
        self.refresh_table()

    def _build_ui(self):
        # título
        tk.Label(self, text="Smart Stock Plus", font=("Helvetica", 22, "bold"), bg=BG, fg=TEXT_COLOR).pack(pady=10)

        # frame de cadastro
        frame_cad = tk.Frame(self, bg=FRAME_BG, bd=1, relief="flat", padx=12, pady=10)
        frame_cad.pack(fill="x", padx=12, pady=6)

        # --- LINHA 1: NOME, QTDE, PRECO ---
        tk.Label(frame_cad, text="Nome", bg=FRAME_BG).grid(row=0, column=0, padx=6, pady=6, sticky="e")
        self.entry_nome = tk.Entry(frame_cad, width=40); self.entry_nome.grid(row=0, column=1, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Quantidade", bg=FRAME_BG).grid(row=0, column=2, padx=6, pady=6, sticky="e")
        self.entry_qt = tk.Entry(frame_cad, width=12); self.entry_qt.grid(row=0, column=3, padx=6, pady=6, sticky="w")
        
        # NOVO CAMPO: PREÇO
        tk.Label(frame_cad, text="Preço (R$)", bg=FRAME_BG).grid(row=0, column=4, padx=6, pady=6, sticky="e")
        self.entry_preco = tk.Entry(frame_cad, width=12); self.entry_preco.grid(row=0, column=5, padx=6, pady=6, sticky="w")

        # --- LINHA 2: CATEGORIA, VALIDADE, ROP PARAMETERS ---
        tk.Label(frame_cad, text="Categoria", bg=FRAME_BG).grid(row=1, column=0, padx=6, pady=6, sticky="e")
        self.entry_cat = tk.Entry(frame_cad, width=40); self.entry_cat.grid(row=1, column=1, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Validade (DD/MM/AAAA)", bg=FRAME_BG).grid(row=1, column=2, padx=6, pady=6, sticky="e")
        self.entry_val = tk.Entry(frame_cad, width=16); self.entry_val.grid(row=1, column=3, padx=6, pady=6, sticky="w")

        # NOVOS CAMPOS: LEAD TIME E ESTOQUE MÍNIMO
        tk.Label(frame_cad, text="Lead Time (Dias)", bg=FRAME_BG).grid(row=1, column=4, padx=6, pady=6, sticky="e")
        self.entry_lead_time = tk.Entry(frame_cad, width=12); self.entry_lead_time.insert(0, "7") # Default
        self.entry_lead_time.grid(row=1, column=5, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Estoque Mínimo", bg=FRAME_BG).grid(row=1, column=6, padx=6, pady=6, sticky="e")
        self.entry_estoque_min = tk.Entry(frame_cad, width=12); self.entry_estoque_min.insert(0, "15") # Default
        self.entry_estoque_min.grid(row=1, column=7, padx=6, pady=6, sticky="w")


        # --- LINHA 3: BOTÕES ---
        btn_frame = tk.Frame(frame_cad, bg=FRAME_BG)
        btn_frame.grid(row=2, column=0, columnspan=8, pady=10)

        self.btn_cadastrar = tk.Button(btn_frame, text="Cadastrar", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_cadastrar)
        self.btn_cadastrar.pack(side="left", padx=6)

        self.btn_editar = tk.Button(btn_frame, text="Editar Selecionado", bg=BTN_WARN, fg="white", width=18, command=self.on_editar)
        self.btn_editar.pack(side="left", padx=6)

        self.btn_remover = tk.Button(btn_frame, text="Remover Selecionado", bg=BTN_DANGER, fg="white", width=18, command=self.on_remover)
        self.btn_remover.pack(side="left", padx=6)
        
        self.btn_ajustar = tk.Button(btn_frame, text="Ajustar Estoque (Entrada/Saída)", 
                                 bg=BTN_OK, fg="white", width=25, command=self.on_ajustar_estoque)
        self.btn_ajustar.pack(side="left", padx=6)


        # frame tabela 
        self.frame_table = tk.Frame(self, bg=BG)
        self.frame_table.pack_forget()

        # Colunas ATUALIZADAS (8 COLUNAS)
        cols = ("id", "nome", "categoria", "quantidade", "validade", "preco", "lead_time", "estoque_min")
        self.tree = ttk.Treeview(self.frame_table, columns=cols, show="headings", height=14)
        
        for c in cols:
            self.tree.heading(c, text=c.replace('_', ' ').title())
            self.tree.column(c, anchor="center", width=80)
        self.tree.column("nome", width=250, anchor="w")
        self.tree.column("validade", width=120)
        self.tree.column("preco", width=80)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        vsb = ttk.Scrollbar(self.frame_table, orient="vertical", command=self.tree.yview)
        vsb.pack(side="left", fill="y")
        self.tree.configure(yscrollcommand=vsb.set)

        # frame inferior com resumo e ações
        self.frame_bottom = tk.Frame(self, bg=FRAME_BG, bd=1, relief="flat", padx=12, pady=10)
        self.frame_bottom.pack(fill="x", padx=12, pady=8)

        # Atualizado para exibir Desconto Sugerido
        self.lbl_resumo = tk.Label(self.frame_bottom, text="Produtos: 0 | Total: 0 | Alertas ROP: 0 | Desconto Sugerido: N/A", 
                                   bg=FRAME_BG, anchor="w", justify="left")
        self.lbl_resumo.grid(row=0, column=0, sticky="w", padx=8, pady=6)

        self.lbl_alertas = tk.Label(self.frame_bottom, text="Nenhum alerta crítico.", fg="red", bg=FRAME_BG, justify="left")
        self.lbl_alertas.grid(row=1, column=0, sticky="w", padx=8, pady=2)
        
        self.lbl_iot_status = tk.Label(self.frame_bottom, text="IoT Status: Inativo", fg="gray", bg=FRAME_BG, anchor="w")
        self.lbl_iot_status.grid(row=2, column=0, sticky="w", padx=8, pady=2)


        actions = tk.Frame(self.frame_bottom, bg=FRAME_BG)
        actions.grid(row=0, column=1, rowspan=3, sticky="e", padx=8, pady=6)

        tk.Button(actions, text="Atualizar Resumo", bg="#6c757d", fg="white", width=18, command=self.refresh_table).pack(pady=4)
        tk.Button(actions, text="Gráfico Estoque", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_estoque).pack(pady=4)
        tk.Button(actions, text="Gráfico Categoria", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_categoria).pack(pady=4)
        
        tk.Button(actions, text="Gráfico Consumo (IoT)", bg="#0d6efd", fg="white", width=18, command=self.on_grafico_consumo).pack(pady=4)
        tk.Button(actions, text="Gráfico IoT (Ambiente)", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_iot).pack(pady=4)

        tk.Button(actions, text="Gerar Lista Reposição (CSV)", bg="#6c757d", fg="white", width=22, command=self.gerar_lista_reposicao).pack(pady=4)
        tk.Button(actions, text="Gerar Relatório Completo (PDF)", bg=BTN_OK, fg="white", width=22, command=self.on_relatorio_completo).pack(pady=4)
        tk.Button(actions, text="Gerar Relatório Projeto (PDF)", bg=BTN_OK, fg="white", width=22, command=self.on_relatorio_projeto).pack(pady=4)

        # IoT controls
        iot_frame = tk.Frame(self.frame_bottom, bg=FRAME_BG)
        iot_frame.grid(row=3, column=0, columnspan=2, sticky="w", padx=8, pady=6)
        tk.Label(iot_frame, text="IoT intervalo (ms):", bg=FRAME_BG).pack(side="left", padx=4)
        self.entry_iot = tk.Entry(iot_frame, width=10); self.entry_iot.pack(side="left", padx=4); self.entry_iot.insert(0, "3000")
        tk.Button(iot_frame, text="Iniciar IoT", bg="#0d6efd", fg="white", command=self.start_iot).pack(side="left", padx=4)
        tk.Button(iot_frame, text="Parar IoT", bg="#6c757d", fg="white", command=self.stop_iot).pack(side="left", padx=4)

    def show_table(self):
        if not self.frame_table.winfo_ismapped():
            self.frame_table.pack(fill="both", padx=12, pady=6, expand=True)
            self.frame_bottom.pack(fill="x", padx=12, pady=8)

    # --- CRUD e Atualização de Tabela ---
    def on_cadastrar(self):
        nome = self.entry_nome.get().strip()
        qt_txt = self.entry_qt.get().strip()
        cat = self.entry_cat.get().strip()
        val_txt = self.entry_val.get().strip()
        
        # NOVOS CAMPOS
        preco_txt = self.entry_preco.get().strip()
        lead_time_txt = self.entry_lead_time.get().strip()
        estoque_min_txt = self.entry_estoque_min.get().strip()


        if not nome or not qt_txt:
            messagebox.showwarning("Aviso", "Preencha nome e quantidade.")
            return
        try:
            qtd = int(qt_txt)
            preco = float(preco_txt) if preco_txt else 0.0
            lead_time = int(lead_time_txt) if lead_time_txt else 7
            estoque_min = int(estoque_min_txt) if estoque_min_txt else 15
        except:
            messagebox.showwarning("Aviso", "Quantidade, Preço, Lead Time e Estoque Mínimo devem ser números válidos.")
            return

        validade_iso = parse_data_input(val_txt) 

        try:
            # ATUALIZADO: Passando todos os 7 argumentos para banco_dados.inserir_produto
            banco_dados.inserir_produto(nome, cat, qtd, validade_iso, preco, lead_time, estoque_min) 
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao inserir produto: {e}")
            return

        self.entry_nome.delete(0, tk.END)
        self.entry_qt.delete(0, tk.END)
        self.entry_cat.delete(0, tk.END)
        self.entry_val.delete(0, tk.END)
        self.entry_preco.delete(0, tk.END) # Limpa novo campo
        self.entry_lead_time.delete(0, tk.END); self.entry_lead_time.insert(0, "7")
        self.entry_estoque_min.delete(0, tk.END); self.entry_estoque_min.insert(0, "15")

        self.show_table()
        self.refresh_table()
        messagebox.showinfo("Sucesso", f"Produto '{nome}' cadastrado.")
    
    def on_ajustar_estoque(self):
        """Adiciona função para registrar entrada/saída de estoque e histórico."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione o produto a ser ajustado.")
            return

        # --- CORREÇÃO DE ERRO: USANDO A NOVA FUNÇÃO obter_produto_por_id ---
        item_id = self.tree.item(sel[0], "values")[0]
        
        try:
            # Chama a funcao que retorna os 8 campos do produto (da ultima resposta do banco_dados.py)
            current_product = banco_dados.obter_produto_por_id(item_id)
            if not current_product:
                raise Exception("Produto nao encontrado no DB.")
                
            # Desempacota os 8 valores
            pid, nome, categoria, qt_atual, validade, preco, lead_time, estoque_min = current_product
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível carregar dados para edição: {e}")
            return


        ajuste_qt = simpledialog.askinteger("Ajustar Estoque", f"Quantas unidades de '{nome}' estão sendo adicionadas (+) ou removidas (-)?", 
                                           parent=self, initialvalue=0)

        if ajuste_qt is not None and ajuste_qt != 0:
            tipo_acao = "Entrada" if ajuste_qt > 0 else "Saída"
            nova_quantidade = max(0, qt_atual + ajuste_qt)
            
            qt_historico = abs(ajuste_qt) 
            
            try:
                banco_dados.atualizar_quantidade(pid, nova_quantidade) 
                banco_dados.registrar_historico(pid, f"{tipo_acao}: |{qt_historico}| |Novo Total: {nova_quantidade}")
                
                messagebox.showinfo("Sucesso", f"Estoque de '{nome}' ajustado para {nova_quantidade}.")
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao ajustar estoque: {e}")

    def on_editar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para editar.")
            return
            
        # --- CORREÇÃO DE ERRO: USANDO A NOVA FUNÇÃO obter_produto_por_id ---
        pid = self.tree.item(sel[0], "values")[0]
        
        try:
            # Chama a funcao que retorna os 8 campos do produto (da ultima resposta do banco_dados.py)
            vals = banco_dados.obter_produto_por_id(pid)
            if not vals:
                raise Exception("Produto nao encontrado no DB.")
                
            # Desempacota os 8 valores
            pid, nome_atual, cat_atual, qt_atual, val_iso_atual, preco_atual, lead_time_atual, estoque_min_atual = vals
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível carregar dados para edição: {e}")
            return
        
        val_atual = format_data_display(val_iso_atual) # Formata validade para DD/MM/AAAA

        win = tk.Toplevel(self)
        win.title("Editar produto")
        win.geometry("550x350") 
        win.configure(bg=FRAME_BG)

        # Campos da janela de Edição (Ajustados)
        tk.Label(win, text="Nome", bg=FRAME_BG).grid(row=0, column=0, padx=8, pady=8, sticky="e")
        e_nome = tk.Entry(win, width=40); e_nome.grid(row=0, column=1, padx=8, pady=8); e_nome.insert(0, nome_atual)

        tk.Label(win, text="Categoria", bg=FRAME_BG).grid(row=1, column=0, padx=8, pady=8, sticky="e")
        e_cat = tk.Entry(win, width=40); e_cat.grid(row=1, column=1, padx=8, pady=8); e_cat.insert(0, cat_atual)
        
        tk.Label(win, text="Preço (R$)", bg=FRAME_BG).grid(row=1, column=2, padx=8, pady=8, sticky="e")
        e_preco = tk.Entry(win, width=12); e_preco.grid(row=1, column=3, padx=8, pady=8, sticky="w"); e_preco.insert(0, str(preco_atual))

        tk.Label(win, text="Quantidade", bg=FRAME_BG).grid(row=2, column=0, padx=8, pady=8, sticky="e")
        e_qt = tk.Entry(win, width=12); e_qt.grid(row=2, column=1, padx=8, pady=8, sticky="w"); e_qt.insert(0, str(qt_atual))

        tk.Label(win, text="Validade (DD/MM/AAAA)", bg=FRAME_BG).grid(row=3, column=0, padx=8, pady=8, sticky="e")
        e_val = tk.Entry(win, width=16); e_val.grid(row=3, column=1, padx=8, pady=8, sticky="w"); e_val.insert(0, val_atual)

        # Novos Campos ROP
        tk.Label(win, text="Lead Time (Dias)", bg=FRAME_BG).grid(row=4, column=0, padx=8, pady=8, sticky="e")
        e_lead_time = tk.Entry(win, width=12); e_lead_time.grid(row=4, column=1, padx=8, pady=8, sticky="w"); e_lead_time.insert(0, str(lead_time_atual))
        
        tk.Label(win, text="Estoque Mínimo", bg=FRAME_BG).grid(row=4, column=2, padx=8, pady=8, sticky="e")
        e_estoque_min = tk.Entry(win, width=12); e_estoque_min.grid(row=4, column=3, padx=8, pady=8, sticky="w"); e_estoque_min.insert(0, str(estoque_min_atual))


        def salvar():
            novo_nome = e_nome.get().strip()
            novo_cat = e_cat.get().strip()
            
            try:
                novo_qt = int(e_qt.get().strip())
                novo_preco = float(e_preco.get().strip())
                novo_lead_time = int(e_lead_time.get().strip())
                novo_estoque_min = int(e_estoque_min.get().strip())
            except:
                messagebox.showwarning("Aviso", "Campos numéricos inválidos.")
                return
                
            nova_val_iso = parse_data_input(e_val.get().strip())
            
            try:
                # ATUALIZADO: Passando todos os 8 argumentos
                banco_dados.atualizar_produto(pid, novo_nome, novo_cat, novo_qt, nova_val_iso, 
                                              novo_preco, novo_lead_time, novo_estoque_min)
            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível atualizar: {e}")
                return
            
            messagebox.showinfo("Sucesso", "Produto atualizado.")
            win.destroy()
            self.refresh_table()

        tk.Button(win, text="Salvar", bg=BTN_PRIMARY, fg="white", width=16, command=salvar).grid(row=5, column=0, columnspan=4, pady=12)

    def on_remover(self):
        """MÉTODO RESTAURADO: Remove o produto selecionado."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para remover.")
            return
        item_id = self.tree.item(sel[0], "values")[0]
        nome = self.tree.item(sel[0], "values")[1]
        try:
            banco_dados.remover_produto(item_id)
            messagebox.showinfo("Removido", f"Produto '{nome}' removido.")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao remover: {e}")


    # --- Lógica de Alertas Inteligentes (ROP e Validade) ---
    def _atualizar_resumo(self):
        try:
            rows = banco_dados.listar_produtos()
        except Exception:
            rows = []
            
        total_itens = len(rows)
        total_qt = 0
        desconto_sugerido_total = 0.0
        alertas_rop = 0
        avisos = []
        
        # Parâmetros ROP não são mais fixos aqui; eles vêm do DB

        for r in rows:
            # Desempacotar os 8 valores da lista_produtos
            try:
                pid, nome, categoria, quantidade, validade, preco, lead_time, estoque_min = r
            except ValueError:
                # Se o DB estiver desatualizado, ignora
                continue

            total_qt += int(quantidade)
            validade_str = format_data_display(validade) # Converte de YYYY-MM-DD para DD/MM/AAAA
            
            # 1. Checagem de Validade e Desconto Sugerido
            if validade:
                porcentagem_desconto = funcoes.gerar_sugestao_desconto(validade_str, preco)
                if porcentagem_desconto > 0:
                    valor_desconto = preco * (porcentagem_desconto / 100)
                    desconto_sugerido_total += valor_desconto * quantidade
                    avisos.append(f"DESCONTO: {nome} ({validade_str}) sugerido {porcentagem_desconto}% (R$ {valor_desconto:.2f})")
            
            # 2. Alerta de ROP (Usando os parâmetros individuais do produto)
            try:
                # Usa os campos lidos do DB (lead_time e estoque_min)
                alerta_rop = funcoes.gerar_alerta_reposicao(pid, quantidade, lead_time, estoque_min)
                
                if alerta_rop["alerta"]:
                    sugestao = int(alerta_rop['sugestao_pedido'])
                    avisos.append(f"ROP: {nome} ({alerta_rop['rop']}). Sugerido pedir {sugestao}.")
                    alertas_rop += 1
            except Exception:
                pass 

        self.lbl_resumo.config(text=f"Produtos: {total_itens} | Total: {total_qt} | Alertas ROP: {alertas_rop} | Desconto Sugerido Total: R$ {desconto_sugerido_total:.2f}")
        self.lbl_alertas.config(text="\n".join(avisos) if avisos else "Nenhum alerta crítico.")
        
    def refresh_table(self):
        # Limpar tags antes de configurar
        self.tree.tag_configure('vencido', background='red', foreground='white')
        self.tree.tag_configure('zerado', background='gray', foreground='white')
        self.tree.tag_configure('alerta_rop', background='orange')
        self.tree.tag_configure('desconto_urgente', background='#ffdab9') # Cor suave para desconto (Pêssego)
        
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        try:
            # Puxa todos os 8 campos
            rows = banco_dados.listar_produtos()
        except Exception as e:
            rows = []
            print("Erro listar_produtos():", e)
            
        for r in rows:
            # Desempacota os 8 valores
            try:
                pid, nome, categoria, quantidade, validade_iso, preco, lead_time, estoque_min = r
            except ValueError:
                # Se o número de colunas estiver errado (DB desatualizado)
                pid, nome, categoria, quantidade, validade_iso = r[0], r[1], r[2], r[3], r[4] if len(r) > 4 else None
                preco, lead_time, estoque_min = 0, 0, 0 
            
            validade_str = format_data_display(validade_iso)
            
            tags = []
            
            # 1. Checagem de Validade e Desconto
            if validade_iso:
                porcentagem_desconto = funcoes.gerar_sugestao_desconto(validade_str, preco)
                if porcentagem_desconto > 0:
                    tags.append('desconto_urgente')
                
                try:
                    dt = datetime.strptime(validade_iso, "%Y-%m-%d").date()
                    if dt <= datetime.now().date():
                        tags.append('vencido')
                except Exception:
                    pass
                    
            # 2. Checagem de Estoque Zero
            if quantidade <= 0:
                tags.append('zerado')
            
            # 3. Checagem de ROP (Apenas se Lead Time e Estoque Minimo forem validos)
            if lead_time and estoque_min and lead_time > 0 and estoque_min > 0:
                try:
                    alerta_rop = funcoes.gerar_alerta_reposicao(pid, quantidade, lead_time, estoque_min)
                    if alerta_rop['alerta']:
                        tags.append('alerta_rop')
                except Exception:
                    pass
            
            # Formata preco para exibicao
            preco_display = f"R$ {preco:.2f}" if preco else ""

            # Valores para a tabela (8 colunas)
            values_to_insert = (
                pid, nome, categoria, quantidade, validade_str, 
                preco_display, lead_time, estoque_min
            )

            self.tree.insert("", tk.END, values=values_to_insert, tags=tuple(tags))

        self._atualizar_resumo()

    def on_remover(self):
        """MÉTODO RESTAURADO: Remove o produto selecionado."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para remover.")
            return
        item_id = self.tree.item(sel[0], "values")[0]
        nome = self.tree.item(sel[0], "values")[1]
        try:
            banco_dados.remover_produto(item_id)
            messagebox.showinfo("Removido", f"Produto '{nome}' removido.")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao remover: {e}")
            
    # --- Geração de Relatórios e Gráficos ---

    def gerar_lista_reposicao(self):
        try:
            rows = banco_dados.listar_produtos()
        except Exception:
            rows = []
        os.makedirs("dados", exist_ok=True)
        path = os.path.join("dados", "lista_reposicao.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("id,nome,categoria,quantidade,validade\n")
            for r in rows:
                try:
                    qtd = r[3]
                except:
                    qtd = 0
                if qtd <= 5: # Critério simples de reposição
                    vals = [str(x) for x in r]
                    f.write(",".join(vals) + "\n")
        messagebox.showinfo("Lista Reposição", f"Lista salva em: {path}")

    def on_relatorio_completo(self):
        def job():
            try:
                path = relatorio_completo.gerar_relatorio_completo()
                messagebox.showinfo("Relatório", f"Relatório salvo em:\n{path}")
            except Exception as e:
                messagebox.showerror("Erro Relatório", str(e))
        threading.Thread(target=job, daemon=True).start()

    def on_relatorio_projeto(self):
        def job():
            try:
                path = relatorio_projeto.gerar_projeto_pdf()
                messagebox.showinfo("Relatório do projeto", f"Relatório salvo em:\n{path}")
            except Exception as e:
                messagebox.showerror("Erro Relatório", str(e))
        threading.Thread(target=job, daemon=True).start()

    def on_grafico_estoque(self):
        try:
            rows = banco_dados.listar_produtos()
        except Exception:
            rows = []
        try:
            graficos_estoque.grafico_estoque(rows)
        except Exception as e:
            messagebox.showerror("Erro Gráfico", str(e))
            
    def on_grafico_categoria(self):
        # CORRIGIDO: Assume que a função está no módulo graficos_estoque
        try:
            graficos_estoque.gerar_grafico_categoria() 
        except AttributeError:
             messagebox.showerror("Erro Gráfico", "Função 'gerar_grafico_categoria' não encontrada no módulo graficos_estoque.py.")
        except Exception as e:
            messagebox.showerror("Erro Gráfico", str(e))

    def on_grafico_iot(self):
        # Gráfico ambiental (antigo)
        try:
            # CORRIGIDO: Chama a função com o nome correto: gerar_grafico_iot()
            nome = graficos_iot.gerar_grafico_iot() 
            if not nome:
                messagebox.showinfo("IoT", "Sem eventos IoT para mostrar.")
            else:
                messagebox.showinfo("IoT", f"Gráfico IoT salvo em:\n{nome}")
        except AttributeError:
            messagebox.showerror("Erro IoT", "Função 'gerar_grafico_iot' não encontrada no módulo graficos_iot.py.")
        except Exception as e:
            messagebox.showerror("Erro IoT", str(e))
            
    def on_grafico_consumo(self):
        """Gera o gráfico de Séries Temporais (Big Data) para o item selecionado."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para ver o gráfico de CONSUMO (Big Data).")
            return
            
        vals = self.tree.item(sel[0], "values")
        pid = vals[0]; nome = vals[1]

        try:
            # Chama a função de Big Data
            graficos_iot.grafico_consumo_series_temporais(pid, nome) 
            messagebox.showinfo("Gráfico", f"Gráfico de Séries Temporais de {nome} gerado e salvo.")
        except AttributeError:
             messagebox.showerror("Erro", "Função 'grafico_consumo_series_temporais' não encontrada em graficos_iot.py. Por favor, implemente.")
        except Exception as e:
            messagebox.showerror("Erro Gráfico", f"Erro ao gerar gráfico de consumo: {str(e)}")


    # --- Controles e Loop IoT ---
    def _iot_loop(self):
        if not self._iot_running:
            return
        
        t = threading.Thread(target=self._iot_worker, daemon=True)
        t.start()
        
        try:
            interval = int(self.entry_iot.get().strip())
        except:
            interval = 3000
            
        self.after(max(200, interval), self._iot_loop)

    def _iot_worker(self):
        try:
            # Roda a simulação de consumo e registra no banco de dados (novo fluxo)
            iot_sim.simular_iot() 
            self.lbl_iot_status.config(text="IoT Status: Ativo (Dados Registrados no DB)", fg="green")
            self.refresh_table() 
        except Exception as e:
            self.lbl_iot_status.config(text="IoT Status: Falha na Simulação/Registro", fg="red")
            print("Erro simular_iot:", e)

    def start_iot(self):
        if self._iot_running:
            return
        self._iot_running = True
        self._iot_loop()
        messagebox.showinfo("IoT", "Simulação IoT iniciada. Verifique o status para erros.")

    def stop_iot(self):
        self._iot_running = False
        self.lbl_iot_status.config(text="IoT Status: Parado", fg="blue")
        messagebox.showinfo("IoT", "Simulação IoT parada.")


# função de entrada pública (usada por main.py)
def iniciar_app():
    app = App()
    app.mainloop()

# permitir execução direta (útil para testes)
if __name__ == "__main__":
    iniciar_app()