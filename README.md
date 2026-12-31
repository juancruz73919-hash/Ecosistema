# Ecosistema

Simulación de un ecosistema neón hecha en Python con pygame.

```
python principal.py
```

## Quién vive aquí

- **Plantas** (verdes): brotan y crecen, sobre todo de día.
- **Criaturas** (células de turquesa a violeta): absorben plantas, huyen, nadan
  en grupo y se dividen.
- **Depredadores** (rojos, con picos): acechan, atacan a toda velocidad y
  absorben a su presa. Se cansan rápido, así que muchas presas escapan.

## Cómo funciona

- **Sentidos**: el olfato detecta en todas las direcciones, cerca y con poca
  precisión. La vista llega más lejos, pero solo hacia adelante, y de noche se acorta.
- **Hambre**: las hace buscar comida y apurarse. Su color palidece y titila.
- **Miedo**: al notar un depredador huyen y lanzan un destello blanco que avisa a
  las criaturas cercanas.
- **Ciclo de la vida**: mueren de hambre o de viejas y se deshacen en partículas
  que abonan el suelo. Ahí brotan plantas nuevas.
- **Evolución**: las hijas heredan los rasgos con mutaciones, y se nota. Las
  veloces son más alargadas, las de mejor olfato tienen cilios más largos y las de
  mejor vista, un núcleo más grande. El color distingue a las familias. Ser grande,
  veloz o de sentidos agudos gasta más energía.
- **Cuerpos**: la membrana es un anillo de resortes que se deforma al nadar y al
  chocar. Dentro circulan los organelos y los gránulos de energía. Las criaturas
  nadan con cilios y un flagelo; los depredadores estiran brazos hacia su presa.
- **Grupos**: las de la misma familia nadan juntas.
- **Día y noche**: un día dura 90 segundos.
- **Corrientes**: arrastran plantas, chispas, estelas y el polvo del fondo.
- **Sonido**: tonos suaves al comer, dividirse, cazar, avisar y morir.
- **Migración**: si quedan muy pocas criaturas o ningún depredador, llegan nuevos
  desde un borde.

## Controles

| Control | Acción |
| --- | --- |
| Clic en un ser vivo | Ver su vida, energía, hambre y sentidos |
| S | Mostrar los sentidos de todos |
| M | Activar o silenciar el sonido |
| Espacio | Pausa |
| R | Reiniciar |

Todos los valores están en `configuracion/ajustes.py`.
