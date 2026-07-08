import tkinter as tk
from tkinter import ttk
root = tk.Tk()

root.title("KAFU")
root.geometry("900x600")
root.configure(bg="white")
ttk.Style().theme_use("clam")
titulo = tk.Label(
    root,
    text="KAFU",
    font=("Helvetica", 32, "bold"),
    bg="white"
)

subtitulo = tk.Label(
    root,
    text="Tu asistente de conocimiento",
    font=("Helvetica", 14),
    bg="white"
)

titulo.pack(pady=(120, 10))
subtitulo.pack()

root.mainloop()