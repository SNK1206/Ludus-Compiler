# Guía de Usuario de Ludus-DSL

## Estructura de un programa `.lud`

```ludus
actor Jugador {
    propiedad vidas : entero = 3;
    propiedad gravedad : real = 9.81;
    propiedad en_suelo : booleano = verdadero;

    regla al_iniciar {
        crear(Gema, 260, 500);
    }

    regla al_presionar(TECLA_ESPACIO) {
        si (en_suelo == verdadero) {
            aplicar_impulso(0, -12);
            en_suelo = falso;
        }
    }
}
```

## Comandos de la CLI

- `ludus lex examples/juego_plataforma.lud`: Muestra la tabla de tokens del AFD.
- `ludus ast examples/juego_plataforma.lud`: Imprime el Árbol de Sintaxis Abstracta.
