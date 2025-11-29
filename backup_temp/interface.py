# interface.py
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, date
import threading
import os
import time

# módulos do projeto (devem existir)
import banco_dados
import graficos_estoque
import graficos_iot
import relatorio_completo
import relatorio_projeto
import iot_sim

# tema cores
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
        self.geometry("1100x740")
        self.configure(bg=BG)
        self._iot_running = False
        self._iot_thread = None
        self._lock = threading.Lock()

        # garantir DB
        try:
            if hasattr(banco_dados, "criar_tabelas"):
                banco_dados.criar_tabelas()
            elif hasattr(banco_dados, "inicializar_db"):
                banco_dados.inicializar_db()
        except Exception:
            pass

        self._build_ui()
        # só mostrar tabela se já houver produtos
        try:
            rows = banco_dados.listar_produtos()
            if rows:
                self.show_table()
        except Exception:
            self.show_table()  # mostrar para facilitar debug mesmo se listar falhar
        self.refresh_table()

    def _build_ui(self):
        # título
        tk.Label(self, text="Smart Stock Plus", font=("Helvetica", 22, "bold"), bg=BG, fg=TEXT_COLOR).pack(pady=10)

        # frame de cadastro
        frame_cad = tk.Frame(self, bg=FRAME_BG, bd=1, relief="flat", padx=12, pady=10)
        frame_cad.pack(fill="x", padx=12, pady=6)

        tk.Label(frame_cad, text="Nome", bg=FRAME_BG).grid(row=0, column=0, padx=6, pady=6, sticky="e")
        self.entry_nome = tk.Entry(frame_cad, width=40); self.entry_nome.grid(row=0, column=1, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Quantidade", bg=FRAME_BG).grid(row=0, column=2, padx=6, pady=6, sticky="e")
        self.entry_qt = tk.Entry(frame_cad, width=12); self.entry_qt.grid(row=0, column=3, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Categoria / Limite mínimo", bg=FRAME_BG).grid(row=1, column=0, padx=6, pady=6, sticky="e")
        self.entry_cat = tk.Entry(frame_cad, width=40); self.entry_cat.grid(row=1, column=1, padx=6, pady=6, sticky="w")

        tk.Label(frame_cad, text="Validade (DD/MM/AAAA)", bg=FRAME_BG).grid(row=1, column=2, padx=6, pady=6, sticky="e")
        self.entry_val = tk.Entry(frame_cad, width=16); self.entry_val.grid(row=1, column=3, padx=6, pady=6, sticky="w")

        btn_frame = tk.Frame(frame_cad, bg=FRAME_BG)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=10)

        self.btn_cadastrar = tk.Button(btn_frame, text="Cadastrar", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_cadastrar)
        self.btn_cadastrar.pack(side="left", padx=6)

        self.btn_editar = tk.Button(btn_frame, text="Editar Selecionado", bg=BTN_WARN, fg="white", width=18, command=self.on_editar)
        self.btn_editar.pack(side="left", padx=6)

        self.btn_remover = tk.Button(btn_frame, text="Remover Selecionado", bg=BTN_DANGER, fg="white", width=18, command=self.on_remover)
        self.btn_remover.pack(side="left", padx=6)

        # frame tabela (oculto inicialmente)
        self.frame_table = tk.Frame(self, bg=BG)
        self.frame_table.pack_forget()

        cols = ("id", "nome", "categoria", "quantidade", "validade")
        self.tree = ttk.Treeview(self.frame_table, columns=cols, show="headings", height=14)
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, anchor="center")
        self.tree.column("nome", width=360, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        vsb = ttk.Scrollbar(self.frame_table, orient="vertical", command=self.tree.yview)
        vsb.pack(side="left", fill="y")
        self.tree.configure(yscrollcommand=vsb.set)

        # frame inferior com resumo e ações
        self.frame_bottom = tk.Frame(self, bg=FRAME_BG, bd=1, relief="flat", padx=12, pady=10)
        self.frame_bottom.pack(fill="x", padx=12, pady=8)

        self.lbl_resumo = tk.Label(self.frame_bottom, text="Produtos: 0 | Quantidade total: 0 | Vencendo: 0", bg=FRAME_BG, anchor="w")
        self.lbl_resumo.grid(row=0, column=0, sticky="w", padx=8, pady=6)

        self.lbl_alertas = tk.Label(self.frame_bottom, text="", fg="red", bg=FRAME_BG, justify="left")
        self.lbl_alertas.grid(row=1, column=0, sticky="w", padx=8, pady=2)

        actions = tk.Frame(self.frame_bottom, bg=FRAME_BG)
        actions.grid(row=0, column=1, rowspan=2, sticky="e", padx=8, pady=6)

        tk.Button(actions, text="Atualizar Resumo", bg="#6c757d", fg="white", width=18, command=self.refresh_table).pack(pady=4)
        tk.Button(actions, text="Gráfico Estoque", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_estoque).pack(pady=4)
        tk.Button(actions, text="Gráfico Categoria", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_categoria).pack(pady=4)
        tk.Button(actions, text="Gráfico IoT", bg=BTN_PRIMARY, fg="white", width=18, command=self.on_grafico_iot).pack(pady=4)

        tk.Button(actions, text="Gerar Lista Reposição (CSV)", bg="#6c757d", fg="white", width=22, command=self.gerar_lista_reposicao).pack(pady=4)
        tk.Button(actions, text="Gerar Relatório Completo (PDF)", bg=BTN_OK, fg="white", width=22, command=self.on_relatorio_completo).pack(pady=4)
        tk.Button(actions, text="Gerar Relatório Projeto (PDF)", bg=BTN_OK, fg="white", width=22, command=self.on_relatorio_projeto).pack(pady=4)

        # IoT controls
        iot_frame = tk.Frame(self.frame_bottom, bg=FRAME_BG)
        iot_frame.grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=6)
        tk.Label(iot_frame, text="IoT intervalo (ms):", bg=FRAME_BG).pack(side="left", padx=4)
        self.entry_iot = tk.Entry(iot_frame, width=10); self.entry_iot.pack(side="left", padx=4); self.entry_iot.insert(0, "3000")
        tk.Button(iot_frame, text="Iniciar IoT", bg="#0d6efd", fg="white", command=self.start_iot).pack(side="left", padx=4)
        tk.Button(iot_frame, text="Parar IoT", bg="#6c757d", fg="white", command=self.stop_iot).pack(side="left", padx=4)

    def show_table(self):
        if not self.frame_table.winfo_ismapped():
            self.frame_table.pack(fill="both", padx=12, pady=6, expand=True)
            self.frame_bottom.pack(fill="x", padx=12, pady=8)

    def on_cadastrar(self):
        nome = self.entry_nome.get().strip()
        qt_txt = self.entry_qt.get().strip()
        cat = self.entry_cat.get().strip()
        val_txt = self.entry_val.get().strip()

        if not nome or not qt_txt:
            messagebox.showwarning("Aviso", "Preencha nome e quantidade.")
            return
        try:
            qtd = int(qt_txt)
        except:
            messagebox.showwarning("Aviso", "Quantidade precisa ser número inteiro.")
            return

        validade_iso = parse_data_input(val_txt)  # pode ser None

        # tentar inserir com diferentes assinaturas conforme banco
        try:
            banco_dados.inserir_produto(nome, cat, qtd, validade_iso)
        except TypeError:
            try:
                banco_dados.inserir_produto(nome, qtd, validade_iso)
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao inserir produto: {e}")
                return
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao inserir produto: {e}")
            return

        self.entry_nome.delete(0, tk.END)
        self.entry_qt.delete(0, tk.END)
        self.entry_cat.delete(0, tk.END)
        self.entry_val.delete(0, tk.END)

        self.show_table()
        self.refresh_table()
        messagebox.showinfo("Sucesso", f"Produto '{nome}' cadastrado.")

    def refresh_table(self):
        # limpa tree
        for i in self.tree.get_children():
            self.tree.delete(i)
        try:
            rows = banco_dados.listar_produtos()
        except Exception as e:
            rows = []
            print("Erro listar_produtos():", e)
        for r in rows:
            # lidar com diferentes estruturas de tupla
            # possíveis formatos: (id,nome,categoria,quantidade,validade) ou (id,nome,quantidade,limite_min,validade) etc.
            try:
                if len(r) >= 5:
                    idx = r[0]; nome = r[1]; categoria = r[2]; quantidade = r[3]; validade = r[4]
                elif len(r) == 4:
                    idx = r[0]; nome = r[1]; quantidade = r[2]; categoria = ""; validade = r[3]
                else:
                    # fallback genérico
                    idx = r[0]; nome = r[1]
                    quantidade = r[2] if len(r) > 2 else 0
                    categoria = r[3] if len(r) > 3 else ""
                    validade = r[4] if len(r) > 4 else ""
            except Exception:
                idx = r[0]; nome = r[1]; quantidade = r[2] if len(r)>2 else 0; categoria = ""; validade = ""

            display_val = format_data_display(validade) if validade else ""
            self.tree.insert("", tk.END, values=(idx, nome, categoria, quantidade, display_val))

        # atualizar resumo e alertas
        self._atualizar_resumo()

    def _atualizar_resumo(self):
        try:
            rows = banco_dados.listar_produtos()
        except Exception:
            rows = []
        total_itens = len(rows)
        total_qt = 0
        proximos = 0
        avisos = []
        hoje = date.today()
        for r in rows:
            try:
                quantidade = r[3] if len(r) > 3 else 0
                total_qt += int(quantidade)
            except:
                pass
            validade = None
            if len(r) >= 5:
                validade = r[4]
            elif len(r) == 4:
                validade = r[3]
            if validade:
                try:
                    dt = datetime.strptime(validade, "%Y-%m-%d").date()
                    dias = (dt - hoje).days
                    nome = r[1]
                    if dias < 0:
                        avisos.append(f"{nome} venceu há {abs(dias)} dias")
                        proximos += 1
                    elif dias <= 10:
                        avisos.append(f"{nome} vence em {dias} dias")
                        proximos += 1
                except:
                    pass

        self.lbl_resumo.config(text=f"Produtos: {total_itens} | Quantidade total: {total_qt} | Vencendo: {proximos}")
        self.lbl_alertas.config(text=" | ".join(avisos))

    def on_remover(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para remover.")
            return
        item = self.tree.item(sel[0])["values"]
        pid = item[0]; nome = item[1]
        try:
            if hasattr(banco_dados, "remover_produto"):
                banco_dados.remover_produto(pid)
            elif hasattr(banco_dados, "excluir_produto"):
                banco_dados.excluir_produto(pid)
            else:
                raise Exception("Função de remoção não encontrada no banco.")
            messagebox.showinfo("Removido", f"Produto '{nome}' removido.")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao remover: {e}")

    def on_editar(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto para editar.")
            return
        vals = self.tree.item(sel[0])["values"]
        pid = vals[0]; nome_atual = vals[1]; cat_atual = vals[2]; qt_atual = vals[3]; val_atual = vals[4]

        win = tk.Toplevel(self)
        win.title("Editar produto")
        win.geometry("420x240")
        win.configure(bg=FRAME_BG)

        tk.Label(win, text="Nome", bg=FRAME_BG).grid(row=0, column=0, padx=8, pady=8, sticky="e")
        e_nome = tk.Entry(win, width=30); e_nome.grid(row=0, column=1, padx=8, pady=8); e_nome.insert(0, nome_atual)

        tk.Label(win, text="Categoria", bg=FRAME_BG).grid(row=1, column=0, padx=8, pady=8, sticky="e")
        e_cat = tk.Entry(win, width=30); e_cat.grid(row=1, column=1, padx=8, pady=8); e_cat.insert(0, cat_atual)

        tk.Label(win, text="Quantidade", bg=FRAME_BG).grid(row=2, column=0, padx=8, pady=8, sticky="e")
        e_qt = tk.Entry(win, width=12); e_qt.grid(row=2, column=1, padx=8, pady=8, sticky="w"); e_qt.insert(0, str(qt_atual))

        tk.Label(win, text="Validade (DD/MM/AAAA)", bg=FRAME_BG).grid(row=3, column=0, padx=8, pady=8, sticky="e")
        e_val = tk.Entry(win, width=16); e_val.grid(row=3, column=1, padx=8, pady=8, sticky="w"); e_val.insert(0, val_atual)

        def salvar():
            novo_nome = e_nome.get().strip()
            novo_cat = e_cat.get().strip()
            try:
                novo_qt = int(e_qt.get().strip())
            except:
                messagebox.showwarning("Aviso", "Quantidade inválida.")
                return
            nova_val_iso = parse_data_input(e_val.get().strip())
            try:
                # tentativas com diferentes assinaturas
                args = (pid, novo_nome, novo_cat, novo_qt, nova_val_iso)
                if hasattr(banco_dados, "atualizar_produto"):
                    banco_dados.atualizar_produto(*args)
                else:
                    raise Exception("Função atualizar_produto não encontrada.")
            except TypeError:
                try:
                    banco_dados.atualizar_produto(pid, novo_nome, novo_qt, nova_val_iso)
                except Exception as e:
                    messagebox.showerror("Erro", f"Não foi possível atualizar: {e}")
                    return
            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível atualizar: {e}")
                return
            messagebox.showinfo("Sucesso", "Produto atualizado.")
            win.destroy()
            self.refresh_table()

        tk.Button(win, text="Salvar", bg=BTN_PRIMARY, fg="white", width=16, command=salvar).grid(row=4, column=0, columnspan=2, pady=12)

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
                if qtd <= 5:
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
        # tenta passar produtos se função aceitar
        try:
            rows = banco_dados.listar_produtos()
        except Exception:
            rows = []
        try:
            graficos_estoque.grafico_estoque(rows)
        except TypeError:
            try:
                graficos_estoque.grafico_estoque()
            except Exception as e:
                messagebox.showerror("Erro Gráfico", str(e))
        except Exception as e:
            messagebox.showerror("Erro Gráfico", str(e))

    def on_grafico_categoria(self):
        try:
            graficos_estoque.gerar_grafico_categoria()
        except Exception:
            try:
                graficos_estoque.grafico_estoque()
            except Exception as e:
                messagebox.showerror("Erro Gráfico", str(e))

    def on_grafico_iot(self):
        try:
            nome = graficos_iot.gerar_grafico_iot()
            if not nome:
                messagebox.showinfo("IoT", "Sem eventos IoT para mostrar.")
            else:
                messagebox.showinfo("IoT", f"Gráfico IoT salvo em:\n{nome}")
        except Exception as e:
            messagebox.showerror("Erro IoT", str(e))

    # IoT loop: roda iot_sim.simular_iot em thread e re-agenda by after
    def _iot_loop(self):
        if not self._iot_running:
            return
        # executar simulação num thread para não travar UI
        t = threading.Thread(target=self._iot_worker, daemon=True)
        t.start()
        # rearmar next
        try:
            interval = int(self.entry_iot.get().strip())
        except:
            interval = 3000
        self.after(max(200, interval), self._iot_loop)

    def _iot_worker(self):
        try:
            iot_sim.simular_iot()
            # criar log entry simples para graficos (se iot_sim não gerar log)
            # refresh UI
            self.refresh_table()
        except Exception as e:
            print("Erro simular_iot:", e)

    def start_iot(self):
        if self._iot_running:
            return
        self._iot_running = True
        self._iot_loop()
        messagebox.showinfo("IoT", "Simulação IoT iniciada.")

    def stop_iot(self):
        self._iot_running = False
        messagebox.showinfo("IoT", "Simulação IoT parada.")

# função de entrada
def iniciar_app():
    app = App()
    app.mainloop()

if __name__ == "__main__":
    iniciar_app()
