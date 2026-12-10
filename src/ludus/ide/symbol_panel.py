"""Panel visor de la Tabla de Símbolos (actores, propiedades, tipos y ubicaciones)."""

import tkinter as tk
from tkinter import ttk

from ludus.core.symbol_table import SymbolTable


class SymbolPanel(tk.Frame):
    """Muestra los ámbitos por Actor y sus propiedades en un `ttk.Treeview`."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg="#1e1e2e")
        columns = ("actor", "propiedad", "tipo", "valor", "pos")
        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("actor", text="Actor")
        self.tree.heading("propiedad", text="Propiedad")
        self.tree.heading("tipo", text="Tipo")
        self.tree.heading("valor", text="Valor Inicial")
        self.tree.heading("pos", text="Línea:Col")

        self.tree.column("actor", width=110, anchor="w")
        self.tree.column("propiedad", width=120, anchor="w")
        self.tree.column("tipo", width=85, anchor="center")
        self.tree.column("valor", width=100, anchor="center")
        self.tree.column("pos", width=75, anchor="center")

        yscroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        yscroll.pack(side="right", fill="y", pady=4)

    def clear(self) -> None:
        """Limpia todas las filas de la tabla de símbolos."""
        for row in self.tree.get_children():
            self.tree.delete(row)

    def set_symbol_table(self, symbol_table: SymbolTable) -> None:
        """Puebla la tabla con los actores y propiedades de `SymbolTable`."""
        self.clear()
        for actor_name, scope in symbol_table.actors.items():
            if not scope.properties:
                self.tree.insert(
                    "",
                    "end",
                    values=(actor_name, "-", "-", "-", f"{scope.line}:{scope.column}"),
                )
                continue
            for prop in scope.properties.values():
                val_str = (
                    "verdadero"
                    if prop.initial_value is True
                    else ("falso" if prop.initial_value is False else str(prop.initial_value))
                )
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        actor_name,
                        prop.name,
                        prop.data_type,
                        val_str,
                        f"{prop.line}:{prop.column}",
                    ),
                )
