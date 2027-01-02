# El panel web

[← Volver al README](../README.md)

**Verlo todo en el navegador:**
```
python main.py --panel
```
Abre <http://127.0.0.1:8000> y verás la cartera con su reparto en un anillo (los
colores de `/reparto`; si tienes un `/ideal`, va por dentro en un aro fino, y en
naranja las que se salen del margen, con lo que comprar y vender para volver, como `/rebalanceo`; al pasar o tocar una, se resalta y sale su % en el centro), al lado lo que gana o pierde cada una en barras, una gráfica de los últimos 7 días, que se dibuja sola al abrir (con botones para
verla de 24 h, 30 o 90 días (y de 1 año si tienes guardado más de 90 días: con `HISTORY_DAYS=366` y un `/rellenar`), y la línea pasa de un tramo a otro sin saltar, tus compras y ventas como puntos y una raya de puntitos con lo que metiste, para ver el hueco que te separa de ganar (si la línea va por encima sale en verde, y si va por debajo, en rojo), y en gris el tramo de antes saliendo del mismo punto, para ver si este va mejor; con ⬇ PNG te la bajas como imagen para mandarla, solo con el %), tus últimas compras y ventas con lo que se ha
movido el precio desde entonces y su nota, si le pusiste (con «Ver los…» se abren todos, con las recompensas, para filtrar por cripto, tipo, año o una palabra de la nota y ver cuánto suman; con ⬇ CSV te las bajas todas, y debajo lo que llevas este año en
comisiones, lo que te ha llegado en `/recompensa` y, si pagas en euros, lo que le tocaría a Hacienda de lo vendido), lo que vigilas y las alertas que tienes
puestas, ordenadas por lo poco que les falta y con una barra que se llena según se acercan (vacía si les falta un 20 % o más), con los últimos avisos que te ha
mandado debajo y lo que se ha movido desde entonces. Arriba del todo pasa una cinta con lo que vigilas, su precio, una rayita con sus últimas 24 h y cómo va en ellas; se para al pasar el ratón, y si tienes quitadas las animaciones, se queda quieta. Se actualiza sola cada minuto (el anillo del
punto verde marca lo que falta), y cada fila
cuyo precio ha cambiado se tiñe un momento de verde o de rojo, y las cifras ruedan hasta la nueva. En el móvil, al bajar,
el total se queda en una barra arriba, y abajo tienes otra para saltar a la gráfica, la cartera, lo que vigilas, las alertas o las fechas. En el calendario día a día, al tocar
un día ves lo que valía la cartera y cuánto se movió (y, en los que llevan un punto, lo que compraste o vendiste), y debajo
la racha de días seguidos en verde o en rojo, y lo que hizo cada mes.
Debajo de lo que tienes, un mosaico: cada una ocupa lo que pesa y el color es
cómo va en 24 h, más intenso cuanto más se mueve; al tocar una, se abre su detalle. Con el ratón
encima sale una ficha con su precio, su línea de 24 h, lo que tienes, lo que pesa y
lo que ganas.
Con «Lo que gano», arriba a la derecha, el color y la cifra pasan a lo que ganas o pierdes con cada una desde que compraste, y se acuerda.
Debajo, qué parte de la cartera ha sido cada cripto en el tramo de la gráfica,
en bandas apiladas, con cuánto ha ganado o perdido de peso cada una.
Debajo, qué ha movido la cartera en ese tramo, en escalones como `/contribucion`: de lo que valía a lo que vale, lo que ha puesto cada una.
Y lo que vigilas y lo que tienes (hasta 6) empezando en el mismo punto, como
`/comparar`, de la que mejor va a la que peor; al pasar por una, se resalta su línea, y al tocarla se quita y las demás se estiran para llenar el hueco.
Debajo del calendario, cómo son tus días: cuántos se ha movido la cartera cada
punto, en barras, con la de hoy marcada y si es un día tranquilo, normal o de los
movidos.
Debajo, lo lejos que ha estado la cartera de su récord en cada momento, con lo
más hondo marcado y cuánto hace del último récord.
Debajo, si se mueven juntas lo que tienes y lo que vigilas (hasta 8), en media
cuadrícula como `/correlacion todas`: naranja las que van juntas y azul las que
van al revés, con la media, qué quiere decir y la pareja más junta y la más por libre.
Debajo, cuándo suele estar más barata la primera que vigilas: un mapa de cada hora de cada día de la semana, como `/horas` pero sin juntar los días, con la hora de ahora recuadrada. Sale con tres semanas enteras guardadas.
Al lado, «Qué día va mejor», como `/diasemana`: lo que sube o baja de media cada día de la semana la primera que vigilas, en barras, con el de hoy marcado, y debajo si en fin de semana se mueve más o menos que entre semana, como `/finde`. Sale con unas cinco semanas seguidas guardadas.

