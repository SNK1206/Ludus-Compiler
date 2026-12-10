"""Tabla de Símbolos con ámbitos por Actor y registro de Propiedades."""

from dataclasses import dataclass, field

from ludus.core.errors import SemanticError

LudusValue = int | float | bool


@dataclass(frozen=True)
class PropertySymbol:
    """Representa una propiedad declarada dentro de un Actor."""

    name: str
    data_type: str  # "entero", "real", "booleano"
    initial_value: LudusValue
    line: int
    column: int


@dataclass
class ActorScope:
    """Ámbito de símbolos perteneciente a un Actor específico."""

    name: str
    line: int
    column: int
    properties: dict[str, PropertySymbol] = field(default_factory=dict)

    def define_property(self, prop: PropertySymbol) -> None:
        """Registra una propiedad en el ámbito del actor, evitando duplicados (SEM002)."""
        if prop.name in self.properties:
            raise SemanticError(
                "SEM002",
                f"La propiedad '{prop.name}' ya fue declarada en el actor '{self.name}'.",
                prop.line,
                prop.column,
            )
        self.properties[prop.name] = prop

    def resolve_property(self, name: str) -> PropertySymbol | None:
        """Busca una propiedad por nombre dentro del ámbito del actor."""
        return self.properties.get(name)


class SymbolTable:
    """Tabla de símbolos global que gestiona todos los actores y sus ámbitos."""

    def __init__(self) -> None:
        self._actors: dict[str, ActorScope] = {}

    def define_actor(self, name: str, line: int, column: int) -> ActorScope:
        """Registra un nuevo actor en el ámbito global (SEM001 si ya existe)."""
        if name in self._actors:
            raise SemanticError(
                "SEM001",
                f"El actor '{name}' ya fue declarado previamente.",
                line,
                column,
            )
        scope = ActorScope(name=name, line=line, column=column)
        self._actors[name] = scope
        return scope

    def resolve_actor(self, name: str) -> ActorScope | None:
        """Retorna el ámbito de un actor o None si no existe."""
        return self._actors.get(name)

    def has_actor(self, name: str) -> bool:
        """Indica si un actor está registrado en la tabla de símbolos."""
        return name in self._actors

    @property
    def actors(self) -> dict[str, ActorScope]:
        """Acceso de solo lectura al diccionario de actores."""
        return dict(self._actors)
