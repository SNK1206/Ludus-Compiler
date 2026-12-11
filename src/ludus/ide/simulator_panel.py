"""Simulador visual 2D en vivo impulsado por el AST de Ludus-DSL."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass, field
from typing import Any

from ludus.parser.ast_nodes import (
    AccionNode,
    ActorNode,
    AsignacionNode,
    BinOpNode,
    CondicionalNode,
    ExprNode,
    IdentifierNode,
    LiteralNode,
    ProgramNode,
    ReglaNode,
    StmtNode,
    UnaryOpNode,
)

_KEY_MAP: dict[str, str] = {
    "space": "TECLA_ESPACIO",
    "w": "TECLA_W",
    "a": "TECLA_A",
    "s": "TECLA_S",
    "d": "TECLA_D",
    "up": "TECLA_ARRIBA",
    "down": "TECLA_ABAJO",
    "left": "TECLA_IZQUIERDA",
    "right": "TECLA_DERECHA",
    "return": "TECLA_ENTER",
}

_ENTITY_STYLES: dict[str, tuple[str, int, int]] = {
    "jugador": ("#89b4fa", 32, 42),
    "escalador": ("#89b4fa", 32, 42),
    "paletaizquierda": ("#cba6f7", 16, 90),
    "paletaderecha": ("#cba6f7", 16, 90),
    "pelota": ("#f9e2af", 18, 18),
    "gema": ("#94e2d5", 22, 22),
    "moneda": ("#f9e2af", 18, 18),
    "enemigo": ("#f38ba8", 28, 28),
    "plataforma": ("#a6e3a1", 110, 16),
}


@dataclass
class RuntimeEntity:
    """Instancia en ejecución de un actor o sprite creado en escena."""

    name: str
    props: dict[str, int | float | bool] = field(default_factory=dict)
    rules: tuple[ReglaNode, ...] = ()
    x: float = 100.0
    y: float = 260.0
    vx: float = 0.0
    vy: float = 0.0
    width: float = 32.0
    height: float = 32.0
    color: str = "#89b4fa"
    is_spawned: bool = False
    alive: bool = True

    def sync_from_props(self) -> None:
        if "x" in self.props and isinstance(self.props["x"], (int, float)):
            self.x = float(self.props["x"])
        if "y" in self.props and isinstance(self.props["y"], (int, float)):
            self.y = float(self.props["y"])
        if "vx" in self.props and isinstance(self.props["vx"], (int, float)):
            self.vx = float(self.props["vx"])
        if "vy" in self.props and isinstance(self.props["vy"], (int, float)):
            self.vy = float(self.props["vy"])
        if "ancho" in self.props and isinstance(self.props["ancho"], (int, float)):
            self.width = float(self.props["ancho"])
        if "alto" in self.props and isinstance(self.props["alto"], (int, float)):
            self.height = float(self.props["alto"])

    def sync_to_props(self) -> None:
        if "x" in self.props:
            self.props["x"] = (
                int(round(self.x)) if isinstance(self.props["x"], int) else round(self.x, 2)
            )
        if "y" in self.props:
            self.props["y"] = (
                int(round(self.y)) if isinstance(self.props["y"], int) else round(self.y, 2)
            )
        if "vx" in self.props:
            self.props["vx"] = (
                int(round(self.vx)) if isinstance(self.props["vx"], int) else round(self.vx, 2)
            )
        if "vy" in self.props:
            self.props["vy"] = (
                int(round(self.vy)) if isinstance(self.props["vy"], int) else round(self.vy, 2)
            )


class SimulatorEngine:
    """Motor de simulación 2D desacoplado de Tkinter para facilitar pruebas unitarias."""

    WORLD_W = 640
    WORLD_H = 380
    GROUND_Y = 340

    def __init__(self) -> None:
        self.program: ProgramNode | None = None
        self.entities: list[RuntimeEntity] = []
        self.pressed_keys: set[str] = set()

    def clear(self) -> None:
        """Limpia el estado de la simulación."""
        self.program = None
        self.entities.clear()
        self.pressed_keys.clear()

    def load_program(self, program: ProgramNode) -> None:
        """Carga un `ProgramNode` validado y ejecuta las reglas `al_iniciar`."""
        self.program = program
        self.restart()

    def restart(self) -> None:
        """Reinicia todos los actores y dispara los eventos `al_iniciar`."""
        self.entities.clear()
        self.pressed_keys.clear()
        if self.program is None:
            return

        for idx, actor in enumerate(self.program.actors):
            self.entities.append(self._build_actor_entity(actor, idx))

        for ent in list(self.entities):
            for rule in ent.rules:
                if rule.event_name == "al_iniciar":
                    self.exec_block(ent, rule.body)

        for ent in self.entities:
            if ent.y > self.GROUND_Y - ent.height and "y" not in ent.props:
                ent.y = float(self.GROUND_Y - ent.height)

    def press_key(self, key_token: str) -> None:
        """Registra una tecla presionada y dispara `al_presionar` en el primer pulso."""
        first_press = key_token not in self.pressed_keys
        self.pressed_keys.add(key_token)
        if first_press:
            self.dispatch_key_event(key_token)

    def release_key(self, key_token: str) -> None:
        """Libera una tecla previamente presionada."""
        self.pressed_keys.discard(key_token)

    def step(self) -> None:
        """Avanza un fotograma: teclas mantenidas, físicas 2D y colisiones AABB."""
        for key_token in list(self.pressed_keys):
            self.dispatch_key_event(key_token)

        move_dx = 0.0
        if "TECLA_IZQUIERDA" in self.pressed_keys or "TECLA_A" in self.pressed_keys:
            move_dx -= 4.0
        if "TECLA_DERECHA" in self.pressed_keys or "TECLA_D" in self.pressed_keys:
            move_dx += 4.0

        for ent in self.entities:
            if not ent.alive or ent.is_spawned:
                continue

            has_gravity = "gravedad" in ent.props
            has_vel = "vx" in ent.props or "vy" in ent.props

            if has_gravity:
                if (
                    move_dx != 0.0
                    and not self._actor_handles_key(ent, "TECLA_A")
                    and not self._actor_handles_key(ent, "TECLA_IZQUIERDA")
                ):
                    ent.x = max(0.0, min(self.WORLD_W - ent.width, ent.x + move_dx))

                grav = float(ent.props.get("gravedad", 9.81)) * 0.08
                ent.vy += grav
                ent.x += ent.vx
                ent.y += ent.vy

                floor_limit = self.GROUND_Y - ent.height
                if ent.y >= floor_limit:
                    ent.y = floor_limit
                    ent.vy = 0.0
                    if "en_suelo" in ent.props:
                        ent.props["en_suelo"] = True
            elif has_vel:
                ent.x += ent.vx
                ent.y += ent.vy
                if ent.y <= 0.0:
                    ent.y = 0.0
                    ent.vy = abs(ent.vy)
                elif ent.y + ent.height >= self.WORLD_H:
                    ent.y = self.WORLD_H - ent.height
                    ent.vy = -abs(ent.vy)
                if ent.x + ent.width >= self.WORLD_W:
                    ent.x = self.WORLD_W - ent.width
                    ent.vx = -abs(ent.vx)
                elif ent.x < 0.0:
                    ent.x = self.WORLD_W * 0.55
                    ent.y = self.WORLD_H * 0.5

            ent.x = max(0.0, min(self.WORLD_W - ent.width, ent.x))
            ent.y = max(0.0, min(self.WORLD_H - ent.height, ent.y))
            ent.sync_to_props()

        self.check_collisions()

    def dispatch_key_event(self, key_token: str) -> None:
        for ent in list(self.entities):
            if not ent.alive:
                continue
            for rule in ent.rules:
                if rule.event_name == "al_presionar" and rule.event_arg == key_token:
                    self.exec_block(ent, rule.body)
                    ent.sync_to_props()

    def check_collisions(self) -> None:
        active = [e for e in self.entities if e.alive]
        for i, a in enumerate(active):
            if not a.rules:
                continue
            for j, b in enumerate(active):
                if i == j or not b.alive:
                    continue
                if self.overlaps(a, b):
                    for rule in a.rules:
                        if rule.event_name == "al_colisionar" and rule.event_arg == b.name:
                            if b.name.lower() == "plataforma" and a.vy >= 0:
                                a.y = b.y - a.height
                                a.vy = 0.0
                            self.exec_block(a, rule.body)
                            a.sync_to_props()

    @staticmethod
    def overlaps(a: RuntimeEntity, b: RuntimeEntity) -> bool:
        return (
            a.x < b.x + b.width
            and a.x + a.width > b.x
            and a.y < b.y + b.height
            and a.y + a.height > b.y
        )

    @staticmethod
    def _actor_handles_key(ent: RuntimeEntity, key_name: str) -> bool:
        return any(r.event_name == "al_presionar" and r.event_arg == key_name for r in ent.rules)

    def _build_actor_entity(self, actor: ActorNode, index: int) -> RuntimeEntity:
        color, default_w, default_h = _ENTITY_STYLES.get(actor.name.lower(), ("#89b4fa", 32, 32))
        ent = RuntimeEntity(
            name=actor.name,
            rules=actor.rules,
            x=80.0 + index * 110.0,
            y=float(self.GROUND_Y - default_h),
            width=float(default_w),
            height=float(default_h),
            color=color,
        )
        for prop in actor.properties:
            ent.props[prop.name] = self.eval_expr(ent, prop.initial_value)
        ent.sync_from_props()
        return ent

    def exec_block(self, actor: RuntimeEntity, stmts: tuple[StmtNode, ...]) -> None:
        for stmt in stmts:
            if isinstance(stmt, AsignacionNode):
                actor.props[stmt.target] = self.eval_expr(actor, stmt.value)
                actor.sync_from_props()
            elif isinstance(stmt, AccionNode):
                self.exec_action(actor, stmt)
            elif isinstance(stmt, CondicionalNode):
                if bool(self.eval_expr(actor, stmt.condition)):
                    self.exec_block(actor, stmt.then_body)
                elif stmt.else_body:
                    self.exec_block(actor, stmt.else_body)

    def exec_action(self, actor: RuntimeEntity, action: AccionNode) -> None:
        name = action.action_name
        if name == "crear" and len(action.args) >= 3:
            target_arg = action.args[0]
            sprite_name = target_arg.name if isinstance(target_arg, IdentifierNode) else "Objeto"
            sx = float(self.eval_expr(actor, action.args[1]))
            sy = float(self.eval_expr(actor, action.args[2]))
            color, w, h = _ENTITY_STYLES.get(sprite_name.lower(), ("#f9e2af", 24, 24))
            self.entities.append(
                RuntimeEntity(
                    name=sprite_name,
                    x=sx,
                    y=sy,
                    width=float(w),
                    height=float(h),
                    color=color,
                    is_spawned=True,
                )
            )
        elif name == "mover" and len(action.args) >= 2:
            dx = float(self.eval_expr(actor, action.args[0]))
            dy = float(self.eval_expr(actor, action.args[1]))
            actor.x = max(0.0, min(self.WORLD_W - actor.width, actor.x + dx))
            actor.y = max(0.0, min(self.WORLD_H - actor.height, actor.y + dy))
            actor.sync_to_props()
        elif name == "aplicar_impulso" and len(action.args) >= 2:
            ix = float(self.eval_expr(actor, action.args[0]))
            iy = float(self.eval_expr(actor, action.args[1]))
            actor.vx += ix
            actor.vy = -abs(iy) if iy != 0 else actor.vy
            actor.sync_to_props()
        elif name == "destruir" and len(action.args) >= 1:
            target_arg = action.args[0]
            if isinstance(target_arg, IdentifierNode):
                for other in self.entities:
                    if other.alive and other.name == target_arg.name:
                        other.alive = False
                        break

    def eval_expr(self, actor: RuntimeEntity, expr: ExprNode) -> int | float | bool:
        if isinstance(expr, LiteralNode):
            return expr.value
        if isinstance(expr, IdentifierNode):
            return actor.props.get(expr.name, 0)
        if isinstance(expr, UnaryOpNode):
            val = self.eval_expr(actor, expr.operand)
            if expr.op == "-" and isinstance(val, (int, float)) and not isinstance(val, bool):
                return -val
            return val
        if isinstance(expr, BinOpNode):
            left = self.eval_expr(actor, expr.left)
            right = self.eval_expr(actor, expr.right)
            if expr.op == "==":
                return left == right
            if expr.op == "!=":
                return left != right
            if isinstance(left, (int, float)) and isinstance(right, (int, float)):
                if expr.op == "+":
                    return left + right
                if expr.op == "-":
                    return left - right
                if expr.op == "*":
                    return left * right
                if expr.op == "/":
                    return left / right if right != 0 else 0
                if expr.op == "<":
                    return left < right
                if expr.op == "<=":
                    return left <= right
                if expr.op == ">":
                    return left > right
                if expr.op == ">=":
                    return left >= right
        return 0


class SimulatorPanel(tk.Frame):
    """Lienzo interactivo 2D que renderiza el estado de `SimulatorEngine`."""

    WORLD_W = SimulatorEngine.WORLD_W
    WORLD_H = SimulatorEngine.WORLD_H
    GROUND_Y = SimulatorEngine.GROUND_Y

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg="#1e1e2e")
        self.engine = SimulatorEngine()
        self._running = False
        self._after_id: str | None = None

        ctrl = tk.Frame(self, bg="#181825", pady=4, padx=6)
        ctrl.pack(fill="x", padx=4, pady=(4, 2))

        btn_cfg: dict[str, Any] = {
            "bg": "#313244",
            "fg": "#cdd6f4",
            "activebackground": "#45475a",
            "activeforeground": "#ffffff",
            "relief": "flat",
            "padx": 8,
            "pady": 2,
            "font": ("Sans", 9, "bold"),
            "cursor": "hand2",
        }
        tk.Button(ctrl, text="▶ Iniciar / Reiniciar", command=self.restart, **btn_cfg).pack(
            side="left", padx=(0, 4)
        )
        tk.Button(ctrl, text="⏸ Pausar", command=self.pause, **btn_cfg).pack(
            side="left", padx=(0, 8)
        )

        self._hint_label = tk.Label(
            ctrl,
            text="Clic en el lienzo para controles (Espacio, W/A/S/D, Flechas)",
            bg="#181825",
            fg="#a6adc8",
            font=("Sans", 8),
        )
        self._hint_label.pack(side="right")

        self.canvas = tk.Canvas(
            self,
            width=self.WORLD_W,
            height=self.WORLD_H,
            bg="#11111b",
            highlightthickness=1,
            highlightbackground="#313244",
            takefocus=1,
        )
        self.canvas.pack(fill="both", expand=True, padx=4, pady=2)
        self.canvas.bind("<Button-1>", lambda _e: self.canvas.focus_set())
        self.canvas.bind("<KeyPress>", self._on_key_press)
        self.canvas.bind("<KeyRelease>", self._on_key_release)

        self.hud_label = tk.Label(
            self,
            text="Sin simulación activa. Presiona '▶ Analizar (F5)' con un programa válido.",
            bg="#181825",
            fg="#a6e3a1",
            anchor="w",
            padx=8,
            pady=4,
            font=("Consolas", 9),
        )
        self.hud_label.pack(fill="x", padx=4, pady=(2, 4))
        self._draw_empty_state()

    def clear(self) -> None:
        """Detiene la simulación y limpia el lienzo."""
        self.pause()
        self.engine.clear()
        self._draw_empty_state()
        self.hud_label.configure(
            text="Sin simulación activa. Presiona '▶ Analizar (F5)' con un programa válido."
        )

    def load_program(self, program: ProgramNode, auto_start: bool = True) -> None:
        """Carga un `ProgramNode` validado y ejecuta `al_iniciar`."""
        self.engine.load_program(program)
        self.restart(auto_start=auto_start)

    def restart(self, auto_start: bool = True) -> None:
        """Reinicia todos los actores y vuelve a disparar los eventos `al_iniciar`."""
        self.pause()
        self.engine.restart()
        if self.engine.program is None:
            self._draw_empty_state()
            return
        self._render()
        if auto_start:
            self._running = True
            self.canvas.focus_set()
            self._schedule_tick()

    def pause(self) -> None:
        """Pausa el bucle de simulación."""
        self._running = False
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _schedule_tick(self) -> None:
        if self._running and self._after_id is None:
            self._after_id = self.after(20, self._tick)

    def _tick(self) -> None:
        self._after_id = None
        if not self._running:
            return
        self.engine.step()
        self._render()
        self._schedule_tick()

    def _on_key_press(self, event: tk.Event[Any]) -> None:
        key_token = _KEY_MAP.get(event.keysym.lower())
        if key_token is not None:
            self.engine.press_key(key_token)

    def _on_key_release(self, event: tk.Event[Any]) -> None:
        key_token = _KEY_MAP.get(event.keysym.lower())
        if key_token is not None:
            self.engine.release_key(key_token)

    def _draw_empty_state(self) -> None:
        self.canvas.delete("all")
        self.canvas.create_text(
            self.WORLD_W // 2,
            self.WORLD_H // 2,
            text="Vista Previa 2D de Ludus-DSL\nPresiona ▶ Analizar (F5) para ejecutar tu escena",
            fill="#6c7086",
            font=("Sans", 11, "bold"),
            justify="center",
        )

    def _render(self) -> None:
        self.canvas.delete("all")
        self.canvas.create_line(
            0, self.GROUND_Y, self.WORLD_W, self.GROUND_Y, fill="#313244", width=2
        )

        hud_parts: list[str] = []
        for ent in self.engine.entities:
            if not ent.alive:
                continue
            x1, y1 = ent.x, ent.y
            x2, y2 = ent.x + ent.width, ent.y + ent.height
            if ent.name.lower() in ("pelota", "moneda", "gema"):
                self.canvas.create_oval(x1, y1, x2, y2, fill=ent.color, outline="#cdd6f4")
            else:
                self.canvas.create_rectangle(
                    x1, y1, x2, y2, fill=ent.color, outline="#cdd6f4", width=1
                )
            self.canvas.create_text(
                (x1 + x2) / 2,
                max(10.0, y1 - 9),
                text=ent.name,
                fill="#cdd6f4",
                font=("Consolas", 8, "bold"),
            )
            if not ent.is_spawned and ent.props:
                summary = ", ".join(f"{k}={v}" for k, v in list(ent.props.items())[:5])
                hud_parts.append(f"{ent.name}[{summary}]")

        self.hud_label.configure(
            text=" | ".join(hud_parts) if hud_parts else "Escena activa en ejecución."
        )