Con unas cuantas compras apuntadas, «Tu historia»: una línea del tiempo con tu primera compra, la más grande, cuándo entró cada cripto, tu primera venta, tu primera recompensa, las compras redondas (la 10, la 25…) y el día que más ha valido la cartera, hasta hoy.
Encima, «Dentro de 30 días»: los últimos 30 días de la cartera y, desde hoy, un abanico con dónde puede estar dentro de un mes, como `/futuro` (2 de cada 3 veces y 9 de cada 10). Sale con dos semanas de días seguidos.
Con una semana de índices, «Miedo y codicia», como `/miedo 90d`: el índice de cada día de los últimos 90 sobre sus cinco zonas de color, de pánico a euforia, con la media y los días en miedo extremo. Lo pide a alternative.me como mucho una vez por hora.
Con una semana de fotos, «Bitcoin en el mercado»: la parte del mercado que ha sido bitcoin en los últimos 90 días, de la foto que guarda el bot una vez al día, con cuántos puntos ha ganado o perdido en 30 días y si el dinero se va a las altcoins, como `/dominancia`.
Con cartera, una tarjeta de riesgo con lo de `/sharpe` y `/riesgo` juntos: el Sharpe y el Sortino de 90 días comparados con bitcoin, lo que ganas contra lo que has llegado a caer, como `/calmar`, lo que se mueve al año, lo que pierdes en un día malo (el peor de cada 20, en % y en dinero) y lo que pesa la cripto que más tienes, con una barra. El Sharpe sale con un mes de días seguidos.
Con compras apuntadas con precio, «¿Le gana al banco?», como `/deposito`: lo que vale hoy contra haber tenido ese dinero en un depósito, con un deslizador para el interés (del 0,5 al 10 %, empieza en el 3 %) y a cuánto tendría que dar para empatar.
Si tienes algo más que bitcoin, «¿Le gana a bitcoin?», como `/vsbtc`: lo que vale hoy lo que compraste contra haber metido ese dinero en bitcoin los mismos días, en dos barras, y por cuánto gana la que gana.
Con compras de hace un par de meses o más, «¿Le gana a los precios?», como `/inflacion`: lo que vale hoy contra lo que haría falta para comprar lo mismo que con el dinero que metiste, y cuánto han subido los precios en España. El IPC se lo pide a Eurostat una vez al día.
En diciembre y en enero, «Tu 2026» debajo del total, como `/anual tarjeta`: el % del año, cada mes en una barra hacia arriba o hacia abajo, la que mejor fue, el mejor mes, cuántas compras y ventas y tu mejor compra. Con ▶ Verlo en historias lo ves a pantalla completa, paso a paso, como las historias del móvil: pasa solo, tocando a la derecha o a la izquierda vas adelante o atrás, dejando el dedo se para, y con el teclado, con las flechas y el espacio. Solo lleva porcentajes y cuentas, así que se puede enseñar. Si tienes pedido menos movimiento, no pasa solo.
Arrastrando por la gráfica de la cartera de un punto a otro ves lo que cambió entre los dos, en dinero y en %. Se queda puesto hasta que tocas la gráfica o pulsas Esc. Con Ctrl y la rueda (o pellizcando el trackpad o la pantalla) la acercas por donde tengas el ratón o los dedos, hasta ver unos ocho puntos, y las fechas de abajo dicen qué tramo ves; de lado la mueves, y con doble clic, ⤢ Entera o Esc vuelve a verse entera.
En «¿Y si…?» mueves los precios con deslizadores y ves lo que valdría la cartera, lo que ganarías y lo que le tocaría a Hacienda. Con «Si se mueve bitcoin», las demás le siguen según su beta de 90 días, como `/escenario`.
«Conversor», como `/convertir`: escribes lo que vale o la cantidad y sale lo otro al momento, con las que tienes y las que vigilas. Si se actualiza a medio escribir, no pierdes el cursor.
Si tienes un `/ideal`, «Tu próxima compra», como `/aportar`: con un deslizador dices cuánto vas a meter y te lo reparte hacia tu reparto sin vender nada, con lo que pesaría cada una después, la rayita de lo que quieres y cuánto haría falta para dejarlo clavado.
Debajo, «Cuánto se mueve cada una», como `/atr`: lo que se mueve en un día normal cada una que tienes, en % y en lo que es eso de lo tuyo, de la que más a la que menos, y si se mueve bastante más o menos que hace dos semanas.
Debajo, «Para dejar de perder», como `/equilibrio`: a qué precio sale sin perder cada cripto, con una barra de lo que le queda, y cuánto tendría que subir (o podría bajar) todo junto. Debajo de cada barra, a qué precio dobla y a cuál pierde la mitad, como `/doble` y `/mitad`.
Debajo, «Salir gratis», como `/gratis`: cuánto vender de cada una para recuperar lo que metiste (contando lo que ya sacaste vendiendo) y lo que te quedaría gratis, de la que antes lo consigue a la que más le falta.
Si has empezado una `/fantasma`, «Tu cartera fantasma»: lo que vale la de mentira, contra haberlo dejado todo en bitcoin el primer día, en barras, y cómo va cada una. Con los últimos precios guardados, sin consultar nada.
Con un mes de bitcoin guardado, «Lo que cuesta salirse», como `/mejoresdias`: lo que ha hecho en el último año aguantando, sin sus 5 mejores días y sin los 5 peores, en barras a un lado y otro del cero, con cuántos puntos cuesta perderse los mejores y cuáles fueron.
Y «Si vendieras hoy», como `/lotes` y `/sivendo`: lo que te queda de cada compra en una barra, verde o roja, empezando por la que saldría primero, y lo que ganarías vendiendo cada cripto entera, con lo que le tocaría a Hacienda si pagas en euros.
Si este año llevas ganancias vendiendo y algo de lo que tienes va en pérdidas, «Lo que puedes ahorrar en Hacienda», como `/compensar`: qué vender y cuánto antes del 1 de enero, lo que pierdes con cada una y lo que te ahorrarías. Solo en euros.
Con dos meses o más, «Lo que metes cada mes»: lo que compras en barras hacia arriba y lo que vendes hacia abajo, de los últimos 12 meses, con la media y cuántos meses has comprado.
Con dos movimientos o más de una cripto, «Lo que has ido juntando»: la cantidad que has tenido de cada una (hasta 6) desde el primero, en escalones, con lo que ha cambiado en 30 días. Sin el precio de por medio, así que solo sube si compras y solo baja si vendes.
Con compras apuntadas, «Qué tal compras», como `/timing` y `/sesgo`: si pagas menos que la media de los 15 días de alrededor (con los precios guardados, así que las compras más viejas no cuentan), dónde caen entre el día más barato y el más caro, y con qué humor del mercado compras. El índice de cada día lo pide a alternative.me como mucho una vez por hora.
Con dos compras o más, «Tus mejores y peores compras», como `/pelotazo`: las tres que más han subido y las tres que más han bajado, con lo que pagaste y lo que valdrían hoy, las hayas vendido o no.
Si has vendido algo, «Lo que vendiste», como `/arrepentido`: lo que te dieron por cada una contra lo que valdría hoy, en dos barras, en rojo si hoy te darían más y en verde si vendiste bien, con lo que tendrías de más o de menos todo junto. Con el último precio guardado, también de las que ya no tienes.
Con cinco ventas o más de las que se sabe lo que costaron, «Cuánto meter en cada compra», como `/kelly`: qué parte de tu dinero para cripto meter cada vez, cuántas ventas has acertado y lo que ganas y pierdes de media. Si con tus resultados no compensa, te dice que no metas nada.
Si apuntas con qué ánimo compras, «Tus emociones», como `/emociones`: con cada una, cuántas veces, lo que van hoy esas compras y lo que hicieron después las que vendiste, en barras a un lado y otro del cero.
Al final, «¿Cuándo llegas?», como `/plan`: pones a cuánto quieres llegar (abre con tu `/meta`), lo que metes cada mes y lo que crees que dará al año, y te dice cuándo llegas, con lo que pone cada parte.
Y «¿Cuánto te dura?», como `/retirar`: lo que sacas cada mes y lo que crees que dará al año, y te dice hasta cuándo te llega, con la curva de lo que te va quedando y cuánto podrías sacar para que durara más.
Las tarjetas se cambian de sitio arrastrando la rayita de arriba (o con ella enfocada y las flechas) y el panel se acuerda del orden; «orden de siempre», abajo, lo deshace.
Con 📺 (o la P) pasas al modo tele, para dejarlo en una pantalla: la cinta, el total y la gráfica en grande, a pantalla completa y sin que se apague. Se sigue actualizando solo y se sale con Esc o con el botón. En el iPhone no hay pantalla completa, y entrando por la wifi sin `https` el navegador no deja evitar que se apague.

