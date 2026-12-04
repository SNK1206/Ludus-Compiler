"""Consola de diagnóstico para resultados de análisis y errores léxicos/sintácticos."""

import tkinter as tk


class ConsolePanel(tk.Frame):
    """Muestra resúmenes en verde y errores (L*, S*) en rojo."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg="#181825")
        header = tk.Label(
            self,
            text="CONSOLA DE DIAGNÓSTICO",
            bg="#181825",
            fg="#bac2de",
            anchor="w",
            font=("Sans", 9, "bold"),
        )
        header.pack(fill="x", padx=8, pady=(4, 0))

        self.output = tk.Text(
            self,
            height=4,
            wrap="word",
            bg="#11111b",
            fg="#cdd6f4",
            border=0,
            padx=8,
            pady=4,
            font=("Consolas", 10),
            state="disabled",
        )
        self.output.pack(fill="both", expand=True, padx=6, pady=(2, 6))
        self.output.tag_configure("ok", foreground="#a6e3a1", font=("Consolas", 10, "bold"))
        self.output.tag_configure("error", foreground="#f38ba8", font=("Consolas", 10, "bold"))
        self.output.tag_configure("info", foreground="#89b4fa")

    def clear(self) -> None:
        """Limpia los mensajes de la consola."""
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def log_success(self, message: str) -> None:
        """Muestra un mensaje de éxito en verde."""
        self._append(f"✔ {message}\n", "ok")

    def log_error(self, message: str) -> None:
        """Muestra un error léxico o sintáctico en rojo."""
        self._append(f"✖ {message}\n", "error")

    def log_info(self, message: str) -> None:
        """Muestra un mensaje informativo."""
        self._append(f"ℹ {message}\n", "info")

    def _append(self, text: str, tag: str) -> None:
        self.output.configure(state="normal")
        self.output.insert("end", text, tag)
        self.output.see("end")
        self.output.configure(state="disabled")
