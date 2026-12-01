import queue
import sqlite3
import threading
import time
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk

try:
    import serial
except ImportError:
    serial = None

try:
    import winsound
except ImportError:
    winsound = None


PORTA_SERIAL = "COM8"
BAUD_RATE = 9600
BANCO_DADOS = "medicontrol.db"


class MediControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MediControl | Medicamentos e horários")
        self.root.geometry("690x500")
        self.root.minsize(600, 430)
        self.root.configure(bg="#f3f6fb")
        self.eventos_serial = queue.Queue()
        self.comandos_serial = queue.Queue()
        self.serial = None
        self.executando = True
        self.alarmes_disparados = set()
        self.fila_alarmes = []
        self.adiamentos = []
        self.alarme_atual = None
        self.parar_som = threading.Event()
        self.inicializar_banco()
        self.montar_interface()
        self.atualizar_lista()
        self.verificar_horarios()
        self.processar_eventos_serial()
        threading.Thread(target=self.escutar_arduino, daemon=True).start()
        self.root.protocol("WM_DELETE_WINDOW", self.fechar)

    def inicializar_banco(self):
        with sqlite3.connect(BANCO_DADOS) as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS medicamentos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    horario TEXT NOT NULL
                )"""
            )

    def montar_interface(self):
        topo = tk.Frame(self.root, bg="#163a5f", padx=24, pady=18)
        topo.pack(fill="x")
        tk.Label(topo, text="MediControl", font=("Segoe UI", 22, "bold"),
                 fg="white", bg="#163a5f").pack(anchor="w")
        tk.Label(topo, text="Cadastro simples de medicamentos e horários",
                 font=("Segoe UI", 10), fg="#d5e5f5", bg="#163a5f").pack(anchor="w")

        corpo = tk.Frame(self.root, bg="#f3f6fb", padx=24, pady=20)
        corpo.pack(fill="both", expand=True)

        formulario = tk.LabelFrame(corpo, text=" Novo medicamento ",
                                   font=("Segoe UI", 10, "bold"),
                                   bg="#f3f6fb", padx=14, pady=12)
        formulario.pack(fill="x")
        tk.Label(formulario, text="Nome", bg="#f3f6fb",
                 font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w")
        tk.Label(formulario, text="Horário (HH:MM)", bg="#f3f6fb",
                 font=("Segoe UI", 10)).grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.nome = tk.StringVar()
        self.horario = tk.StringVar()
        self.id_em_edicao = None
        self.campo_nome = ttk.Entry(formulario, textvariable=self.nome, width=34)
        self.campo_nome.grid(row=1, column=0, sticky="ew", pady=(5, 0))
        ttk.Entry(formulario, textvariable=self.horario, width=14).grid(
            row=1, column=1, sticky="w", padx=(12, 0), pady=(5, 0))
        botoes_formulario = tk.Frame(formulario, bg="#f3f6fb")
        botoes_formulario.grid(row=1, column=2, padx=(12, 0), pady=(5, 0))
        self.botao_adicionar = ttk.Button(
            botoes_formulario, text="Adicionar", command=self.adicionar)
        self.botao_adicionar.pack(side="left")
        self.botao_salvar_edicao = ttk.Button(
            botoes_formulario, text="Salvar edição", command=self.alterar, state="disabled")
        self.botao_salvar_edicao.pack(side="left", padx=(6, 0))
        self.botao_cancelar_edicao = ttk.Button(
            botoes_formulario, text="Cancelar", command=self.cancelar_edicao, state="disabled")
        self.botao_cancelar_edicao.pack(side="left", padx=(6, 0))
        formulario.columnconfigure(0, weight=1)

        cabecalho_lista = tk.Frame(corpo, bg="#f3f6fb")
        cabecalho_lista.pack(fill="x", pady=(20, 8))
        tk.Label(cabecalho_lista, text="Medicamentos cadastrados",
                 font=("Segoe UI", 13, "bold"), bg="#f3f6fb",
                 fg="#163a5f").pack(side="left")
        acoes = tk.Frame(cabecalho_lista, bg="#f3f6fb")
        acoes.pack(side="right")
        ttk.Button(acoes, text="Alterar", width=11,
                   command=self.carregar_edicao).pack(side="left", padx=(0, 6))
        ttk.Button(acoes, text="Excluir", width=11,
                   command=self.remover).pack(side="left")

        colunas = ("nome", "horario")
        self.tabela = ttk.Treeview(corpo, columns=colunas, show="headings",
                                   selectmode="browse", height=6)
        self.tabela.heading("nome", text="Medicamento")
        self.tabela.heading("horario", text="Horário")
        self.tabela.column("nome", width=430)
        self.tabela.column("horario", width=130, anchor="center")
        self.tabela.pack(fill="both", expand=True)
        self.tabela.bind("<Double-1>", lambda _evento: self.carregar_edicao())

        self.status = tk.StringVar(value="Conectando ao Arduino...")
        rodape = tk.Label(self.root, textvariable=self.status, anchor="w",
                          bg="#e5edf5", fg="#29445f", padx=24, pady=9,
                          font=("Segoe UI", 9))
        rodape.pack(fill="x")

    def adicionar(self):
        nome = self.nome.get().strip()
        horario = self.horario.get().strip()
        try:
            datetime.strptime(horario, "%H:%M")
        except ValueError:
            messagebox.showerror("Horário inválido", "Digite o horário no formato HH:MM, por exemplo 08:30.")
            return
        if not nome:
            messagebox.showerror("Nome obrigatório", "Digite o nome do medicamento.")
            return
        with sqlite3.connect(BANCO_DADOS) as db:
            db.execute("INSERT INTO medicamentos (nome, horario) VALUES (?, ?)",
                       (nome, horario))
        self.nome.set("")
        self.horario.set("")
        self.atualizar_lista()

    def carregar_edicao(self):
        selecionado = self.tabela.selection()
        if not selecionado:
            messagebox.showinfo("Selecione um item", "Escolha um medicamento para alterar.")
            return
        self.id_em_edicao = selecionado[0]
        nome, horario = self.tabela.item(self.id_em_edicao, "values")
        self.nome.set(nome)
        self.horario.set(horario)
        self.botao_adicionar.configure(state="disabled")
        self.botao_salvar_edicao.configure(state="normal")
        self.botao_cancelar_edicao.configure(state="normal")
        self.campo_nome.focus_set()

    def alterar(self):
        if self.id_em_edicao is None:
            return
        nome = self.nome.get().strip()
        horario = self.horario.get().strip()
        try:
            datetime.strptime(horario, "%H:%M")
        except ValueError:
            messagebox.showerror("Horário inválido", "Digite o horário no formato HH:MM, por exemplo 08:30.")
            return
        if not nome:
            messagebox.showerror("Nome obrigatório", "Digite o nome do medicamento.")
            return
        with sqlite3.connect(BANCO_DADOS) as db:
            db.execute("UPDATE medicamentos SET nome = ?, horario = ? WHERE id = ?",
                       (nome, horario, self.id_em_edicao))
        self.cancelar_edicao()
        self.atualizar_lista()

    def cancelar_edicao(self):
        self.id_em_edicao = None
        self.nome.set("")
        self.horario.set("")
        self.botao_adicionar.configure(state="normal")
        self.botao_salvar_edicao.configure(state="disabled")
        self.botao_cancelar_edicao.configure(state="disabled")

    def atualizar_lista(self):
        for item in self.tabela.get_children():
            self.tabela.delete(item)
        with sqlite3.connect(BANCO_DADOS) as db:
            linhas = db.execute(
                "SELECT id, nome, horario FROM medicamentos ORDER BY horario, nome"
            ).fetchall()
        for identificador, nome, horario in linhas:
            self.tabela.insert("", "end", iid=str(identificador),
                               values=(nome, horario))

    def remover(self):
        selecionado = self.tabela.selection()
        if not selecionado:
            messagebox.showinfo("Selecione um item", "Escolha um medicamento para remover.")
            return
        with sqlite3.connect(BANCO_DADOS) as db:
            db.execute("DELETE FROM medicamentos WHERE id = ?", (selecionado[0],))
        if self.id_em_edicao == selecionado[0]:
            self.cancelar_edicao()
        self.atualizar_lista()

    def verificar_horarios(self):
        agora = datetime.now()
        chave_data = agora.strftime("%Y-%m-%d")
        horario_agora = agora.strftime("%H:%M")

        with sqlite3.connect(BANCO_DADOS) as db:
            linhas = db.execute(
                "SELECT id, nome, horario FROM medicamentos WHERE horario = ?",
                (horario_agora,)
            ).fetchall()

        for identificador, nome, horario in linhas:
            chave = (identificador, chave_data)
            if chave not in self.alarmes_disparados:
                self.alarmes_disparados.add(chave)
                self.fila_alarmes.append((identificador, nome, horario))

        adiamentos_restantes = []
        for voltar_em, alarme in self.adiamentos:
            if agora >= voltar_em:
                self.fila_alarmes.append(alarme)
            else:
                adiamentos_restantes.append((voltar_em, alarme))
        self.adiamentos = adiamentos_restantes

        # Guarda apenas as marcações de hoje para evitar crescimento contínuo.
        self.alarmes_disparados = {
            chave for chave in self.alarmes_disparados if chave[1] == chave_data
        }
        self.iniciar_proxima_alarme()
        self.root.after(1000, self.verificar_horarios)

    def iniciar_proxima_alarme(self):
        if self.alarme_atual is not None or not self.fila_alarmes:
            return
        self.alarme_atual = self.fila_alarmes.pop(0)
        identificador, nome, horario = self.alarme_atual
        self.status.set(f"Alarme: {nome} — {horario}. Use Confirmar ou Adiar no Arduino.")
        self.comandos_serial.put("INICIAR")
        self.parar_som.set()
        self.parar_som = threading.Event()
        if winsound:
            threading.Thread(target=self.tocar_alarme, args=(self.parar_som,),
                             daemon=True).start()
        else:
            self.root.bell()

    @staticmethod
    def tocar_alarme(parar):
        while not parar.is_set():
            winsound.Beep(1000, 600)
            parar.wait(0.4)

    def finalizar_alarme(self, confirmado):
        if self.alarme_atual is None:
            return
        alarme = self.alarme_atual
        self.parar_som.set()
        self.alarme_atual = None
        if confirmado:
            self.status.set(f"Dose confirmada: {alarme[1]}.")
        else:
            voltar_em = datetime.now() + timedelta(seconds=30)
            self.adiamentos.append((voltar_em, alarme))
            self.status.set(f"Dose adiada por 30 segundos: {alarme[1]}.")
        self.iniciar_proxima_alarme()

    def escutar_arduino(self):
        if serial is None:
            self.eventos_serial.put(("status", "pyserial não instalado; cadastro e horários continuam disponíveis."))
            return
        while self.executando:
            try:
                if self.serial is None or not self.serial.is_open:
                    self.serial = serial.Serial(PORTA_SERIAL, BAUD_RATE, timeout=0.2)
                    time.sleep(2)
                    self.eventos_serial.put(("status", f"Arduino conectado em {PORTA_SERIAL} ({BAUD_RATE} baud)."))

                while not self.comandos_serial.empty():
                    comando = self.comandos_serial.get()
                    self.serial.write((comando + "\n").encode("utf-8"))

                mensagem = self.serial.readline().decode("utf-8", errors="replace").strip()
                if mensagem in ("ALERTA", "CONFIRMADO", "ADIADO"):
                    self.eventos_serial.put(("mensagem", mensagem))
            except Exception as erro:
                self.eventos_serial.put(("status", f"Serial desconectada ({erro}). Tentando reconectar..."))
                try:
                    if self.serial:
                        self.serial.close()
                except Exception:
                    pass
                self.serial = None
                time.sleep(2)

    def processar_eventos_serial(self):
        while not self.eventos_serial.empty():
            tipo, valor = self.eventos_serial.get()
            if tipo == "status":
                self.status.set(valor)
                continue
            if valor == "ALERTA":
                if self.alarme_atual is not None:
                    self.status.set(f"Alerta ativo: {self.alarme_atual[1]}.")
            elif valor == "CONFIRMADO":
                self.finalizar_alarme(confirmado=True)
            elif valor == "ADIADO":
                self.finalizar_alarme(confirmado=False)
        self.root.after(100, self.processar_eventos_serial)

    def fechar(self):
        self.executando = False
        self.parar_som.set()
        try:
            if self.serial:
                self.serial.close()
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    janela = tk.Tk()
    app = MediControlApp(janela)
    janela.mainloop()