Debajo del total, unos botones dejan ver solo las tarjetas de un tema: cartera, mercado, compras, Hacienda o cuentas. Se acuerda, y el que no tiene ninguna no sale; si buscas una tarjeta de otro tema o saltas a ella, vuelven a verse todas.
Cada tarjeta lleva un icono suyo en la cabecera, para encontrarla de un vistazo. Con 🧩 (o la E) eliges qué tarjetas salen: las que apagues no ocupan sitio y el panel se acuerda. Al buscar una cripto vuelven a verse mientras buscas. Ahí mismo, con ↔ haces una tarjeta más ancha o más estrecha (todas menos la gráfica; en el móvil no sale, que van todas a lo ancho).
Con 🗜️ (o la C) el panel va más junto: menos aire entre tarjetas y gráficas más bajas, sin esconder nada. Se acuerda, como el tema.
En un monitor grande (la ventana a 1.500 píxeles o más) hay tres columnas: las tarjetas anchas ocupan dos y las pequeñas se ponen al lado, así que alguna puede salir más arriba que en una pantalla normal. La mancha de color de la derecha del fondo se pone verde o roja según cómo va hoy la cartera, más fuerte cuanto más se mueve (a partir de un 0,3 %). La de abajo va con la hora: rosa al amanecer, naranja al atardecer, azul de noche y, de día, la del color que hayas elegido. Las horas de sol son las de España, más o menos, y cambian con la época del año. Si tienes pedido más contraste en el sistema, quita las manchas y el grano del fondo y marca más los bordes y los textos suaves, en claro y en oscuro. Con los colores forzados de Windows, las barras, el calendario y el mosaico guardan sus colores, que ahí el color es el dato.
Las tarjetas que quedan por debajo al abrir entran al bajar hasta ellas, al ritmo del dedo (si tienes pedido menos movimiento, no). En el móvil, los botones echan una onda desde donde los tocas. En Android, el móvil da un toque al coger, mover y soltar una tarjeta, al plegarla, con el confeti y cuando algo falla. Con el móvil tumbado, la gráfica se queda sola a pantalla completa. Del 20 de diciembre a Reyes nieva un poco (con «nieve», en el pie, la quitas y se acuerda; si tienes pedido menos movimiento, no sale). En Nochevieja y Año Nuevo, además, hay fuegos artificiales, que se quitan con el mismo botón. En Nochevieja, encima del pie, una cuenta atrás al segundo hasta las doce (con la hora del móvil), que al llegar te felicita el año. En el ordenador, el borde de cada tarjeta brilla donde pasas el ratón. Arriba del todo, una raya fina se llena según bajas, y al pasar de pantalla y media sale abajo a la derecha un botón para volver arriba (en el móvil, encima de la barra de abajo).
En las próximas fechas, ⬇ Calendario te baja un `.ics` para el calendario del móvil o del ordenador: la Renta, el halving, los cumpleaños de tus compras y las de `/recordar`, que se repiten cada semana. Si lo bajas otra vez, se cambian y no salen dobles.
Para usar otro puerto: `--panel 9000`. La minigráfica de cada cripto son sus últimas 24 h, rellena del color de cómo va y con un punto en el precio de ahora; en la cartera, una raya
punteada marca tu precio medio. Si has apuntado con `/herencia` dónde está cada una, debajo de la cartera sale cuánto hay en cada sitio (Ledger, Binance…) y qué parte está en exchanges. Lo que vigilas se puede ordenar como lo tienes puesto, por el cambio de 24 h, por el RSI o por el nombre, y el panel se acuerda. Con la ★ de cada una la fijas arriba, vaya como vaya el orden, y también se acuerda. Con cuatro o más, unos botones encima dejan ver solo las que suben, las que bajan o las que no tienes, con cuántas son; también se acuerda, y al buscar una cripto sale aunque el filtro la quite. Las alertas tienen los suyos: las que esperan que suba, las que esperan que baje y las paradas (en pausa o que ya han avisado). En el total, los céntimos van más pequeños y apagados, para leer de un vistazo lo que importa. Tocándolo (o con la `B`) pasa a bitcoin, y se acuerda. La cartera se puede ordenar por lo que
vale, por cómo va en 24 h o por lo que ganas, y las filas se deslizan a su
sitio nuevo. Junto al total,
lo que ha cambiado en 24 h, en dinero y en %, lo que has ganado con lo
que ya vendiste y lo que rinde al año, como `/rentabilidad`. Debajo del
total, lo lejos que está del récord de la cartera, con una barra, su peor caída (la de `/caida cartera`), y si tienes
una `/meta`, lo que te falta para llegar. Al batir el récord o llegar a la meta cae confeti, una vez. Si vuelves después de una hora o más, debajo del total sale lo que se ha movido lo que tenías desde tu última visita (con las cantidades de entonces: lo que compraste después no cuenta), y las dos que más se han movido llevan su marca en la fila. Si tienes precios de hace un año (con `HISTORY_DAYS=366`), «Tal día como hoy»: lo que valía entonces lo que tenías y cuánto ha cambiado, con lo que has metido o sacado desde entonces. Y la parte
del mercado que es bitcoin, de la foto que guarda el bot una vez al día. Al pulsar una cripto de la cartera
se abre su gráfica del tramo con tu precio medio (en escalones, si alguna compra lo ha movido en ese tramo), tus compras y ventas como puntos (al tocar uno, dice cuál es), tus alertas y tus `/stop` como rayas (y, más flojita, la del stop que sugiere `/atr`, a dos veces lo que se mueve al día), el soporte y la resistencia más cercanos de `/soporte` y el pivote del día de `/pivotes`, en puntitos a la derecha; debajo, lo negociado en el tramo en barras, en naranja donde pasa del doble de lo normal, y el RSI de 14 días de cada uno de los últimos 30, con la sobrecompra y la sobreventa marcadas, el máximo, el mínimo, lo que
metiste y los días que llevas sin vender. Encima de la línea, sus medias de 7 (azul) y 30 días (ámbar), con lo que valen debajo; si una queda muy lejos del precio no se dibuja, para no aplastar la gráfica. Debajo, un botón para verla en velas, como `/historico ... velas`, y otro para quitar las medias; se acuerda para todas. Al lado, ⬇ PNG la baja como imagen tal y como la ves, con el precio y lo que ha hecho, pero sin tu precio medio, tus alertas ni el stop. Tocando la gráfica a una altura se copia la alerta de ese precio (`/alerta bitcoin 65000`), para pegársela al bot; con el ratón, una raya dice a cuánto estás. Con ‹ y ›, encima de la gráfica, pasas a la anterior o a la siguiente de la lista sin cerrarla a mano. En lo que vigilas sale el RSI de 14 días de cada una, en naranja si
está en sobrecompra y en morado si está en sobreventa. Delante, la luz de `/semaforo` (con lo guardado y el miedo de hoy, sin el funding); al pasar por ella, qué ha votado. Al lado, el color de `/impulso` (verde, rojo o azul), con los días que lleva así al pasar por él, y la flecha de `/supertrend` (↗ al alza, ↘ a la baja), que al pasar dice a qué precio se daría la vuelta. Si `/lateral` dice que va de lado o con tendencia, también sale (con tendencia, en verde o en rojo según hacia dónde va); en medio de las dos, no. Si lleva tres días o más subiendo o bajando, su racha va al lado. También lo lejos que está de lo más alto de los últimos 90 días guardados (en verde si está en máximos); al pasar por ella, a cuánto y qué día fue. Si en 24 h se ha negociado el doble o más de lo normal (la mediana de 30 días, como el aviso de volumen, que espera al triple), sale en naranja cuántas veces; al pasar por ella, cuánto ha sido. Si el `/macd` ha cruzado su señal hoy, ayer o anteayer, sale cuándo, en verde si coge empuje y en rojo si lo pierde. Si `/divergencia` ve una (un máximo más alto con menos RSI, o un mínimo más bajo con más), sale en rojo si es bajista y en verde si es alcista; al pasar por ella, qué picos son y cómo iba el RSI. Si la vela de ayer dibujó un patrón de `/patron` (martillo, envolvente, doji…), sale su nombre, en verde si apunta a subida, en rojo si apunta a bajada y en gris el doji; al pasar por él, qué quiere decir. Si lleva una semana de las más tranquilas de los últimos 90 días, como `/tormenta`, sale «muy quieta»; al pasar por ella, cuánto se ha movido y cuánto es lo normal. Si el precio se ha salido de las bandas de `/bollinger`, sale en naranja si está por encima y en morado si está por debajo; al pasar por ella, dónde está la banda. Si a la cuenta de `/td` le faltan dos o menos para el nueve, también sale (con el nueve hecho, en verde si es a la baja, posible suelo, y en rojo si es al alza). Debajo del precio, una barrita con lo más bajo y lo más alto de las 24 h y un punto donde está ahora; al pasar por ella, entre qué precios se ha movido. Al pulsar una se abre su gráfica debajo, igual que las de la cartera, aunque no la tengas. Debajo de cada una, a qué precio
saltará el siguiente aviso, por arriba y por abajo. La que más sube en 24 h y la
que más baja llevan su marca. Si tienes un `/limite`, lo comprado
este mes sale con una barra que se pone naranja al acercarte y roja al pasarte. Abajo, las próximas
fechas: los resúmenes que te tocan, la Renta, el halving, tus compras de
`/recordar` y las compras que cumplen años en los próximos dos meses. El halving lleva una barra con lo que va de su ciclo, como `/halving`; si no cabe en la lista, sale al pie. Si tienes `/tesis` esperando, cada una sale con tu frase, cuánto se ha movido el precio desde que la apuntaste y una barra con lo que le queda, y al lado cuántas has acertado. Si tienes una `/prediccion`, lo que dijiste, a cuánto está ahora, lo que le falta y si de momento va hacia donde dijiste, con cómo quedó la última y tu marcador. En el pie, los días que llevas invirtiendo desde
tu primera compra.

