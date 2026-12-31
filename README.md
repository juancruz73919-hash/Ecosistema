# Ecosistema

Simulación de un ecosistema neón hecha en Python con pygame.

```
python principal.py
```

## Qué hay por ahora

- **Plantas** (verdes): brotan solas y crecen hasta que una criatura las absorbe.
- **Criaturas** (células azules): gastan energía, buscan plantas y se fusionan
  con ellas. Sin energía pierden vida, y sin vida mueren.
- **Hambre**: crece al gastar energía. Con hambre buscan comida, se apuran y su
  color pasa de azul a violeta.
- **Miedo**: aparece al ver u oler un depredador, y las hace huir. Todavía no hay
  depredadores: bastará con agregar a `mundo.depredadores` objetos con
  `especie = "depredador"` y `posicion`.
- **Reproducción**: una célula adulta y bien alimentada se divide en dos y reparte
  su energía. Las hijas heredan sus rasgos con pequeñas mutaciones.
- **Olfato**: detecta en todas las direcciones, cerca y con poca precisión.
- **Vista**: llega más lejos y es exacta, pero solo hacia adelante.
- **Brillo**: todo irradia luz y las criaturas dejan una estela al moverse.

## Controles

| Control | Acción |
| --- | --- |
| Clic en una criatura | Ver su vida, energía, hambre, miedo y sentidos |
| S | Mostrar los sentidos de todas |
| Espacio | Pausa |
| R | Reiniciar |

Todos los valores (cantidad, rangos, colores) están en `configuracion/ajustes.py`.
