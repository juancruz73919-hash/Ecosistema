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
- **Superdepredador** (dorado): una serpiente de luz enorme y rara que solo caza
  depredadores. Los rastrea por todo el mundo, los arrastra con rayos y se los
  traga. Su rugido los espanta, así que las criaturas perseguidas se refugian a su
  lado. Tras seis comidas pone un huevo, y al morir su cuerpo abona el suelo.
- **Luminarias** (chispas blancas): viven en simbiosis con las criaturas. Les dan
  energía de día y luz para ver de noche; sin una criatura que las proteja, se apagan.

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
- **Nidos y territorios**: cada familia puede fundar un nido y echa a las criaturas
  de otras familias que entran en su terreno.
- **Zonas**: los oasis están llenos de plantas, los desiertos cansan y las zonas
  tóxicas hieren. La resistencia al calor y al veneno se hereda.
- **Eventos**: lluvia de nutrientes, tormentas eléctricas, plagas contagiosas y
  meteoritos.
- **Estaciones**: cambian los colores y cuánta comida crece.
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
| Botón derecho y arrastrar | Mover la cámara aunque haya un poder elegido |
| B | Seguir al superdepredador |
| P | Mostrar u ocultar el panel de control |
| 1 a 9, Esc | Elegir un poder, o volver a mirar |
| G | Gráficas: población, familias y árbol genealógico |
| F5 / F9 | Guardar el mundo / abrir el guardado |
| S | Mostrar los sentidos de los más cercanos |
| M | Activar o silenciar el sonido |
| Espacio | Pausa |
| R | Reiniciar |

El panel cambia la comida, la velocidad, el límite de seres, la duración del día y la
mutación. También tiene los poderes: sembrar plantas, soltar seres vivos, crear
remolinos y provocar eventos donde hagas clic.

El mundo se guarda en `partidas/mundo.json`. Hay una sola partida: guardar de nuevo
reemplaza la anterior.

Todos los valores están en `configuracion/ajustes.py`: el tamaño del mundo, el tope
de seres vivos (`SERES_MAXIMOS`), la comida, los colores y demás. Si va lento, baja
`SERES_MAXIMOS` y `PLANTAS_POR_SEGUNDO`.