![El panel con una cartera de ejemplo](panel.jpg)

*Las cifras son inventadas. Con 👁 o la tecla `O` se tapan las cantidades, y con
📋 copias un resumen para mandarlo por WhatsApp (en el móvil se abre la hoja de compartir). Tocando el precio de una cripto, o los de su detalle (el máximo, el soporte, el stop…), se copia sin el símbolo ni los puntos, `71263,86`, para pegarlo en el exchange o en una `/alerta`. Con 🌗 o la tecla `T` pasas a
claro, a oscuro o al del sistema, y se acuerda la próxima vez. Con 🔍 o la tecla `/` buscas una cripto en la
cartera, en lo que vigilas y en las alertas, o una tarjeta: escribes «riesgo» (o el comando, `/lotes`) y con Intro o tocándola vas a ella, aunque la tuvieras plegada o quitada. Ahí mismo se hace casi todo lo de los botones: escribe «oscuro», «tapar», «imprimir», «azul» o «tele» y pulsa Intro. Con las bolitas del pie cambias el color del panel: morado, azul, turquesa, rosa o grafito, cada uno con su claro y su oscuro, y el nuevo se abre en un círculo desde la bolita, como el tema. La barra para bajar y el texto que seleccionas van del mismo color. Con el teclado, el primer Tab da «Saltar a las tarjetas», para no pasar por todos los botones de arriba. Con las teclas del 1 al 4 cambias la gráfica a 24 h, 7, 30 o 90 días (con el 5, al año, si lo hay), y con J y K vas a la tarjeta siguiente o a la anterior, que brilla un momento. Con `?` ves todos
los atajos. Con la tecla `D` o desde el pie, colores para daltónicos: azul y naranja en vez de verde y rojo. Con «letra más grande», en el pie, crece toda la letra un 20 %, y se acuerda. Tocando el título de una tarjeta se pliega. Con la tecla `A` o con «plegar todas», en el pie, se pliegan todas de una vez, y otra vez las despliega. Con «taparse solo», en el pie, las cifras se tapan si pasas cinco minutos sin tocar nada, y no vuelven hasta que le des a 👁; en el modo tele no cuenta. Con «llevar tus ajustes», en el pie, te da un código con el orden, los colores, las tarjetas quitadas y lo demás que has cambiado, para pegarlo en el móvil o en otro ordenador y que se vea igual (no lleva nada de tu cartera ni la clave). Con «imprimir o guardar en PDF», también en el pie (o con Ctrl+P), sale en papel tal como lo tienes puesto: siempre en claro, sin botones, con la fecha de los precios y, si tienes el dinero tapado con 👁, tapado. Lo que se explica al pasar el ratón (el semáforo, el supertrend, los puntos de las gráficas…) sale en una burbuja que va con el tema, y en el móvil, tocándolo. El tramo de la
gráfica, el orden de la cartera, los colores y las plegadas también se recuerdan: la app del móvil abre como la dejaste.*

