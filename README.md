# Ecosistema

Simulación de un ecosistema neón hecha en Python con pygame.

```
python principal.py
```

## Quién vive aquí

Hasta 1000 seres vivos a la vez, en un mundo mucho más grande que la ventana.

- **Plantas** (racimos verdes): brotan y crecen, sobre todo de día.
- **Criaturas** (de turquesa a violeta): figuras abstractas de luz que absorben
  plantas, huyen, nadan en grupo y se dividen. Hay seis familias de figuras:
  polígonos, rosas, constelaciones, espirales, nudos y anillos.
- **Depredadores** (rojos): estrellas de puntas y vórtices de cuchillas. Acechan,
  atacan a toda velocidad y absorben a su presa, pero se cansan rápido.

## Cómo funciona

- **Sentidos**: el olfato detecta en todas las direcciones, cerca y con poca
  precisión. La vista llega más lejos, pero solo hacia adelante, y de noche se acorta.
- **Hambre**: las hace buscar comida y apurarse. Su luz se apaga y titila.
- **Miedo**: al notar un depredador huyen y lanzan un destello blanco que avisa a
  las criaturas cercanas.
- **Ciclo de la vida**: mueren de hambre o de viejas y se deshacen en partículas
  que abonan el suelo. Ahí brotan plantas nuevas.
- **Evolución**: las hijas heredan el color, la figura, su simetría, el tamaño, la
  velocidad y los sentidos, con mutaciones. Ser grande, veloz o de sentidos agudos
  gasta más energía.
- **Grupos**: las de color parecido nadan juntas, unidas por hilos de luz.
- **Día y noche**: un día dura 90 segundos.
- **Corrientes**: arrastran plantas, seres vivos, chispas y el polvo del fondo.
- **Sonido**: tonos suaves para lo que pasa dentro de la pantalla.
- **Migración**: si una especie casi desaparece, llegan nuevos desde un borde.

## Controles

| Control | Acción |
| --- | --- |
| Rueda del ratón | Acercar y alejar |
| Arrastrar o flechas | Mover la cámara |
| 0 | Ver el mundo entero |
| Clic en un ser vivo | Seguirlo y ver su vida, energía, hambre y sentidos |
| S | Mostrar los sentidos de los más cercanos |
| M | Activar o silenciar el sonido |
| Espacio | Pausa |
| R | Reiniciar |

Todos los valores están en `configuracion/ajustes.py`: el tamaño del mundo, el tope
de seres vivos (`SERES_MAXIMOS`), la comida, los colores y demás. Si va lento, baja
`SERES_MAXIMOS` y `PLANTAS_POR_SEGUNDO`.
