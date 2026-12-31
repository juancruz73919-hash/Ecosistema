# Ecosistema

Simulación de un ecosistema neón hecha en Python con pygame.

```
python principal.py
```

## Qué hay por ahora

- **Plantas** (verdes): brotan solas, crecen y se encogen cuando se las comen.
- **Criaturas** (células azules): gastan energía, buscan plantas y comen. Sin
  energía pierden vida, y sin vida mueren.
- **Olfato**: detecta en todas las direcciones, cerca y con poca precisión.
- **Vista**: llega más lejos y es exacta, pero solo hacia adelante.

## Controles

| Control | Acción |
| --- | --- |
| Clic en una criatura | Ver su vida, energía, olfato y vista |
| S | Mostrar los sentidos de todas |
| Espacio | Pausa |
| R | Reiniciar |

Todos los valores (cantidad, rangos, colores) están en `configuracion/ajustes.py`.
