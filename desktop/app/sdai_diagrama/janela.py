"""Janela simples para gerar o diagrama a partir da planilha de entrada."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

from . import gerar_projeto, criar_modelo


def abrir():
    raiz = tk.Tk()
    raiz.title("Calc 54 - Diagrama trifilar de SDAI")
    raiz.geometry("760x520")

    planilha = tk.StringVar()
    pasta = tk.StringVar(value=os.path.expanduser("~"))
    gerar_pdf = tk.BooleanVar(value=True)

    frm = tk.Frame(raiz, padx=10, pady=10)
    frm.pack(fill="x")
    tk.Label(frm, text="Planilha de entrada:").grid(row=0, column=0, sticky="w")
    tk.Entry(frm, textvariable=planilha, width=70).grid(row=0, column=1, padx=5)
    tk.Button(frm, text="Procurar...", command=lambda: planilha.set(
        filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")]) or planilha.get())).grid(row=0, column=2)
    tk.Label(frm, text="Pasta de saída:").grid(row=1, column=0, sticky="w", pady=4)
    tk.Entry(frm, textvariable=pasta, width=70).grid(row=1, column=1, padx=5)
    tk.Button(frm, text="Procurar...", command=lambda: pasta.set(
        filedialog.askdirectory() or pasta.get())).grid(row=1, column=2)
    tk.Checkbutton(frm, text="Gerar PDF (tabela de plotagem PREVENT)", variable=gerar_pdf).grid(
        row=2, column=1, sticky="w")

    log = scrolledtext.ScrolledText(raiz, height=20, font=("Consolas", 9))
    log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def escrever(msg):
        raiz.after(0, lambda: (log.insert("end", msg + "\n"), log.see("end")))

    def novo_modelo():
        caminho = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="Entrada diagrama SDAI.xlsx",
                                               filetypes=[("Excel", "*.xlsx")])
        if caminho:
            criar_modelo(caminho)
            planilha.set(caminho)
            escrever(f"Planilha modelo criada (com exemplo): {caminho}")

    def executar():
        if not os.path.isfile(planilha.get()):
            messagebox.showwarning("Planilha", "Escolha a planilha de entrada.")
            return
        btn.config(state="disabled")

        def tarefa():
            try:
                r = gerar_projeto(planilha.get(), pasta.get(), pdf=gerar_pdf.get(), log=escrever)
                if r["erros"]:
                    escrever(f"Corrija os {len(r['erros'])} erro(s) na planilha e gere de novo.")
                else:
                    escrever("Concluído.")
                    if r["pdf"]:
                        raiz.after(0, lambda: os.startfile(r["pdf"]) if hasattr(os, "startfile") else None)
            except Exception as ex:  # mostra o erro sem fechar a janela
                escrever(f"ERRO inesperado: {ex}")
            finally:
                raiz.after(0, lambda: btn.config(state="normal"))
        threading.Thread(target=tarefa, daemon=True).start()

    barra = tk.Frame(raiz, padx=10)
    barra.pack(fill="x", pady=(0, 10))
    tk.Button(barra, text="Criar planilha modelo...", command=novo_modelo).pack(side="left")
    btn = tk.Button(barra, text="Gerar diagrama", command=executar, bg="#1F4E78", fg="white", padx=12)
    btn.pack(side="right")
    raiz.mainloop()