Solo lee lo que el bot ya ha guardado, así que no gasta consultas a CoinGecko y
puede estar abierto a la vez que `--loop`. Si el bot lleva un rato sin guardar
precios, el panel te lo dice arriba, y si aún no has apuntado nada, la tarjeta de la cartera te dice cómo empezar. Solo se abre desde el mismo ordenador:
enseña tu cartera y no pide contraseña.

**En el móvil, con un widget:** pon en el `.env` una `PANEL_CLAVE` de al menos
16 caracteres y arranca el panel abierto a tu red de casa:
```
python main.py --panel --red
```
Te dice la dirección (algo como `http://192.168.1.20:8000`). Sin `?clave=` y tu
clave al final, contesta que no y te dice cómo abrirlo. En `/api.json?clave=...` están los datos en
JSON. Para el widget del iPhone, instala [Scriptable](https://scriptable.app),
pega `widgets/scriptable.js`, cambia la `URL` del principio y añade un widget
de Scriptable a la pantalla de inicio o a la de bloqueo. En el mediano sale además
cómo van hoy las cuatro que más pesan, y en el grande, la línea de los últimos 7 días
y las cinco que más pesan con lo que valen. En la de bloqueo solo sale el %, que la ve
cualquiera que coja el móvil; para ver también lo que vale, pon
`TOTAL_EN_BLOQUEO` en `true`. Solo llega con el móvil en la misma wifi.

**Como una app:** abre el panel en el móvil (con su `?clave=`) y, en Safari,
Compartir → «Añadir a pantalla de inicio»; en Chrome, menú → «Añadir a
pantalla de inicio». Queda con su icono y se abre a pantalla completa, sin la
barra del navegador. Para actualizarla, tira hacia abajo desde arriba del todo. En Android, dejando pulsado el icono salen atajos a la cartera, las alertas y las próximas fechas (si ya la tenías instalada, pueden tardar un día o dos en salir).
El icono lleva un número con las alertas a las que les falta un 2 % o menos. Solo por
`https`, y se pone al día con la app abierta: cerrada, se queda el de la última vez. En
el iPhone hay que darle antes a 🔔 y dejar que avise.
Si el panel está apagado, abre lo último que viste con un aviso de «Sin conexión»
y la hora de esos precios. Para eso guarda en el móvil una copia de la página, y
solo va por `https` (el túnel de abajo) o en el mismo ordenador: por la wifi de
casa con `http`, el navegador no lo deja.

**Dentro de Telegram:** `/panel` manda un botón que abre el panel sin salir del
chat. Telegram solo abre direcciones `https` públicas, así que hay que sacar el
panel a internet, por ejemplo con un túnel de Cloudflare:
```
python main.py --panel
cloudflared tunnel --url http://127.0.0.1:8000
```
Pon la dirección que te dé en el `.env` como `PANEL_URL` y reinicia el bot y el
panel. Telegram firma quién abre el botón con el token del bot: si no es la
cuenta de `TELEGRAM_CHAT_ID`, no entra. Con `PANEL_URL` puesta, `/` y
`/api.json` piden `?clave=` aunque lleguen por el túnel.

El panel solo carga cosas suyas, ninguna otra web lo puede meter en un marco (menos Telegram, en su botón) y, al pulsar un enlace, la web de destino no ve la dirección de la que vienes, que lleva la clave. La página viaja comprimida, que con el móvil fuera de casa se nota.

Con eso puesto, `/enlace` te da una dirección para enseñar tu cartera: cómo te
va en %, el reparto y la gráfica de la semana sin cifras. Va firmada con el
token del bot y deja de valer a las 24 h; si cambias el token, caducan todas. Al pegarlo en WhatsApp o Telegram sale con su vista previa: cómo te va en % y la imagen de `/tarjeta` de la semana, sin dinero.
