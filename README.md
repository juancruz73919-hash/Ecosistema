# Ecosistema

Simulación de un ecosistema neón hecha en Python con pygame.

```
python principal.py
```

## Quién vive aquí

Hasta 1000 seres vivos a la vez, en un mundo mucho más grande que la ventana.

**Plantas**

| Planta | Dónde crece | Quién la come |
| --- | --- | --- |
| Racimo | Casi en todas partes | Errantes y versátiles |
| Helecho | En el campo abierto | Errantes y versátiles |
| Loto | Sobre todo en los oasis | Las tres presas |
| Cactus | En los desiertos | Errantes |
| Espora | En las zonas tóxicas | Errantes |

**Presas**: figuras abstractas de luz que absorben plantas, huyen, nadan en grupo y se
dividen.

- **Errante** (turquesa y celeste; polígonos y anillos): come cualquier planta, pero
  aprovecha poco de cada una.
- **Versátil** (azul e índigo; constelaciones y espirales): el punto medio. Come tres
  plantas y las aprovecha bien.
- **Devota** (violeta y magenta; rosas y nudos): solo come loto, y con uno recupera casi
  toda su energía y su vida.

**Depredadores**: acechan, atacan y absorben a su presa.

- **Coloso** (rojo): lento, pero grande, resistente y de mucho aliento.
- **Centella** (naranja): muy rápida, pero frágil, y se cansa enseguida.

**Otros seres**

- **Superdepredador** (dorado): un dragón de luz enorme y raro que solo caza
  depredadores. Los rastrea por todo el mundo, los arrastra con rayos y se los
  traga. A un coloso sano primero tiene que romperle la coraza. Su rugido los
  espanta, así que las criaturas perseguidas se refugian a su lado. Tras seis comidas pone un huevo, y al morir su cuerpo abona el suelo.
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
- **Luz**: cada ser ilumina y tiñe lo que tiene cerca. Las plantas brillan menos que las
  presas, y estas menos que los cazadores. El brillo palpita con el miedo, se apaga con
  el hambre y destella al comer o dividirse.
- **Linajes evolucionados**: desde la cuarta generación sus colores se vuelven tornasol.
- **Estelas**: la errante deja una cinta; la versátil, polvo de estrellas; la devota,
  anillos; el coloso, dos surcos, y la centella, un relámpago.
- **De cerca**: al acercar la cámara aparecen filamentos, runas y chispas.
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
- **Migración**: si una raza casi desaparece, llegan nuevos desde un borde.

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
| H | Guía para reconocer cada especie |
| G | Gráficas: población, familias y árbol genealógico |
| F5 / F9 | Guardar el mundo / abrir el guardado |
| S | Mostrar los sentidos de los más cercanos |
| M | Activar o silenciar el sonido |
| Espacio | Pausa |
| R | Reiniciar |

El panel cambia la comida, la velocidad, el límite de seres, la duración del día y la
mutación. También tiene los poderes: sembrar plantas, soltar seres vivos, crear
remolinos y provocar eventos donde hagas clic. Si pulsas otra vez Plantas, Criaturas o
el botón de depredadores, eliges el tipo.

El mundo se guarda en `partidas/mundo.json`. Hay una sola partida: guardar de nuevo
reemplaza la anterior.

Las plantas y las razas se ajustan en `configuracion/especies.py`. Los demás valores
están en `configuracion/ajustes.py`: el tamaño del mundo, el tope
de seres vivos (`SERES_MAXIMOS`), la comida, los colores y demás. Ahí también se ajusta la luz
(`BRILLO_PLANTAS`, `LUZ_PROPIA`, `FUERZA_RESPLANDOR`). Si va lento, baja
`SERES_MAXIMOS` y `PLANTAS_POR_SEGUNDO`.
