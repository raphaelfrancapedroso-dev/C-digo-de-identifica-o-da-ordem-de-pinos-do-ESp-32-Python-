import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

# ---------- utilidades ----------
def v2bit(x: str) -> int:
    return 1 if (x or "").strip().lower() in {"v","vel","velocidade","1","on","high"} else 0

def bit2v(b: int) -> str:
    return "v" if b else "0"

def invert(bits):
    return [1 - b for b in bits]

def is_all_v(bits):
    return all(b == 1 for b in bits)

def is_alternating(bits):
    return bits in ([0,1,0,1], [1,0,1,0])

def make_alternating_from(first_bit: int):
    # 0,1,0,1  ou  1,0,1,0
    return [first_bit if i % 2 == 0 else 1 - first_bit for i in range(4)]

def is_centers_or_edges(bits):
    # centros: 0,1,1,0  |  extremidades: 1,0,0,1
    return bits in ([0,1,1,0], [1,0,0,1])

def make_centers_or_edges_from(first_bit: int):
    # se primeiro = 0 -> 0,1,1,0 (centros)
    # se primeiro = 1 -> 1,0,0,1 (extremidades)
    return [0,1,1,0] if first_bit == 0 else [1,0,0,1]

# ---------- app ----------
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Configuração de Pinos - Carrinho")

        # Pinos fixos
        self.PINS = {"Frente":19, "Trás":21, "Direita":22, "Esquerda":5}

        # Padrão recomendado
        self.REC = {
            "Frente":[0,1,0,1],
            "Trás":[1,0,1,0],
            "Direita":[0,1,1,0],
            "Esquerda":[1,0,0,1],
            "Parar":[0,0,0,0]
        }

        # Estado (comboboxes) da tabela editável
        self.edit_boxes = {}  # (row, colname) -> ttk.Combobox
        self._updating = False  # evita loops

        self._build_ui()
        self._load_edit_defaults()

    # ---------- UI ----------
    def _build_ui(self):
        # Título / Pinos
        tk.Label(
            self.root,
            text=(f"Pinos: Frente(A)={self.PINS['Frente']} | Trás(B)={self.PINS['Trás']} | "
                  f"Direita(C)={self.PINS['Direita']} | Esquerda(D)={self.PINS['Esquerda']}"),
            font=("Arial",10,"bold"),
            fg="blue"
        ).grid(row=0, column=0, columnspan=9, sticky="w", pady=(8,4))

        # ----- Tabela RECOMENDADA (só leitura) -----
        tk.Label(self.root, text="Padrão recomendado (não editável)", font=("Arial",10,"bold")).grid(
            row=1, column=0, columnspan=9, sticky="w", pady=(4,2)
        )
        self._build_table_header(row=2, col0="Pino")
        self._build_recommended_rows(start_row=3)

        # ----- Tabela EDITÁVEL -----
        base_row = 10
        tk.Label(self.root, text="Tabela editável", font=("Arial",10,"bold")).grid(
            row=base_row, column=0, columnspan=9, sticky="w", pady=(10,2)
        )
        self._build_table_header(row=base_row+1, col0="Pino")
        self._build_editable_rows(start_row=base_row+2)

        # Mensagem de regra
        tk.Label(
            self.root,
            text=("Regras: Parar=0; Frente/Trás = intercalados e opostos; "
                  "Direita/Esquerda = opostos; Direita tem dois 'v' no centro ou nas extremidades; "
                  "proibido 'v,v,v,v'; proibido vetores iguais entre as duplas e também Frente=Direita."),
            fg="gray"
        ).grid(row=base_row+7, column=0, columnspan=9, sticky="w", pady=(6,10))

    def _build_table_header(self, row, col0=""):
        headers = [col0, "Frente (A)", "Trás (B)", "Direita (C)", "Esquerda (D)", "Parar"]
        for j,h in enumerate(headers):
            tk.Label(self.root, text=h, font=("Arial",9,"bold")).grid(row=row, column=j, padx=6, pady=2, sticky="w")

    def _build_recommended_rows(self, start_row):
        pin_names = ["IN1","IN2","IN3","IN4"]
        for i, pin in enumerate(pin_names):
            tk.Label(self.root, text=pin).grid(row=start_row+i, column=0, padx=6, sticky="w")
            # colunas
            for j, col in enumerate(["Frente","Trás","Direita","Esquerda","Parar"], start=1):
                val = bit2v(self.REC[col][i])
                e = tk.Entry(self.root, width=6)
                e.insert(0, val)
                e.config(state="disabled")
                e.grid(row=start_row+i, column=j, padx=4, pady=1)

    def _build_editable_rows(self, start_row):
        pin_names = ["IN1","IN2","IN3","IN4"]
        self.edit_start_row = start_row
        for i, pin in enumerate(pin_names):
            tk.Label(self.root, text=pin).grid(row=start_row+i, column=0, padx=6, sticky="w")
            for j, col in enumerate(["Frente","Trás","Direita","Esquerda","Parar"], start=1):
                cb = ttk.Combobox(self.root, values=("0","v"), width=4, state="readonly")
                cb.grid(row=start_row+i, column=j, padx=4, pady=1)
                self.edit_boxes[(i,col)] = cb

                # binds (edição só em Frente/Direita; Trás/Esquerda/Parar serão impostas)
                if col == "Frente":
                    cb.bind("<<ComboboxSelected>>", lambda e, c="Frente": self._on_column_change(c))
                elif col == "Direita":
                    cb.bind("<<ComboboxSelected>>", lambda e, c="Direita": self._on_column_change(c))

        # Parar travado
        for i in range(4):
            self._set_cell(i,"Parar","0", disabled=True)

        # Trás/Esquerda começam travados (derivados)
        for i in range(4):
            self._set_disabled(i,"Trás", True)
            self._set_disabled(i,"Esquerda", True)

    # ---------- helpers de UI ----------
    def _get_column_bits(self, col):
        return [v2bit(self.edit_boxes[(i,col)].get()) for i in range(4)]

    def _set_column_bits(self, col, bits, disabled=False):
        for i in range(4):
            self._set_cell(i, col, bit2v(bits[i]), disabled=disabled)

    def _set_cell(self, row, col, value, disabled=False):
        cb = self.edit_boxes[(row,col)]
        # alterar estado para permitir escrever
        prev_state = cb.cget("state")
        cb.config(state="readonly")
        cb.set(value)
        # travar se necessário
        if disabled:
            cb.config(state="disabled")
        else:
            cb.config(state="readonly" if col in ("Frente","Direita") else "disabled")

    def _set_disabled(self, row, col, disabled=True):
        cb = self.edit_boxes[(row,col)]
        if disabled:
            cb.config(state="disabled")
        else:
            cb.config(state="readonly")

    # ---------- carregar defaults editáveis ----------
    def _load_edit_defaults(self):
        # Inicial: igual ao recomendado
        self._set_column_bits("Frente",   self.REC["Frente"])
        self._set_column_bits("Trás",     self.REC["Trás"],     disabled=True)
        self._set_column_bits("Direita",  self.REC["Direita"])
        self._set_column_bits("Esquerda", self.REC["Esquerda"], disabled=True)
        self._set_column_bits("Parar",    self.REC["Parar"],    disabled=True)

    # ---------- lógica de atualização ----------
    def _on_column_change(self, which):
        if self._updating:  # evita recursão
            return
        self._updating = True
        try:
            if which == "Frente":
                # Validar/forçar alternância com base no 1º bit
                raw = self._get_column_bits("Frente")
                if is_all_v(raw):
                    messagebox.showerror("Valor inválido", "valor impossível")
                    # volta ao recomendado
                    self._set_column_bits("Frente", self.REC["Frente"])
                # recria como alternado pelo 1º bit
                first = self._get_column_bits("Frente")[0]
                frente_bits = make_alternating_from(first)
                self._set_column_bits("Frente", frente_bits)
                # Trás = oposto e travado
                self._set_column_bits("Trás", invert(frente_bits), disabled=True)

            elif which == "Direita":
                raw = self._get_column_bits("Direita")
                if is_all_v(raw):
                    messagebox.showerror("Valor inválido", "valor impossível")
                    self._set_column_bits("Direita", self.REC["Direita"])
                # monta padrão centros/extremos a partir do 1º bit
                first = self._get_column_bits("Direita")[0]
                direita_bits = make_centers_or_edges_from(first)
                self._set_column_bits("Direita", direita_bits)
                # Esquerda = oposto e travado
                self._set_column_bits("Esquerda", invert(direita_bits), disabled=True)

            # Regras extras: impedir vetores iguais nas duplas e também Frente=Direita
            self._validate_no_equal_vectors()

        finally:
            self._updating = False

    def _validate_no_equal_vectors(self):
        fr = self._get_column_bits("Frente")
        tr = self._get_column_bits("Trás")
        dr = self._get_column_bits("Direita")
        es = self._get_column_bits("Esquerda")

        # Duplas nunca podem ser iguais
        if fr == tr:
            messagebox.showerror("Valor inválido", "Frente e Trás não podem ser iguais.")
            # Corrige Trás como oposto
            self._set_column_bits("Trás", invert(fr), disabled=True)

        if dr == es:
            messagebox.showerror("Valor inválido", "Direita e Esquerda não podem ser iguais.")
            # Corrige Esquerda como oposto
            self._set_column_bits("Esquerda", invert(dr), disabled=True)

        # Também impedir Frente == Direita (exemplo do usuário)
        if fr == dr:
            messagebox.showerror("Valor inválido", "Frente e Direita não podem ter a mesma ordem.")
            # Ajusta Direita para o outro padrão (troca centros↔extremidades)
            if dr == [0,1,1,0]:
                self._set_column_bits("Direita", [1,0,0,1])
            else:
                self._set_column_bits("Direita", [0,1,1,0])
            # E atualiza Esquerda oposta
            dr2 = self._get_column_bits("Direita")
            self._set_column_bits("Esquerda", invert(dr2), disabled=True)

        # Última checagem de impossíveis
        for name, vec in [("Frente",fr), ("Trás",tr), ("Direita",dr), ("Esquerda",es)]:
            if is_all_v(vec):
                messagebox.showerror("Valor inválido", f"{name}: valor impossível")
                # Restaura recomendado desse eixo
                self._restore_recommended(name)

    def _restore_recommended(self, name):
        if name == "Frente":
            self._set_column_bits("Frente", self.REC["Frente"])
            self._set_column_bits("Trás",   self.REC["Trás"], disabled=True)
        elif name == "Trás":
            self._set_column_bits("Trás", self.REC["Trás"], disabled=True)
        elif name == "Direita":
            self._set_column_bits("Direita",  self.REC["Direita"])
            self._set_column_bits("Esquerda", self.REC["Esquerda"], disabled=True)
        elif name == "Esquerda":
            self._set_column_bits("Esquerda", self.REC["Esquerda"], disabled=True)

# ---------- executar ----------
if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
