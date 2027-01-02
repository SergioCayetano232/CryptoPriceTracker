# Comandos y uso

[← Volver al README](../README.md)

El bot entiende más de 200 comandos. No hace falta aprendérselos: con
`/ayuda` te los enseña por temas y `/ayuda alerta` te da ejemplos de uno.

**Mirar los precios una vez:**
```
python main.py
```

**Dejarlo vigilando:**
```
python main.py --loop
```
Se queda mirando los precios cada cinco minutos y medio. Para pararlo, `Ctrl+C`.

La primera vez que lo lanzas no te avisa de nada, solo apunta los precios.
Necesita saber dónde estaban antes para saber si han cruzado algo.

Al arrancar te manda un 🟢 *Encendido* con lo que vigila, cuántas alertas tienes
puestas y, si llevaba un rato parado, desde cuándo. Así sabes si el servidor se
ha reiniciado.

Si pasa media hora sin poder consultar los precios, te avisa por Telegram, y
otra vez cuando vuelve a funcionar. Si se para por errores, también te lo dice.
Y si una cripto de `WATCHLIST` no existe en CoinGecko (un `bitcion`), te avisa
una vez al arrancar para que no te quedes esperando un aviso que nunca llegará.

**Manejarlo desde Telegram:**

Mientras está en modo `--loop` puedes escribirle al bot desde el móvil:

| Comando | Qué hace |
|---|---|
| `/status` | Cómo van tus criptos ahora |
| `/hoy` | Cómo van desde las 00:00 en vez de en las últimas 24 h, con el máximo y el mínimo de hoy (`/hoy btc eth`, solo esas). Sale de lo guardado y no gasta consultas |
| `/resumen` | El resumen del día cuando lo pidas, con el índice de miedo y codicia y las compras que cumplen años hoy. No quita el de la hora de siempre |
| `/resumen sin miedo` | Quita esa parte del resumen, del que pides y del de cada mañana: `cartera`, `alertas`, `miedo` o `cumpleaños` (varias a la vez, `sin miedo y alertas`). `/resumen con miedo` la devuelve, `/resumen con todo` las devuelve todas y `/resumen partes` te deja elegirlas con botones |
| `/horario 8:30` | Cambia la hora del resumen del día (y del de los domingos). `/horario no` lo quita; a secas, te dice cuál tienes |
| `/dormir 23-8` | Las horas en que los avisos llegan sin sonar, lo mismo que `HORAS_TRANQUILAS` pero desde Telegram, y manda sobre el `.env`. Vale `/dormir 23:30 7:00` o `/dormir de 0 a 7`. `/dormir no` hace que suenen siempre; a secas, te dice cuáles tienes. También `/tranquilas` |
| `/dormir findes 0-11` | Otro horario para sábados y domingos. Cuenta el día en que te levantas: la noche del viernes ya es de finde y la del domingo no. `/dormir findes no`, que suenen siempre esos días; `/dormir findes igual`, como los demás |
| `/avisos` | Los avisos que se ponen en el `.env` (movimientos bruscos, máximos y mínimos, RSI, cruz dorada, volumen, calma, caída de la cartera, concentración y modelo 721), con un botón para encender o apagar cada uno al momento, sin reiniciar. También `/avisos rsi si` o `/avisos rsi no`. Si en el `.env` no hay cifra, va con un 8 % en una hora, 30 días, un 20 % y un 70 %. Lo que pongas aquí manda sobre el `.env` |
| `/imagenes oscuro` | Las gráficas que te manda el bot (`/historico`, `/cartera`, `/reparto`, `/comparar`, `/calendario`…) con el fondo oscuro, que de noche las blancas deslumbran. `/imagenes claro`, como siempre; a secas, te deja elegir con botones |
| `/envivo` | Un mensaje fijado arriba del chat con tus precios y tu cartera, que el bot va editando en cada consulta en vez de mandarte otro. No suena ni gasta consultas. `/envivo no` lo quita; si lo borras tú, deja de actualizarlo solo |
| `/precio solana` | Lo que vale una cripto ahora y cómo va en la última hora, en 24 h, en 7 y en 30 días, aunque no la vigiles, entre qué precios se ha movido en 24 h, lo que vale en sats, cuánto se ha emitido ya de su máximo (si tiene), su máximo histórico con lo que le falta para volver, su puesto por capitalización y cuánto se ha negociado en 24 h (y qué parte es de lo que vale). Debajo, unas barritas `▁▃▅▇` con la forma de las últimas 24 h, si tiene precios guardados. Si la tienes en la cartera, también lo que vale lo tuyo |
| `/precio btc eth sol` | Lo mismo de varias a la vez, una por línea (hasta 10) |
| `/precio` | Sin decir cuál, todas las que vigilas |
| `/precio btc usd` | En otra moneda solo esa vez (`eur`, `usd` o `gbp`; también `$` o `dólares`). Vale con varias y con `/precio usd` a secas. No sale lo tuyo de la cartera, que va en la moneda del `.env` |
| `btc` o `btc eth` | Sin barra, lo mismo que `/precio`. Solo con las conocidas, para que un "hola" no se lo tome como una cripto |
| `@tubot btc` | En cualquier chat, no solo en el del bot: te salen encima del teclado el precio y cómo va en 24 h, y al tocarlo se lo mandas a quien sea. A secas, las que vigilas. También cambia dinero y criptos como `/convertir`: `@tubot 50€ btc`, `@tubot 0.05 btc` o `@tubot 1 eth btc`. Hay que activarlo antes con `/setinline` en @BotFather. Sale de lo guardado y no gasta consultas, así que solo vale con las que vigilas. Solo te contesta a ti y a tus invitados (cada uno, con lo suyo), y a ti solo si `TELEGRAM_CHAT_ID` es tu chat (no un grupo) |
| `avísame si btc baja de 60000` | Algunas frases también las entiende sin barra: «avísame cuando eth suba un 10%» es `/alerta eth +10%`, «avísame si btc baja de 60000 y el miedo está por debajo de 20» es `/alerta btc 60000 si miedo<20`, «avísame siempre que btc llegue a 70000» (o «cada vez que») es `/alerta btc 70000 siempre`, «cuánto vale sol» es `/precio sol`, «cómo va mi cartera» es `/cartera`, «cállate 2 horas» es `/mute 2h` y «qué sabes hacer» es `/ayuda`. Nunca apunta compras ni ventas así: si lo entendiera mal, te descuadraría la cartera |
| `/ath bitcoin` | Su máximo histórico, cuándo fue y cuánto le falta para volver, y debajo su mínimo histórico y cuánto ha subido desde ahí (vale `/ath btc eth`, solo con el máximo, y a secas, las que vigilas) |
| `/ath bitcoin avisa` | Te escribe cuando marque un nuevo máximo histórico. En plena subida los hay cada rato, así que avisa uno al día como mucho. Solo consulta CoinGecko cuando el precio pasa el máximo que ya sabe. Vale con las que vigilas o tienes; `/ath avisa` enseña las que has puesto y `/ath bitcoin avisa no` la quita |
| `/cartera` | Tu cartera: cuánto vale, cuánto ganas o pierdes, el total en sats y la gráfica de 7 días |
| `/cartera 30d` | Lo mismo, con la gráfica del tramo que digas |
| `/cartera 01/11` | Qué tenías ese día y cuánto valía, contra lo de hoy: lo que has metido o sacado desde entonces y lo que se ha movido solo. Vale `ayer` y con año (`01/11/2025`). Sale de tus `/compra` y `/venta` y de los precios guardados, así que llega hasta donde llegue `HISTORY_DAYS`. Lo que está en el `.env` no lleva fecha y cuenta como que ya lo tenías |
| `/cartera usd` | Lo que vale en otra moneda (`eur`, `usd` o `gbp`). Sin lo que ganas ni gráfica, que lo que te costó va en la moneda del `.env` |
| `/reparto` | Qué parte de tu cartera es cada cripto, con un anillo como el del panel y el total en medio. Si tienes más de 6, las pequeñas van juntas en "Otras" |
| `/tarjeta` | Una imagen cuadrada para reenviar o subir a redes: lo que gana o pierde tu cartera sobre lo que metiste, cómo ha ido en los últimos 30 días (`/tarjeta 90d` para otro tramo) y el reparto. Solo lleva porcentajes, ni una cifra en dinero. También `/compartir` |
| `/rebalanceo btc 60 eth 40` | Qué comprar y qué vender, en dinero y en cantidad, para dejar tu cartera con ese reparto. Lo que tienes y no nombras, a venderlo entero. A secas, a partes iguales entre lo que tienes. Al precio de ahora y sin comisiones. También `/rebalancear` |
| `/ideal btc 60 eth 40` | Guarda el reparto que quieres y te avisa una vez cuando alguna cripto se aleje 5 puntos de lo suyo (con `margen 10` al final, a los que digas), con el `/rebalanceo` para volver listo para copiar. No repite hasta que lo arregles al menos a medias. A secas, cómo vas contra tu reparto, sin gastar consultas; `/ideal no` lo quita |
| `/aportar 200` | Cómo repartir lo que vas a meter para acercarte a tu `/ideal` sin vender nada, y así sin pasar por Hacienda: primero la que más lejos está de lo suyo. Te dice lo que pesaría cada una después y cuánto haría falta meter para dejarlo clavado. Lo que saldría a menos de un 2 % de la compra lo junta con las demás. También `/aportar 200 btc 60 eth 40`, con otro reparto. No apunta nada |
| `/riesgo` | Cuánto pesa tu cripto más grande y lo que caería la cartera si esa cae un 20%, a cuántas criptos a partes iguales equivale tu reparto, cuánto se mueve la cartera al día en los últimos 30 días (en % y en dinero), su peor día, si se mueve más o menos que bitcoin, y un nivel: bajo, medio o alto. Con 40 días guardados o más, también lo que pierdes en un día malo: el peor de cada 20 de los últimos 90, en % y en dinero, y lo que es de media cuando toca |
| `/contribucion 30d` | Qué cripto explica lo que ha ganado o perdido tu cartera en el tramo: lo que ha puesto cada una en dinero y en puntos (los de todas suman el % de la cartera), de la que más suma a la que más resta, y qué parte pone la que más tira. Sin tramo, 30 días. Con lo que tienes hoy, como `/cartera 30d`, y no gasta consultas |
| `/sin sol 30d` | Cómo le habría ido a tu cartera en ese tramo sin esa cripto: el % con ella y sin ella, los puntos que suma o resta tenerla, si te la mueve más o menos y cómo irías desde que compraste. A secas, quitando cada una de las que tienes, de la que más resta a la que más suma. Con lo que tienes hoy y sin contar que ese dinero lo habrías metido en otra. Sin tramo, 30 días. No gasta consultas |
| `/escenario -30%` | Lo que haría tu cartera si bitcoin cae (o sube) ese %: cada cripto se mueve según su beta de 90 días contra bitcoin (`/beta`), las estables se quedan quietas y las que no tienen días bastantes cuentan como bitcoin. Te dice cuánto valdría, cuánto perderías y cuánto pone cada una, de la que más a la que menos. No gasta más consultas que `/riesgo` |
| `/sharpe 90d` | Cuánto gana tu cartera para lo que se mueve: lo que ha ganado en esos días, lo que se mueve al año, con una nota (de 1 para arriba está bien) y comparado con bitcoin. Debajo, el Sortino, que solo cuenta como susto lo que baja: si sale muy por encima del Sharpe, buena parte de lo que se mueve es para arriba, y si sale casi igual, las caídas pesan más. Con lo que tienes hoy y sin restar lo que daría un depósito. Sin tramo, 90 días; de 30 a 365. Necesita 31 días seguidos guardados |
| `/calmar 90d` | Cuánto gana tu cartera por cada punto de su peor caída, con una nota: por encima de 1, has ganado más de lo que has llegado a caer. Dice lo que ha ganado, su peor caída con las fechas y lo mismo de bitcoin para comparar. El de los libros pasa la ganancia a un año; aquí va tal cual. Con lo que tienes hoy. Sin tramo, 90 días; de 30 a 365. Necesita 30 días guardados |
| `/omega 90d` | Cuánto gana tu cartera en los días buenos por cada euro que pierde en los malos, con una nota: por encima de 1 has ganado y por debajo, has perdido. Dice cuántos días de cada clase y lo que suman, y lo compara con bitcoin en los mismos días. Con lo que tienes hoy y el valor al final de cada día. Sin tramo, 90 días; de 30 a 365. Necesita 31 días seguidos guardados y no gasta consultas |
| `/alfa 90d` | Lo que ha hecho tu cartera aparte de lo que le tocaba por seguir a bitcoin: si se mueve el doble que él, subir el doble no tiene mérito. Dice lo que has ganado, lo de bitcoin, lo que te tocaba según tu beta y los puntos de más o de menos. `/vsbtc` compara el dinero; esto, si has elegido bien. Con lo que tienes hoy. Sin tramo, 90 días; de 30 a 365. Necesita 30 días guardados y algo más que bitcoin, y no gasta consultas. También `/alpha` |
| `/futuro 30d` | Entre qué cifras puede estar tu cartera dentro de esos días: dónde cae 2 de cada 3 veces y dónde 9 de cada 10, según cuánto se ha movido en los últimos 90 días con lo que tienes hoy. No es una predicción: no dice si sube o baja, solo cuánto suele moverse. Sin tramo, 30 días; hasta 365. Necesita 15 días seguidos guardados. También `/proyeccion` |
| `/semana` | El resumen de tu semana sin esperar al domingo. No gasta consultas |
| `/semana bitcoin` | La semana de una sola: lo mismo que `/historico bitcoin 7d` |
| `/panel` | Un botón que abre el panel web dentro de Telegram, solo para ti. Necesita `PANEL_URL` en el `.env` (ver [el panel](panel.md)) |
| `/enlace` | Un enlace para enseñar tu cartera a quien quieras: solo porcentajes, sin cantidades ni dinero, y caduca en 24 h. Necesita `PANEL_URL` y el panel en marcha |
| `/resumenia` | Tu semana contada en cuatro frases por Claude: cuánto ha cambiado, qué cripto la ha movido más y algo que llame la atención del reparto. Necesita `ANTHROPIC_API_KEY` en el `.env` (cada resumen cuesta céntimos). Solo le manda a Claude el valor de tu cartera, los cambios de la semana y el peso de cada cripto |
| `/mes` | Cómo va tu cartera desde el día 1 del mes, con gráfica, no en los últimos 30 días como `/cartera 30d`. No gasta consultas. También `/mensual` |
| `/anual` | Lo mismo desde el 1 de enero, para compararlo con la bolsa. Con `HISTORY_DAYS=90`, que es lo que viene, a partir de abril no tiene el año entero y te lo dice: pon `366`. También `/año` y `/ytd` |
| `/anual 2025` | Tu resumen de ese año: la cartera, la mejor y la peor cripto, el mejor y el peor mes, compras, ventas, lo ganado vendiendo y tu mejor y peor compra. Te llega solo el 1 de enero si tienes resumen diario, con un botón para pedirlo en imagen |
| `/anual 2025 tarjeta` | Tu año en una imagen cuadrada para enseñar, solo con porcentajes: el % de la cartera, los 12 meses en verde y rojo, la que mejor fue, el mejor mes, cuántas compras y ventas y tu mejor compra. Si solo hay precios desde mitad de año, lo pone. `/anual tarjeta` a secas, la del año en curso |
| `/compra bitcoin 0.01 600` | Apunta en la cartera que has comprado 0,01 por 600 €. En la primera del mes, si llevas tres meses seguidos comprando o más, te dice cuántos |
| `/compra bitcoin 0.01 @60000` | Lo mismo, con el precio de cada una en vez del total |
| `/compra bitcoin 0.01 600 com 1.5` | Con la comisión al final, en dinero o en % (`com 0.1%`). En la compra se suma a lo que te costó; en `/venta ... com 1`, se resta de lo que te dieron. Así `/ganancias` e `/impuestos` salen con lo que pagaste de verdad |
| `/compra bitcoin 0.01 600 por el halving` | Con una nota al final de por qué compras (o vendes). Sale en `/movimientos` y en `/compras`, junto a cómo ha salido |
| `/compra bitcoin 0.01 600 el 01/12` | Para apuntar tarde una compra: va con esa fecha, y con ella salen bien `/impuestos`, `/rentabilidad` y compañía. Vale `ayer` y con año (`01/12/2025`), también en `/venta`, y la nota va detrás. Sin el importe, usa el precio guardado de ese día, o el de CoinGecko si no lo tiene. Si ya tenías otras apuntadas después, rehace sus cuentas |
| ⚠️ Si la mandas dos veces | Si apuntas una `/compra`, `/venta` o `/recompensa` con la misma cripto y la misma cantidad que otra de hace menos de diez minutos (o con la misma fecha), la apunta igual pero te avisa, con el Deshacer debajo |
| `/limite 300` | Lo que te permites comprar al mes. Al apuntar una `/compra`, si pasas del 80 % te dice lo que te queda, y si te pasas, por cuánto. A secas, lo que llevas este mes con una barra; `/limite no` lo quita. Las recompensas no cuentan. Se guarda en la base de datos, no en el `.env`. También `/presupuesto` |
| `/venta bitcoin 0.005 350` | Apunta una venta y lo que te dieron (`/venta bitcoin todo` la saca de la cartera) |
| `/ganancias` | Lo que has ganado o perdido de verdad con lo que ya vendiste |
| `/ventas` | Cuánto aguantas lo que vendes: cuántas ventas fueron ganando y cuántas perdiendo, con el % y los días que llevaba guardado lo que vendiste (lo típico, la mediana), la mejor, la peor y las últimas. Con 3 de cada te dice si sueltas antes las que ganan que las que pierden. Va con FIFO, como Hacienda, así que puede no cuadrar con `/ganancias`, que va al precio medio. Con `/ventas btc`, solo las de esa. Sale de lo guardado y no gasta consultas. También `/vendidas` |
| `/poranos` | Una ficha por año con lo que metiste comprando, lo que sacaste y lo que ganaste vendiendo, y lo que te llegó en recompensas, con el total debajo. La ganancia va al precio medio, como `/ganancias`; la de Hacienda, que va por FIFO, está en `/impuestos`. Solo lo apuntado por Telegram con importe. No gasta consultas. También `/poraños` |
| `/kelly` | Con tus ventas, qué parte de tu dinero para cripto meter en cada compra según la cuenta de Kelly: cuántas aciertas, lo que ganas y pierdes de media, la cifra entera y la mitad, que es la que se usa. Necesita 5 ventas con lo que costaron |
| `/arrepentido` | Lo que valdría hoy lo que vendiste contra lo que te dieron, cripto a cripto, para saber si hiciste bien en vender. Gasta una consulta |
| `/impuestos` | Lo que le tocaría a Hacienda de lo que ganaste vendiendo este año, tramo a tramo (19, 21, 23, 27 y 30 %). `/impuestos 2025`, el año que digas. Resta lo que perdiste en los cuatro años de antes y no hayas gastado ya, empezando por lo más viejo. Va con FIFO, como Hacienda: lo primero que compraste es lo primero que vendes (lo del `PORTFOLIO` del `.env` cuenta como lo más viejo). Por eso puede no coincidir con `/ganancias`, que va con precio medio. Es orientativo |
| `/impuestos 2025 csv` | Te manda un CSV con cada venta de ese año: fecha, cripto, cantidad, valor de transmisión (lo que te dieron, sin la comisión), valor de adquisición (lo que costó, con FIFO y las comisiones de compra) y la ganancia, con el total al final. Es lo que pide la Renta en las ganancias por transmisión de monedas virtuales. Sin año, el de este. Las ventas sin precio van sin cifras y fuera del total |
| `/informe 2025` | El año fiscal en un PDF para guardar o darle al gestor: cuántas ventas, valor de transmisión y de adquisición, la ganancia, lo que le tocaría a Hacienda tramo a tramo, las recompensas y las comisiones, una gráfica de lo ganado cada mes y otra por cripto, y detrás la tabla con cada venta. Con FIFO. A secas, el de este año. Es orientativo |
| `/comisiones` | Lo que llevas pagado en comisiones, en dinero y en % de lo que moviste, por año y por cripto. `/comisiones 2025`, solo ese año. Cuentan las que pones con `com` en `/compra` y `/venta`; las apuntadas antes de esta versión no guardaban la comisión aparte y no salen. También `/fees` |
| `/sivendo btc 0.5` | Lo que te darían, lo que le sacarías y lo que le tocaría a Hacienda, contando lo que ya llevas ganado este año. No apunta nada. También `/sivendo btc todo` y `/sivendo btc 0.5 @80000`, a ese precio |
| `/neto 1000 btc` | Al revés que `/sivendo`: cuánto vender para que te queden 1.000 € limpios, contando lo que le tocaría a Hacienda (con FIFO, por tramos y con lo que ya llevas ganado o perdido este año), y cuánto apartar para la Renta. Si no llega, lo que te quedaría vendiéndolo todo. También `/neto 1000 btc @80000`, a ese precio; sin decir cuál, si solo tienes una. No apunta nada. También `/limpio` |
| `/lotes btc` | Lo que te queda de cada compra según FIFO, el que saldría primero al vender arriba: la fecha, la cantidad, a cuánto te salió y lo que gana o pierde hoy. Lo del `PORTFOLIO` del `.env` va primero y sin fecha. A secas, los de todo lo que tienes. Para saber qué le declararías a Hacienda antes de vender |
| `/permuta btc eth 0.01` | Lo que le tocaría a Hacienda si cambias una cripto por otra: en España cuenta como venderla, aunque no veas un euro. Te dice cuánta te darían de la otra, lo que le sacarías y a qué precio contará la nueva cuando la vendas. No apunta nada. También `/permuta btc eth todo` y con `com 0.1%` al final, la comisión. También `/swap` |
| `/compensar` | Si llevas ganancia este año, qué vender de lo que va en pérdidas y cuánto, para bajar lo que le toca a Hacienda y cuánto te ahorrarías. Va con FIFO: si para llegar a lo que pierde hay que vender antes lo que gana, lo cuenta. No apunta nada y tiene que hacerse antes del 1 de enero. Es orientativo y sin comisiones. Si tienes resumen diario, te llega solo en diciembre cuando hay algo que ahorrar. También `/perdidas` |
| `/modelo721` | Si te toca presentar el modelo 721, el de las criptos en exchanges de fuera de España: pasa si a 31 de diciembre valen más de 50.000 €. Del 1 de enero al 31 de marzo te dice lo que valía tu cartera ese día y cuánto te queda de plazo; el resto del año, cuánto le falta para el límite. No sabe dónde tienes cada cripto, así que mira la cartera entera. Con `AVISO_721=si` te avisa una vez al año al pasar de 50.000 €. También `/721` |
| `/primera` | Tu primera compra, cuánto hace, cuánto ha cambiado el precio desde entonces y lo que vale hoy lo que compraste (`/primera btc`, la primera de esa). Solo las apuntadas con `/compra` |
| `/pelotazo` | Tu mejor compra y la peor: lo que pagaste, cuándo, lo que valen hoy y cuánto han subido o bajado. Gasta una consulta |
| `/apodo` | Un mote según cómo llevas la cartera: 🧻 Manos de papel si vendes más de lo que compras, 💎 Manos de diamante si llevas un año sin vender, 🟠 Maximalista si solo tienes bitcoin, 🏔️ Comprador de picos si vas por debajo del -50%... También `/mote` |
| `/historia` | Lo que ha marcado tu cartera, por orden: tu primera compra, la más grande, la número 10, 25 o 50, la primera venta, la primera recompensa, cada cripto que entra y su récord, con lo que ha hecho el precio desde cada compra. Los 8 más importantes, los mismos que «Tu historia» en el panel. Solo cuenta lo apuntado con `/compra`, `/venta` y compañía. También `/hitos` |
| `/hodl` | Cuántos días llevas sin vender cada cripto de tu cartera, de la que más a la que menos: desde la última venta o, si nunca vendiste, desde la primera compra. Si lo vendiste todo y volviste a comprar, cuenta desde la nueva compra. También `/diamante` |
| `/record` | Lo máximo que ha valido tu cartera con los precios guardados, qué día fue y cuánto le falta para volver. Ojo: es lo que tienes hoy a los precios de entonces, no lo que tenías ese día. No gasta consultas. También `/pico` |
| `/vsbtc` | Lo que vale hoy lo que has comprado por Telegram, contra haber metido ese mismo dinero en bitcoin los mismos días (y sacado lo mismo al vender). Usa el precio de bitcoin que tiene guardado, así que necesita llevar vigilándolo desde tus compras. Lo del `PORTFOLIO` del `.env` no cuenta, porque no lleva fecha. También `/vsbitcoin` |
| `/vsbolsa` | Tu cartera contra haber metido lo mismo en la bolsa, en las mismas fechas: lo que vale hoy lo que compraste y lo que valdría en un indexado del S&P 500, y quién gana. Con `/vsbolsa world`, contra el MSCI World. Va con ETF que reinvierten los dividendos (SXR8 y EUNL en euros, CSPX e IWDA en dólares), al cierre de cada día, con los precios de Yahoo. Solo cuenta lo apuntado con `/compra` y `/venta` con precio. También `/bolsa` |
| `/deposito 3%` | Lo que vale hoy lo que has comprado por Telegram, contra haber tenido ese mismo dinero en un depósito al 3 % al año, en las mismas fechas (y sacado lo mismo al vender), con lo que habría puesto de intereses. Debajo, qué interés tendría que dar el depósito para empatar con tu cartera. Sin decir el %, un 3 %. Sin impuestos ni en uno ni en otro. También `/banco` |
| `/inflacion` | Si tu cartera le gana a la subida de precios en España: cuánto han subido desde tu primera compra, cuánto haría falta hoy para comprar lo mismo que con lo que pusiste (cada compra y venta con la inflación desde su fecha) y si lo que te queda vale más o menos, en % de poder de compra. Con el IPCA de España de Eurostat, que sale con uno o dos meses de retraso. Solo cuenta lo apuntado con `/compra` y `/venta` con precio. También `/ipc` |
| `/timing` | Si aciertas el momento de comprar: cada compra contra la media de los 15 días de antes y de después, que es lo que te habría costado comprar un día cualquiera de esas semanas. Te dice cuántas fueron más baratas, cuánto menos (o más) pagaste en total, en qué punto de lo que se movió compraste (0 el día más barato, 100 el más caro), la mejor y la peor. Con `/timing btc`, solo las de esa. Gasta una consulta por cripto y llega hasta un año atrás. También `/momento` |
| `/constancia` | En qué meses has comprado, en cuadraditos por año (verde si compraste), en cuántos de los que llevas, tu mejor racha de meses seguidos y la de ahora. El mes en curso no cuenta en contra, que aún no ha acabado. `/constancia btc`, solo con esa. Cuenta lo apuntado con `/compra`, sin las recompensas |
| `/habito` | Qué día de la semana y a qué hora sueles comprar, con cuántas van en cada uno, y si te sale más caro: lo que pagaste contra la media de esa semana, de lunes a domingo. A partir de 5 compras te dice cuál es tu costumbre, si la hay (el día o la franja que gana y junta al menos un tercio). Las que apuntaste con fecha (`el 01/12`) cuentan para el día, pero no para la hora. Con `/habito btc`, solo las de esa. Sale de lo guardado y no gasta consultas. También `/costumbre` |
| `/compras` | Tu mejor y tu peor compra, con el % y lo que va ganando o perdiendo cada una a precio de hoy, y cuántas van en verde. Con `/compras btc`, solo las de esa. Solo las apuntadas por Telegram con lo que costaron |
| `/rentabilidad` | Lo que has metido, sacado y te queda, lo que ganas en total y cuánto sale **al año**, contando cuándo entró y salió cada euro (la TIR, como en los fondos). Con menos de un mes no lo pasa a anual. Solo lo apuntado por Telegram con precio. También `/tir` |
| `/movimientos` | Tus últimas compras y ventas, con un botón para deshacer la última (`/movimientos btc`, solo las de esa). También por tipo, por año y por una palabra de la nota, y se pueden juntar: `/movimientos btc ventas 2025`, `/movimientos halving`. Van de 10 en 10, con flechas para pasar de página en el mismo mensaje |
| `/recompensa eth 0.02` | Apunta staking o un airdrop, al precio de ahora. Si te llegó antes, `/recompensa eth 0.02 50`, con lo que valía entonces. Se suma a lo que te costó, pero no cuenta como dinero metido en `/rentabilidad` ni en `/vsbtc` |
| `/traspaso btc 0.0002` | Lo que se ha quedado la red al pasar la cripto a tu monedero, para que la cartera diga lo que tienes de verdad. Pon solo la comisión, no lo que has movido. Vale con fecha (`el 01/12`) y con una nota. Lo que te costó se queda igual, y en `/impuestos` no cuenta como venta |
| `/deshacer` | Quita la última compra o venta y deja la cripto como estaba |
| `/corregir 12 importe 700` | Cambia la cantidad, el importe o la fecha (`/corregir 12 fecha 01/12`) de una compra, venta o recompensa antigua y rehace las cuentas de las que van detrás. El número sale en `/movimientos` y en `/exportar movimientos`. No deja hacerlo si una venta posterior se queda sin saldo. Con `/corregir 12 nota por el halving` pones o cambias el porqué, y con `/corregir 12 nota quitar` lo borras |
| `/borrar 12` | Quita una compra, venta, recompensa o traspaso antiguo por su número, el que sale en `/movimientos` y en `/revisar`, y rehace las cuentas de los que van detrás. Antes te enseña cuál es y cómo se quedaría la cripto, y no quita nada hasta que le das a «Sí, fuera» (o escribes `/borrar 12 si`). No deja hacerlo si una venta posterior se queda sin saldo. Al borrarlo te da el comando para apuntarlo otra vez, por si te arrepientes (menos en las recompensas, que no llevan fecha). También `/borra` y `/eliminar` |
| `/revisar` | Repasa lo que has apuntado y te señala lo que tiene mala pinta: compras o ventas repetidas el mismo día, las que no llevan importe y las que salen a más de un 30 % del precio de ese día (un cero de más o de menos). Cada una va con su número y el `/corregir` o el `/borrar` ya escrito para copiarlo. Con `/revisar btc`, solo las de esa. Usa los precios guardados y, si le falta alguno, gasta una consulta por cripto; llega hasta un año atrás. También `/repasar` |
| `/emociones` | Con qué ánimo compras y vendes (tranquilo, aburrido, miedo, FOMO o euforia) y cómo te ha ido con cada uno: lo que valen hoy las compras de cada ánimo y lo que valdría hoy lo que vendiste. Con dos o más de al menos dos ánimos, te dice con cuál compras mejor y con cuál peor. El ánimo se apunta con los botones que salen debajo de cada `/compra` y `/venta`, o a mano con `/emocion 12 miedo` (el número sale en `/movimientos`) |
| `/herencia` | Un papel para tu familia en un `.txt`, para guardarlo o imprimirlo: lo que tienes, cuánto vale hoy y dónde está cada una, con una nota tuya y qué hacer para recuperarlo (exchanges, carteras propias, estafas, impuesto de sucesiones). Dónde está cada una se apunta con `/herencia btc Ledger en el cajón del escritorio` y la nota con `/herencia nota ...`. **Nunca guarda claves:** si lo que escribes parece una frase de recuperación o una clave privada, no lo apunta. También `/legado` |
| `/fantasma compra btc 200` | Una cartera de mentira para probar estrategias sin arriesgar: empiezas con 1.000 sin invertir y compras y vendes a precio de ahora (`/fantasma vende btc 50%`, `todo` o un importe). `/fantasma` a secas, cómo va cada una, el total y si le ganas a haber dejado todo en bitcoin el primer día. `/fantasma reinicia 5000` empieza de cero con otra cifra. Sin comisiones. También `/simulador` |
| `/prediccion btc 70000` | Dices a cuánto estará el domingo a las 20:00 y ese día te digo cómo ha quedado: cuánto te fuiste, si acertaste hacia dónde iba y si le ganas a decir «se queda igual». Lleva tu marcador de todas las semanas y, a partir de cuatro, te dice si lo haces mejor que una moneda al aire. Se puede cambiar hasta un día antes. `/prediccion` a secas, lo que tienes en juego y el marcador; `/prediccion btc no`, la quita. También `/apuesta` |
| `/liga` | La clasificación de `/prediccion` entre tú y la gente a la que has invitado: un punto por acertar si sube o baja y otro por acercarte más que decir «se queda igual». A igualdad de puntos, gana quien menos se va. Solo se ven los nombres y los puntos, no lo que tiene nadie. `/liga semana`, solo la del último domingo |
| `/encuesta` | Cada lunes te manda una encuesta de Telegram con dónde estará el domingo la primera cripto que vigilas, en cuatro tramos de un 5%. Lo que votes se apunta como tu `/prediccion` de esa semana, con el centro del tramo, y cuenta para tu marcador y para la `/liga`. Se cierra sola un día antes del domingo; si retiras el voto, se quita la predicción. Al ponerla te manda ya la primera. No gasta consultas. `/encuesta no` la quita |
| `/pienso btc 500` | Antes de comprar: te dice cómo está ahora (lo que ha subido en 24 h, el miedo y codicia y el RSI) y a las 24 h te pregunta si sigues queriendo, con el precio de entonces y un botón ✅ que la apunta en la cartera, o ❌ para dejarlo. `/pienso` a secas, lo que te estás pensando; `/pienso btc no`, lo olvida |
| `/tesis sol el ETF lo va a subir` | Apunta por qué compras, con el precio de ese momento. A los 30 días (o los que digas: `/tesis btc 90d ...`) te la recuerda con el precio de entonces y te pregunta con dos botones si se cumplió. `/tesis` a secas enseña las que esperan y cuántas aciertas. El precio no decide por ti: puedes acertar en el porqué y que baje igual |
| `/recordar lunes 50 btc` | Cada lunes, a la hora del resumen (o a las 9:00 si no tienes), te recuerda tu compra con el precio y lo que te dan los 50 €, y un botón ✅ que la apunta en la cartera. `/recordar` a secas, los que tienes; `/recordar btc no`, lo quita |
| `/cada viernes 20:00 /cartera` | Te manda ese comando solo, cada viernes a esa hora, sin que lo pidas. Con `dia` en vez del día de la semana, todos los días (`/cada dia 9:00 /precio btc`). Vale cualquier comando o atajo tuyo, pero no otro `/cada`. Hasta 10. A secas, los que tienes con su número; `/cada quitar 1` quita uno. Necesita el bot en marcha con `--loop` |
| `/atajo repaso = /cartera + /alertas` | Un comando tuyo que hace varios: luego escribes `/repaso` y te manda los dos, uno detrás de otro (hasta 5). A secas, los que tienes, con un botón para cada uno; `/atajo quitar repaso` lo quita. También vale en `/cada dia 22:00 /repaso` |
| `/alerta bitcoin 70000` | Te avisa una vez cuando llegue a ese precio |
| `/alerta bitcoin +10%` | Te avisa una vez cuando suba un 10% desde ahora |
| `/alerta bitcoin 70000 siempre` | Te avisa cada vez que llegue, no solo la primera. Después de cada aviso espera a que se aleje un 1% para no repetirse si el precio baila alrededor; en `/alertas` sale con un 🔁. Vale con caducidad y nota detrás (`siempre 30d vender un poco`), pero no con la «o» de dos precios |
| `/alerta bitcoin 70000 7d` | Lo mismo, pero si en 7 días no ha llegado se borra sola y te lo dice |
| `/alerta bitcoin 70000 vender la mitad` | Con una nota detrás, que te sale en el aviso (también después del tramo) |
| `/alerta btc 60000 si miedo<20` | Solo salta si además se cumple otra cosa: el índice de miedo (`miedo<20`, `miedo>75`) o el RSI de esa cripto (`rsi<30`, `rsi>70`). Si llega al precio antes, espera a que se cumpla lo otro, y en `/alertas` sale con un 🔗. También vale `y el miedo por debajo de 20`. Con la cartera, solo el miedo |
| `/alerta bitcoin` | Sin precio, te dice a cuánto está y te pone un ejemplo |
| `/alerta btc media200` | Te avisa una vez cuando el precio cruce su media de esos días (de 7 a 365), hacia el lado contrario al que está al ponerla. La media se calcula con los precios guardados y se mueve cada día, así que no es un precio fijo; si aún no hay días bastantes, te lo dice. Sale en `/alertas` y se quita con `/alerta btc media200 no` |
| `/alerta cartera 5000` | Lo mismo con lo que vale tu cartera entera (también `-10%`). Si espera a que suba, con una barra `▓▓▓▓░░` de lo que llevas |
| `/escalera btc 80000 90000 100000` | Para vender por tramos al subir en vez de todo de golpe: reparte lo que tienes a partes iguales entre los precios (de 2 a 10) y te dice cuánto vender en cada uno, cuánto cobrarías, lo que ganarías y lo que le tocaría a Hacienda con FIFO. Con `50%` al final, solo reparte la mitad. Cada escalón es una `/alerta` con la cantidad en la nota, así que sale en `/alertas` y se quita con `/quitar`. No vende nada |
| `/escalera compra btc 60k 55k 50k con 900` | Lo mismo al revés, para comprar por tramos cuando baja: reparte lo que vas a meter entre los precios, te dice cuánto compras en cada uno y a qué precio medio te quedas, contando lo que ya tenías. Sin `con 900` solo pone los avisos. No hace falta tener cartera. No compra nada |
| `/stop eth -15%` | Te avisa una vez si pierdes un 15% sobre tu precio medio, no sobre el precio de ahora. Si compras o vendes, se mueve solo a tu nuevo precio medio. Con `+50%`, al ganar. `/stop cartera -20%` lo mira con todo lo que metiste. Con `/stop btc -10% movil`, te avisa si cae un 10% desde lo más alto que toque desde que lo pones: si sube, el aviso sube con ella. Sale en `/alertas` y se quita con `/quitar` |
| `/alertas` | Las alertas que tienes puestas y cuánto le falta a cada una, la más cerca primero, con un 🗑 para quitarlas y un ⏸ para callarlas sin perderlas (en las que ya están en pausa, un ▶️ para que vuelvan) |
| `/alertas btc` | Solo las de esa cripto (o `/alertas cartera`), y solo pide su precio. «Todas» en el pie quita las de esa, no las demás |
| `/alertas saltadas` | Las 10 últimas `/alerta` de precio que ya avisaron, con cuándo, su nota y lo que se ha movido el precio desde entonces (`/alertas saltadas btc`, solo las de esa). También las de `siempre`, cada vez que avisan. Se apuntan desde ahora: las de antes ya se borraron. Las de media y las de ratio no salen |
| `/ultimo` | Cuándo te avisó por última vez cada una de las que vigilas, a qué precio y cuánto se ha movido desde entonces. Solo cuenta los avisos que llegaron, no los del silencio |
| `/mover 3 72000` | Cambia el precio de la alerta número 3 sin quitarla y volver a ponerla. Si al moverla pasa al otro lado del precio, espera a que baje en vez de a que suba (o al revés). Vale con % desde lo que vale ahora (`/mover 3 +5%`), con caducidad nueva (`/mover 3 72000 7d`) y con otra nota detrás; lo que no digas se queda como estaba. Los `/stop` no, que se mueven solos |
| `/nota 3 vender la mitad` | Cambia solo la nota de la alerta número 3: el precio, el lado y la caducidad se quedan como estaban. Con `/nota 3 quitar` la borra |
| `/alargar 3 7d` | La alerta número 3 caduca 7 días más tarde de lo que iba a hacerlo (`/alargar 2 5 12h`, varias). Un día antes de que caduque una te aviso, con un botón para darle una semana más; a las que pusiste para menos de dos días, no |
| `/pausar 3` | Calla la alerta número 3 sin quitarla: sigue en `/alertas` con un ⏸ y no avisa hasta `/reanudar 3`. También varias (`/pausar 2 5`), las de una cripto (`/pausar btc`) o `todas`. Si tiene caducidad, sigue corriendo; si al reanudarla ya ha llegado a su precio, te avisa en la siguiente consulta |
| `/pausar 3 2d` | Lo mismo, pero vuelve sola al cabo de ese rato (`12h`, `2d`, `1w`...). Vale con varias, con una cripto o con `todas`. Si ya estaba en pausa, le cambia la hora; y sin tiempo, se queda hasta `/reanudar` |
| `/quitar 3` | Quita la alerta número 3 (`/quitar 2 5` varias, `/quitar bitcoin` las de esa cripto, `/quitar todas` todas). Debajo sale un ↩️ por si te equivocas: vuelven con su número, su nota y su caducidad. Solo guarda las del último `/quitar` |
| `/volatilidad bitcoin 30d` | Cuánto se mueve de media al día y cuántos avisos te habría dado `/vigilar` con %2, %5 y %10 (sin tramo, 30 días) |
| `/normal btc` | Si lo que se ha movido en 24 h es raro o lo de siempre: «más que 93 de cada 100 días», lo que se mueve la mitad de los días y cuándo fue la última vez que se movió tanto. Da igual si sube o baja. Sin tramo, 90 días; a secas, la primera que vigilas. Necesita 31 días seguidos guardados, sin contar hoy, y no gasta consultas. También `/raro` |
| `/asimetria btc 90d` | Si sus sustos son más grandes que sus alegrías: la media de los días que más bajó contra la de los que más subió (uno de cada diez por cada lado), con el peor y el mejor. Hay criptos que suben poco a poco y bajan de golpe, y al revés. Sin tramo, 90 días; a secas, la primera que vigilas. Necesita 31 días seguidos guardados, sin contar hoy, y no gasta consultas. También `/sustos` |
| `/ruido` | De los avisos que te habrían dado tus reglas de `/vigilar`, cuántos fueron en falso: en las 24 h siguientes el precio volvió a cruzar la línea (o, en los de %, deshizo la mitad del movimiento). Si más de un tercio lo son, te propone el % o el paso más pequeño que lo arregla, listo para copiar (si vigilas por pasos y ninguno más ancho vale, prueba con %). Con `/ruido bitcoin 90d`, solo una y en otro tramo (sin tramo, 30 días). Sale de lo guardado y no gasta consultas. También `/falsos` |
| `/luego btc 1h` | Para cuando un aviso te pilla ocupado: en ese rato te digo a cuánto está y lo que ha cambiado desde que te avisé. Debajo de cada aviso va un botón ⏰ que lo hace con una hora. Vale con varias (`/luego btc eth 30m`) y como mucho una semana. A secas, lo que tienes para luego; `/luego btc no`, lo olvida. También `/posponer` |
| 👍 y 👎 en los avisos | Debajo de cada aviso de lo que vigilas hay dos botones para decir si te sirvió o sobraba. Se guarda uno por aviso (si pulsas el otro, cambia) y `/ruido` los enseña: si te sobran más de la mitad, te propone una regla más ancha aunque el precio no lo viera como ruido. No salen en las `/alerta` ni cuando el aviso junta varias criptos |
| `/vigilar` | Lo que está vigilando y cómo, con un ✖ en cada una para dejarla |
| `/vigilar solana %5` | Añade una cripto, o cambia cómo vigila una que ya estaba |
| `/dejar solana` | Deja de vigilarla (`/dejar sol eth` varias a la vez) |
| `/historico bitcoin` | Imagen con la gráfica de las últimas 24 h, máximo y mínimo. Si la tienes, salen tus compras (▲) y ventas (▼) de ese tramo y tu precio medio en discontinua, también en velas. Tus `/alerta` y `/stop` salen como rayas moradas; las que quedan lejos no estiran el dibujo, se ponen en el borde (↑ o ↓), solo la más cercana de cada lado |
| `/historico bitcoin 7d` | Lo mismo, del tramo que digas (`12h`, `7d`, `30d`...) |
| `/historico bitcoin 01/11 15/11` | De un día a otro, los dos enteros (vale `del 01/11 al 15/11`, con año o `ayer`). Con una sola fecha, desde ese día hasta hoy. Vale con velas, medias y volumen. Si acaba antes de hoy no salen tus alertas ni tu precio medio, que son los de ahora |
| `/historico` | Sin decir cuál, la primera que vigilas (también `/historico 7d`) |
| `/historico bitcoin 7d velas` | En velas: cada una con la apertura, el máximo, el mínimo y el cierre de su rato (1 hora hasta 48 h, 4 horas hasta 10 días y 1 día en adelante), verde si cerró por encima de donde abrió. Las velas van seguidas aunque falten días por medio. Debajo de cada gráfica hay un botón para pasar de línea a velas y al revés |
| `/historico bitcoin 30d heikin` | En velas Heikin Ashi: cada una sale de la media de la de antes, así se ve la tendencia sin el ruido (seguidas del mismo color mientras dura). Arriba sigue saliendo el precio de verdad. Vale con medias y volumen, y en las velas hay un botón para pasar de unas a otras |
| `/historico bitcoin 30d medias` | Con sus medias de 7 (azul) y 30 días (ámbar) encima, también en velas (`/historico bitcoin 30d velas medias`). Hay un botón para ponerlas y quitarlas. Para la de 30 hacen falta los precios del mes de antes; si faltan días, sale solo el trozo que se puede |
| `/historico bitcoin 30d volumen` | Con lo negociado en barras debajo, en naranja donde llega al doble de lo normal del tramo. Vale con velas y con medias, y hay un botón para ponerlo y quitarlo. Cada barra es lo movido en las 24 h de antes, que es lo que da CoinGecko, así que en tramos cortos cambian poco. `/rellenar` no trae volumen: se va guardando con los precios |
| `/media bitcoin` | Su media de 7, 30 y 90 días y si el precio de ahora está por encima o por debajo de cada una, y si lo está de todas (`/media bitcoin 14d`, solo la de esos días). Sale de lo guardado y no gasta consultas |
| `/racha bitcoin` | Cuántos días seguidos lleva subiendo o bajando y cuánto lleva en esa racha. Sale de lo guardado y no gasta consultas |
| `/racha bitcoin avisa 5` | Te avisa cuando lleve 5 días seguidos subiendo o bajando, una vez por racha. Solo cuenta días ya cerrados, porque el de hoy aún puede darse la vuelta. Sin número, 5; de 3 a 30. `/racha avisa` enseña los que tienes y `/racha bitcoin avisa no` lo quita. Se guarda en los ajustes, sin tocar la base de datos a mano |
| `/racha cartera` | Lo mismo con tu cartera entera, con lo que tienes hoy a los precios del final de cada día |
| `/extremo bitcoin 30d` | El día que más subió y el que más bajó en ese tramo, con la fecha y hace cuánto fue, el % y de qué precio a cuál (sin tramo, 30 días). Sale de lo guardado y no gasta consultas |
| `/mejoresdias bitcoin 365d` | Lo que ha hecho en ese tramo aguantando, lo que habría hecho sin sus 5 mejores días y sin los 5 peores, y cuáles fueron los mejores: para ver lo que cuesta salirse a esperar (sin tramo, un año; de 30 días en adelante). Sale de lo guardado y no gasta consultas; para el año entero hace falta `HISTORY_DAYS=366` y un `/rellenar bitcoin`; si no, sale desde donde haya y te lo dice |
| `/despues btc -5%` | Qué suele hacer después de caer un 5 % o más en un día: lo típico (la mediana) al día siguiente, a los 3 y a los 7 días, cuántas veces subió y lo que hace empezando un día cualquiera, para ver si la caída cambia algo. Con `+8%`, después de subir, y con `90d` al final, solo ese tramo. Sin signo cuenta como caída; a secas, la primera que vigilas con un 5 %. Si ha pasado menos de 5 veces, te avisa. Sale de lo guardado y no gasta consultas |
| `/verdes bitcoin 30d` | Cuántos días subió y cuántos bajó en ese tramo, qué parte fue en verde y cómo fueron los últimos 7 en cuadraditos 🟩🟥 (sin tramo, 30 días). Sale de lo guardado y no gasta consultas |
| `/calendario btc` | Una imagen del mes con cada día en verde o en rojo, más fuerte cuanto más se movió, y su %. Debajo, cuántos días subió y bajó, el mejor, el peor y el total del mes. Con `/calendario btc octubre`, un mes pasado, y con `/calendario cartera`, todo lo que tienes junto (con las cantidades de hoy y solo en %, así que se puede mandar a otros). No gasta consultas |
| `/calendario btc 2026` | El año entero en una imagen: un mes por fila, un cuadradito por día y lo que hizo cada mes a la derecha. Debajo, el mejor y el peor día y mes. También `/calendario cartera 2026`, y `/calendario btc octubre 2025` para un mes de otro año. Para tenerlo completo, `HISTORY_DAYS=366` y un `/rellenar` |
| ⬅️ ➡️ en `/calendario` | Pasan al mes (o al año) de al lado sin mandarte otra imagen, hasta donde haya precios guardados. Con 🗓 pasas de ver el mes a ver el año |
| `/diasemana bitcoin 90d` | Lo que sube o baja de media cada día de la semana, cuál suele ser el mejor y el peor, y cómo suele ir el de hoy (sin tramo, 90 días). Sale de lo guardado y no gasta consultas |
| `/finde btc` | Si los sábados y domingos se mueve más o menos que de lunes a viernes, y lo que suele hacer del cierre del viernes al del domingo: lo típico (la mediana), cuántos subió y cómo fue el último. Hasta un 10 % de diferencia lo da por igual. Con `60d` al final, otro tramo (sin él, 90 días); a secas, la primera que vigilas. Necesita 4 fines de semana enteros. Sale de lo guardado y no gasta consultas. También `/findes` |
| `/diames bitcoin` | Qué día del mes ha salido más barata y cuál más cara, comparando cada día con la media de las dos semanas de antes y de después (así una subida de fondo no hace que el día 1 salga siempre el más barato), y si sale mejor comprar a principio, a mitad o a final de mes. Para elegir el día de una compra mensual. Sin tramo, el último año; necesita al menos un mes seguido guardado. Con `HISTORY_DAYS=90`, que es lo que viene, solo hay tres meses: pon `366` o usa `/rellenar`. Sale de lo guardado y no gasta consultas |
| `/estacional btc` | Qué meses del año suele subir y cuáles bajar: lo que hace cada mes del primer día al último (la mediana, para que un año loco no lo tape todo) y cuántos años subió, con el mejor y el peor. Va con las velas mensuales de Binance desde 2017, en dólares, así que no depende de lo guardado ni gasta consultas de CoinGecko. A secas, la primera que vigilo. También `/meses` |
| `/ciclo` | Lo que dicen a la vez los indicadores de largo plazo de bitcoin: Mayer, arcoíris, 200 semanas, Pi Cycle, ahr999, MVRV y hash ribbons. Cada uno dice barato, caro o en medio, y si ganan por dos o más los de un lado, dice si está cerca de un fondo o de un techo de ciclo; si no, a mitad de ciclo. Como `/semaforo`, pero para el ciclo y no para estos días. Si una fuente falla sigue con las demás y dice cuáles faltan. Los cinco primeros salen de una sola descarga de Binance. También `/ciclos` |
| `/mayer` | El múltiplo de Mayer de bitcoin: su precio entre su media de 200 días. Por debajo de 1 está más barato que de media en los últimos siete meses; por encima de 2,4 solía ser burbuja. Dice en qué zona está, qué parte de los días desde 2017 estuvo más bajo que hoy, lo más alto y lo más bajo que ha llegado, con una barrita del último año, y a qué precio volvería a su media y a qué precio entraría en burbuja. Va con las velas diarias de Binance desde 2017, en dólares, así que no depende de lo guardado ni gasta consultas de CoinGecko. `/mayer eth` lo saca de otra, aunque se pensó para bitcoin. También `/multiplo` |
| `/arcoiris` | La gráfica arcoíris de bitcoin: su precio desde 2017 encima de nueve franjas de colores, de «Saldo: casi regalado» a «Burbuja máxima», en escala logarítmica y con un año más hacia delante. Dice en qué franja está hoy, cuánto se separa de su curva de largo plazo y a qué precios cambiaría de franja. La curva la ajusta él con los precios diarios de Binance (una ley de potencias: el precio frente a los días desde el primer bloque) y las franjas reparten a partes iguales entre lo más bajo y lo más alto que ha estado, así que con los años se mueve un poco. Es un dibujo, no una predicción. No gasta consultas de CoinGecko. También `/rainbow` |
| `/suelo` | Bitcoin frente a su media de 200 semanas, unos cuatro años: un ciclo entero. Ha ido a tocarla en el fondo de cada ciclo, así que se usa como suelo. Dice a qué distancia está, con una barrita del último año, cuántas semanas ha cerrado por debajo desde 2021, lo más lejos y lo más abajo que ha llegado, cuánto ha subido la media en un año y a qué precio la tocaría. Va con las velas diarias de Binance en dólares, así que no gasta consultas de CoinGecko. También `/200semanas` y `/200w` |
| `/mvrv` | El MVRV de bitcoin: su precio entre el precio realizado, que es lo que costó cada bitcoin la última vez que se movió (lo que pagaron de verdad los que lo tienen). Dice cuánto ganan de media los que tienen bitcoin, el Z-score con una barrita del último año, en qué zona está (por debajo de 0 fueron los fondos y por encima de 7, los techos de 2013 y 2017), a qué precio bajaría a 0 y lo más alto y lo más bajo desde 2012. Los datos son de la API gratuita de CoinMetrics, con un día de retraso. También `/realizado` y `/zscore` |
| `/picycle` | El Pi Cycle Top de bitcoin: la media de 111 días contra el doble de la de 350. Cuando la primera pasa por encima de la segunda, bitcoin solía estar en su techo (2013, 2017 y abril de 2021, aunque no avisó del de noviembre de 2021). Dice cuánto le falta a la rápida para cruzarse, con una barrita del último año, y cada vez que se han cruzado desde 2018, con cuándo llegó el máximo. Va con las velas diarias de Binance en dólares y no gasta consultas de CoinGecko. También `/pi` y `/techo` |
| `/ahr999` | El índice ahr999 de bitcoin: si toca comprar fuerte (por debajo de 0,45), comprar poco a poco (hasta 1,2) o esperar. Multiplica el precio entre lo que costó comprar a diario los últimos 200 días por el precio entre lo que debería valer según una curva de crecimiento. Dice la zona, con una barrita del último año, los precios a los que cambiaría de zona, qué parte de los días desde 2018 estuvo más bajo y la última vez en zona de comprar fuerte. La curva es la que publicó su autor en 2019, sin reajustar, para que la cifra cuadre con la de las webs; desde 2022 va bastante por encima del precio, así que ahora sale más bajo que antes. Va con las velas diarias de Binance en dólares. También `/ahr` |
| `/paciencia` | Si hubieras comprado bitcoin un día cualquiera desde 2017, cuántas veces ganabas aguantando 1 mes, 6 meses, 1 año, 2, 3 y 4 años, con lo típico (la mediana) de cada plazo. Dice si alguien que aguantó el plazo más largo llegó a perder, cuál fue el peor día para comprar y cuánto irías ganando si hubieras comprado justo hace ese plazo. `/paciencia eth` lo mira con otra. Va con las velas diarias de Binance en dólares. También `/aguante` |
| `/cme` | El hueco del fin de semana en los futuros de bitcoin del CME, que paran del viernes por la tarde al domingo por la noche (hora de Nueva York). Dice a cuánto cerró el viernes y abrió el domingo, si el hueco ya se cerró y cuándo, o a qué precio tendría que volver. Si es fin de semana, cuánto hueco quedaría si abriera ahora. Lista los de las últimas semanas que siguen abiertos y cuántos se cerraron. Va con las velas de una hora de Binance, no con el precio del CME, y no cuenta los festivos, así que es aproximado. También `/hueco` y `/gap` |
| `/dvol` | El DVOL de bitcoin, el índice de volatilidad de las opciones de Deribit: lo que el mercado espera que se mueva en un año, como el VIX de la bolsa. Dice si está tranquilo o nervioso comparado con su último año, con una barrita, cuánto ha cambiado en una semana, lo más alto y lo más bajo del año, y lo que eso supone en ± % para un día, una semana y un mes. `/dvol eth` para ethereum, que son las dos que tiene Deribit. No pide clave ni gasta consultas de CoinGecko. También `/vix` y `/opciones` |
| `/maxpain` | Las opciones de bitcoin que vencen este viernes en Deribit y su *max pain*: el precio de vencimiento con el que menos cobran los que las compraron, al que se dice que el precio tiende a acercarse los días antes. Dice cuánto vence (en BTC y en dólares), a qué distancia está el precio, cuántos puts hay por cada call, en qué precio hay más calls y más puts y, si hay otro vencimiento más gordo por delante, cuándo es y su max pain. `/maxpain eth` para ethereum. No pide clave. También `/vencimiento` y `/dolor` |
| `/horas bitcoin 30d` | A qué hora del día suele estar más barata y a cuál más cara, comparando cada hora con la media de su día, con una barrita de las 24 horas y cómo suele estar a la hora de ahora (sin tramo, 30 días). Solo cuenta los días que tiene casi enteros. Sale de lo guardado y no gasta consultas |
| `/rango bitcoin 30d` | Su máximo y su mínimo en ese tramo con hace cuánto fueron, su media y en qué punto del rango está hoy (sin tramo, 7 días). Sale de lo guardado y no gasta consultas |
| `/soporte bitcoin 90d` | Los precios donde ha girado al menos dos veces: hasta 3 resistencias por arriba y 3 soportes por abajo, el más cercano primero, con cuántas veces lo ha tocado, la última y a cuánto está. Un giro es el máximo o el mínimo de un día comparado con los dos de antes y los dos de después; los que quedan a menos de un 2 % cuentan como el mismo. Sirve para poner alertas con sentido. Sin tramo, 90 días. Sale de lo guardado y no gasta consultas. También `/resistencia` |
| `/pivotes bitcoin` | Los puntos pivote de hoy, los de siempre: el pivote (la media del máximo, el mínimo y el cierre de ayer), tres resistencias y tres soportes, de arriba abajo con lo lejos que está cada uno, y el precio de ahora en su sitio. Te dice entre cuáles está y si va con sesgo alcista o bajista. Con `camarilla` (`/pivotes bitcoin camarilla`), los de Camarilla: salen del cierre de ayer más o menos el rango de ayer por 1,1 partido entre 12, 6, 4 y 2, así que van mucho más juntos; entre S3 y R3 el día suele ir de lado, y pasar R4 o S4 es romper. También `/pivote`. Necesita los precios de ayer y no gasta consultas |
| `/dia bitcoin 01/09` | Qué día de la semana fue, a cuánto cerró, su máximo y su mínimo, y cuánto ha cambiado desde entonces. Vale `ayer` y con año (`01/09/2025`). Sale de lo guardado y no gasta consultas; si ese día no lo tiene, se lo pide a CoinGecko (una consulta, hasta un año atrás) |
| `/cuando bitcoin 60000` | La última vez que estuvo a ese precio (o más abajo, si ahora está por encima), hace cuánto y lo que ha cambiado desde entonces. Vale `60k`. Sale de lo guardado y no gasta consultas |
| `/zonas bitcoin` | A qué precios ha pasado más días: reparte los cierres en hasta 8 zonas de números redondos, con una barra y los días de cada una, y marca con ◀ la de ahora. Dice también en qué parte de esos días estuvo más barata que hoy. Sin tramo, 90 días (`/zonas eth 30d`, otro, de 7 para arriba). Hoy no cuenta, que aún no ha cerrado. Sale de lo guardado y no gasta consultas. También `/zona` |
| `/encima bitcoin 60000` | Cuántos días ha cerrado por encima de ese precio, qué parte son, la racha más larga con sus fechas y cuántos lleva ahora de ese lado. `/cuando` solo dice la última vez que estuvo ahí. Vale `60k`. Sin tramo, todo lo guardado (`/encima bitcoin 60000 90d`, otro). Hoy no cuenta, que aún no ha cerrado. No gasta consultas |
| `/probabilidad btc 70000 30d` | Qué opciones tiene de tocar ese precio antes de que pasen esos días y cuáles de acabar ahí o más allá, según lo que se ha movido en los últimos 90 días. Debajo, lo mismo en una semana, un mes, tres y un año, para saber si una `/alerta` o una venta es realista. Vale hacia arriba y hacia abajo; sin plazo, 30 días. No cuenta con que vaya a subir ni a bajar, así que no es una predicción. Necesita 15 días seguidos guardados y no gasta consultas. También `/prob` |
| `/redondo bitcoin` | Cuánto le falta para la siguiente cifra redonda por arriba y por abajo (de 64.000 a 70.000 y a 60.000). A secas, las que vigilas. Sale de lo guardado y no gasta consultas |
| `/semaforo bitcoin` | Una sola luz, verde, ámbar o roja, que junta lo que dicen el RSI, el MACD, las bandas de Bollinger, las medias, el índice de miedo y el funding: cada uno vota a favor de comprar, en contra o en medio, y hace falta ganar por dos para salir del ámbar. Debajo, el voto de cada uno con su porqué. No es un consejo. No gasta consultas de CoinGecko |
| `/semaforo bitcoin avisa` | Te escribe cuando la luz cambia de color, con los indicadores que la han movido. La mira una vez al día, con el día ya cerrado y sin el funding, para no avisarte de cada vaivén, así que puede no coincidir con `/semaforo`. `/semaforo avisa` enseña las que tienes y `/semaforo bitcoin avisa no` lo quita. No gasta consultas de CoinGecko |
| `/rsi bitcoin` | Su RSI de 14 días: por encima de 70 ha subido demasiado rápido (sobrecomprada) y por debajo de 30 ha bajado demasiado (sobrevendida). Necesita 15 días seguidos guardados y no gasta consultas |
| `/divergencia bitcoin` | Si el precio ha hecho un máximo más alto pero el RSI no (la subida se cansa), o un mínimo más bajo con el RSI más alto (se cansa la caída). Compara los dos últimos máximos y los dos últimos mínimos, con su fecha, su precio y su RSI. Necesita 30 días seguidos guardados y no gasta consultas |
| `/patron bitcoin` | Si hay algún dibujo conocido en sus 10 últimas velas de un día ya cerradas: martillo, hombre colgado, martillo invertido, estrella fugaz, envolvente alcista o bajista y doji, con lo que suele querer decir y lo que ha hecho el precio desde entonces. Con `/patron bitcoin 4h`, en velas de 4 horas. Debajo, un botón para ver las velas. Sale de lo guardado y no gasta consultas |
| `/patron bitcoin avisa` | Te escribe al empezar el día si la vela de ayer cerró con alguno de esos dibujos, con lo que suele querer decir. Solo con velas de un día. `/patron avisa` enseña las que tienes y `/patron bitcoin avisa no` lo quita. No gasta consultas |
| `/bollinger bitcoin` | Sus bandas de Bollinger: la media de 20 días y dos veces lo que se suele separar de ella, por arriba y por abajo. Te dice si el precio está dentro, por encima (muy estirada) o por debajo (muy aplastada), con una barrita de dónde está, y si la banda está de las más estrechas de lo guardado, que suele ir antes de un movimiento fuerte. Necesita 20 días seguidos guardados y no gasta consultas. También `/bandas` |
| `/macd bitcoin` | Si va con empuje al alza o a la baja según el MACD (la media de 12 días menos la de 26, contra su propia media de 9): desde cuándo, si coge o pierde fuerza y hacia dónde va de fondo. Cruzar su señal hacia arriba se suele leer como compra y hacia abajo como venta, con retraso. A secas, la primera que vigilo. Necesita 35 días seguidos guardados. Sale de lo guardado y no gasta consultas. También `/empuje` |
| `/tormenta` | Lo que se ha movido cada una que vigilas en los últimos 7 días (entre lo más alto y lo más bajo) contra lo que se mueve en una semana normal, y si está «muy quieta»: de las semanas más tranquilas de lo guardado, que se dice que va antes de un movimiento fuerte. Con `/tormenta btc eth`, solo esas. Necesita 38 días guardados y no gasta consultas. También `/squeeze` |
| `/estocastico bitcoin` | Dónde está el precio dentro de lo que se ha movido en 14 días, de 0 (lo más bajo) a 100 (lo más alto): por encima de 80, sobrecompra; por debajo de 20, sobreventa. Con su media de 3 días y si la ha cruzado hace poco. Saca el máximo y el mínimo de cada día de lo que tiene guardado, así que necesita 17 días seguidos: `/rellenar` baja los que faltan. También `/stoch` |
| `/stochrsi bitcoin` | El RSI estocástico: dónde está el RSI de 14 días de hoy entre el más alto y el más bajo de las dos últimas semanas, de 0 a 100, suavizado a 3 (%K) con su media de 3 (%D). Por encima de 80 o por debajo de 20 está en un extremo, y dice si hoy %K ha cruzado %D. Gira antes que el RSI, pero da más falsas alarmas. Necesita 33 días seguidos de precios. A secas, la primera que vigilas. También `/srsi` |
| `/atr bitcoin` | Cuánto se mueve de verdad en un día (el ATR de 14 días), en dinero y en %, contando también el salto desde el cierre del día antes, y si se mueve más o menos que hace dos semanas. Debajo, a qué precio poner un stop a 1,5, 2 y 3 veces eso, con botones para ponerte la `/alerta`. Necesita 15 días seguidos guardados y no gasta consultas. No es un consejo |
| `/adx bitcoin` | Si tiene una tendencia de verdad o va de lado (el ADX de 14 días, de 0 a 100): por debajo de 20 no hay tendencia, de 20 a 25 asoma, y de 40 para arriba es de las fuertes. Dice hacia dónde, comparando la fuerza de las subidas con la de las bajadas, y si va ganando o perdiendo fuerza desde hace 5 días. A secas, la primera que vigilas. Necesita 29 días seguidos guardados y no gasta consultas |
| `/supertrend bitcoin` | Si va al alza o a la baja con el Supertrend: una línea a 3 veces lo que se mueve al día (el ATR de 10 días) que sigue al precio y solo se mueve a su favor. Dice dónde está, lo lejos que queda del precio y cuándo se dio la vuelta por última vez; si cierra un día al otro lado, se la da otra vez. A secas, la primera que vigilas. Necesita 12 días seguidos guardados y no gasta consultas |
| `/supertrend bitcoin avisa` | Te escribe cuando la tendencia se da la vuelta. Lo mira una vez al día, con el día ya cerrado, así que puede no coincidir con `/supertrend`. `/supertrend avisa` enseña las que has puesto y `/supertrend bitcoin avisa no` la quita |
| `/obv bitcoin` | Si el volumen acompaña a lo que hace el precio en los últimos 20 días: qué parte de lo negociado fue en días de subida, el OBV en barritas y si sube sin fuerza o baja pero se compra. El volumen es el de 24 h que da CoinGecko al acabar cada día y se guarda al consultar precios (`/rellenar` no lo baja), así que necesita 21 días seguidos con él. A secas, la primera que vigilas |
| `/vwap bitcoin 30d` | El VWAP: el precio medio al que se ha negociado en el tramo, pesando más los días con más volumen, si hoy está por encima o por debajo y qué parte de lo negociado se pagó más caro que hoy. Necesita 7 días con volumen, de 7 días para arriba. A secas, 30 días de la primera que vigilas |
| `/mfi bitcoin` | El MFI, que es como el RSI pero pesando cada día por lo negociado: qué parte del dinero de 14 días fue en días de subida, si está en sobrecompra (80) o en sobreventa (20) y si acaba de salir de una de las dos. Necesita 16 días seguidos con volumen. A secas, la primera que vigilas |
| `/roc bitcoin 14d` | La velocidad del precio: lo que se ha movido en esos días contra lo que se movió en los mismos días de antes, si acelera, frena o se ha dado la vuelta, y una minigráfica con la de cada día. De 3 a 180 días; necesita el doble más uno seguidos. A secas, 14 días de la primera que vigilas. También `/velocidad` |
| `/vortex bitcoin` | El indicador Vortex de 14 días: lo que empuja hacia arriba (VI+) y hacia abajo (VI-), si hay tendencia y hacia dónde, y si hoy se han cruzado. Necesita 16 días seguidos de precios. A secas, la primera que vigilas |
| `/chaikin bitcoin` | El Chaikin Money Flow de 20 días: si entra o sale dinero, mirando dónde cierra cada día dentro de lo que se movió y pesando por lo negociado. De -1 a +1, con cuántos días cerró arriba y cuántos abajo. Necesita 20 días seguidos con volumen y varios precios cada día. A secas, la primera que vigilas. También `/cmf` |
| `/acumulacion bitcoin` | La línea de acumulación/distribución de Marc Chaikin, de 30 días: suma lo negociado cada día según dónde cierra dentro de lo que se movió, y la pone contra el precio. Si el precio baja y ella sube, están comprando por debajo; si sube y ella baja, están vendiendo. También dice si en la última semana ha cambiado de lado. A secas, la primera que vigilas. Necesita 31 días seguidos con volumen, que se guarda solo con el bot en marcha (`/rellenar` no lo baja), y no gasta consultas. También `/adl` |
| `/lateral bitcoin` | El índice de choppiness de 14 días: si va de lado (por encima de 61,8) o con tendencia (por debajo de 38,2), con lo que ha subido o bajado en esos días, para saber si hacer caso a las medias o al RSI. Necesita 15 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/chop` |
| `/elder bitcoin` | El Elder Ray: cuánto sube el máximo de hoy sobre la media de 13 días (los compradores) y cuánto baja el mínimo (los vendedores), en %, con los de ayer, y si se da lo que Elder buscaba: la media subiendo y los vendedores aflojando para comprar, o al revés para vender. Necesita 26 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/elderray` |
| `/trix bitcoin` | El TRIX: lo que cambia al día una media de 15 días suavizada tres veces, que casi no hace caso de los tirones sueltos, si va hacia arriba o hacia abajo y si hoy ha cruzado su señal de 9 días. Necesita 53 días seguidos de precios. A secas, la primera que vigilas |
| `/tsi bitcoin` | El índice de fuerza verdadera (TSI): lo que se mueve cada día, suavizado con medias de 25 y 13 días, entre lo que se mueve sin mirar hacia dónde, de -100 a +100. Por encima de +25 manda la subida y por debajo de -25 la bajada; dice si hoy ha cruzado su señal de 7 días. Tiembla menos que el RSI. Necesita 45 días seguidos de precios. A secas, la primera que vigilas. También `/fuerzaverdadera` |
| `/ppo bitcoin` | El PPO: el MACD en %, lo que la media de 12 días se separa de la de 26, con su señal de 9 y si hoy la ha cruzado. Al ir en % se pueden comparar criptos de precios muy distintos: `/ppo btc eth sol` (hasta 10) las ordena de la que más empuja hacia arriba a la que menos. A secas, todas las que vigilas. Necesita 35 días seguidos de precios |
| `/awesome bitcoin` | El oscilador de Bill Williams: la media de 5 días del centro de cada vela (entre el máximo y el mínimo) menos la de 34, en dinero y en % del precio, con las últimas 10 barras en verde si crecen y en rojo si menguan. Dice si hoy ha cruzado el cero y cuántos días lleva la barra del mismo color. Necesita 35 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/ao` |
| `/regresion bitcoin 90d` | La recta que mejor sigue el precio en el tramo (sin tramo, 30 días), con lo que sube o baja al día y al mes, dónde la pone hoy y su canal a dos desviaciones a cada lado. Dice si está pegada a la recta, por la parte alta o baja del canal, o fuera de él, y lo bien que la sigue el precio, de 0 a 100. Necesita 10 días con precio. A secas, la primera que vigilas. También `/recta` |
| `/dpo bitcoin` | El oscilador sin tendencia: cada día contra la media de los 21 de su alrededor (diez antes y diez después), para quitar la tendencia y ver los ciclos cortos. Dice cuánto duran de media, cuántos ha visto y, si se repiten, en cuántos días tocaría el siguiente arranque. Llega con 10 días de retraso. Necesita 40 días seguidos de precios. A secas, la primera que vigilas |
| `/ultimate bitcoin` | El oscilador definitivo de Williams: dónde cierra cada día dentro de lo que se mueve, en 7, 14 y 28 días a la vez, con la semana pesando cuatro veces y el mes una, para que no le engañe un tirón. De 0 a 100, en sobrecompra por encima de 70 y en sobreventa por debajo de 30, con el de ayer y cada tramo por separado. Necesita 30 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/uo` |
| `/fuerza bitcoin` | El índice de fuerza de Elder: lo que cambia el precio cada día pesando más los días de más volumen, de fondo (13 días) y estos días (2), en % al día. Dice si empujan los que compran o los que venden, y si es un respiro dentro de una subida o un rebote dentro de una bajada. Lo divido por el volumen medio, que en dinero no se lee. Necesita 27 días seguidos con volumen. A secas, la primera que vigilas. También `/force` |
| `/masa bitcoin` | El índice de masa de Dorsey: compara lo que se mueve cada día con lo que se movía antes, sumando 25 días. Si pasa de 27 y vuelve por debajo de 26,5 (el «bulto»), avisa de que la tendencia puede darse la vuelta, con la subida o bajada que llevaba; no dice hacia dónde. Necesita 41 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/mass` |
| `/hull bitcoin` | La media de Hull de 20 días: pesa más los últimos días y corrige lo que se retrasa, así que va casi pegada al precio y gira antes que la normal. Dice a cuánto está, si sube o baja y si hoy ha girado, al lado de la media normal de 20 días. Necesita 25 días seguidos de precios. A secas, la primera que vigilas. También `/hma` |
| `/kama bitcoin` | La media adaptativa de Kaufman: mira cuánto ha avanzado el precio en 10 días contra todo lo que ha subido y bajado por el camino (la eficiencia, de 0 a 100). Cuanto más recto va, más deprisa le sigue la media; a tirones, se queda quieta. Dice a cuánto está, si sube, baja o está quieta, y lo lejos que va el precio. Necesita 40 días seguidos de precios. A secas, la primera que vigilas. También `/kaufman` |
| `/zigzag bitcoin 90d 5%` | Los giros de verdad del precio: une los techos y los suelos de cada vez que se ha dado la vuelta más de un 5 % (o el % que pongas, del 1 al 50), sin hacer caso de los tirones pequeños, con su gráfica. Dice cuántas subidas y bajadas ha habido, cuánto suben y bajan de media y en cuántos días, los últimos giros y a qué precio daría por bueno el último techo o suelo. Con los cierres de cada día; 90 días si no pones tramo. A secas, la primera que vigilas. También `/zz` |
| `/coppock bitcoin` | La curva de Coppock: suma lo que ha cambiado el precio en 14 y en 11 días y lo suaviza en 10, pesando más los últimos. La señal es cuando gira hacia arriba estando por debajo de cero: una bajada larga que puede estar acabando. Si gira hacia abajo por encima de cero, avisa de que la subida pierde fuerza. Coppock la hizo con meses; aquí va con días, que no se guarda tanto. Necesita 26 días seguidos de precios. A secas, la primera que vigilas. También `/copock` |
| `/fisher bitcoin` | La transformada de Fisher de Ehlers: mira dónde cae el precio (el punto medio de cada día) entre lo más alto y lo más bajo de 10 días y lo estira, para que los extremos se vean claros. Más allá de ±1,5 está estirado y suele darse la vuelta pronto. La señal es cuando se da la vuelta (cruza la de ayer), y cuenta más si gira desde muy arriba o muy abajo. Necesita 30 días seguidos de precios. A secas, la primera que vigilas. También `/ehlers` |
| `/klinger bitcoin` | El oscilador de volumen de Klinger: pesa lo negociado cada día por lo que se mueve el precio y hacia dónde, y compara la media de 34 días con la de 55. Por encima de cero, el volumen va más en los días de subida; por debajo, en los de bajada. Dice si hoy ha cruzado su señal (la media de 13) y avisa si va por el otro lado de ella, que el empuje se acaba. Lo divido por el volumen medio, que en unidades no se lee. Necesita 69 días seguidos con volumen, con varios precios cada día. A secas, la primera que vigilas. También `/kvo` |
| `/mcginley bitcoin` | La media dinámica de McGinley de 14 días: cambia de velocidad sola según lo lejos que va el precio. Con el precio por encima frena, para no salirse con cada tirón, y con el precio por debajo corre, para no quedarse atrás en las caídas. Dice a cuánto está al lado de la media normal de 14 días, si sube o baja, lo lejos que va el precio y si hoy la ha cruzado. Necesita 40 días seguidos de precios. A secas, la primera que vigilas. También `/mgd` |
| `/qstick bitcoin` | El Qstick de Chande: la media de 14 días de lo que va de la apertura al cierre de cada día, en %. No cuenta cuántas velas verdes hay, sino cuánto pesan: por encima de cero mandan las verdes y por debajo las rojas. Dice cuántas hubo de cada color y si hoy ha cruzado el cero. La de hoy va hasta ahora. Necesita 15 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/velasverdes` |
| `/stc bitcoin` | El ciclo de tendencia de Schaff: el MACD de 23 y 50 días pasado dos veces por un estocástico de 10, así que va de 0 a 100 y gira antes que el MACD. Por encima de 75 el ciclo va de subida y por debajo de 25, de bajada; la señal es cuando sale de uno de los dos. Pasa mucho tiempo pegado a los extremos, y eso es normal. Necesita 71 días seguidos de precios. A secas, la primera que vigilas. También `/schaff` |
| `/pvt bitcoin` | El precio por volumen de 30 días: suma lo que cambia el precio cada día, pesando más los días de más volumen, y lo compara con la suma sin pesar. Si da más, las subidas llevan más dinero que las bajadas; si da menos, al revés. Dice si el volumen acompaña, si sube sin fuerza o si baja pero se compra, con la rayita del acumulado. Como `/obv`, pero cuenta cuánto se mueve cada día y no solo hacia dónde. Necesita 31 días seguidos con volumen. A secas, la primera que vigilas. También `/preciovolumen` |
| `/eom bitcoin` | La facilidad de movimiento de Arms: la media de 14 días de lo que se mueve el centro de cada día, por lo ancho que fue y entre lo que se negoció. Positiva, sube; negativa, baja. Lo compara con lo normal de los últimos 60 días: un cuarto más lejos de cero es que se mueve con poco volumen (nadie le pone freno), y un cuarto menos, que le cuesta. Dice también si hoy ha cruzado el cero. Necesita 16 días seguidos con volumen, con varios precios cada día. A secas, la primera que vigilas. También `/emv` |
| `/rvi bitcoin` | El índice de vigor relativo: compara lo que va de la apertura al cierre de cada día con lo que va de lo más bajo a lo más alto, en 10 días, de -1 a 1. En las subidas sanas suele cerrar arriba y en las bajadas abajo; si deja de hacerlo, se cansa. Dice qué parte del recorrido acaba en subida o en bajada y si hoy ha cruzado su señal (su media de cuatro días). Necesita 17 días seguidos de precios, con varios cada día. A secas, la primera que vigilas. También `/vigor` |
| `/tema bitcoin` | La media triple de Mulloy de 20 días: tres medias exponenciales una encima de otra, combinadas para quitarles el retraso. En línea recta va justo en el precio, mientras la normal se queda unos días detrás. Dice a cuánto está al lado de la exponencial normal, si sube o baja, lo lejos que va el precio de cada una y si hoy la ha cruzado. Gira antes, pero se deja engañar más por un tirón. Necesita 59 días seguidos de precios. A secas, la primera que vigilas. También `/triple` |
| `/impulso bitcoin` | El sistema de impulso de Elder: cada día es verde si suben a la vez la media exponencial de 13 días y el histograma del MACD, rojo si bajan las dos y azul si no se ponen de acuerdo. Saca el color de hoy, la tira de los últimos 10 días, si hoy ha cambiado o cuántos lleva igual. No dice cuándo comprar, sino cuándo no ir contra corriente: en rojo no se compra y en verde no se vende. Necesita 35 días seguidos de precios. A secas, la primera que vigilas. También `/impulse` |
| `/chandelier bitcoin` | La salida chandelier de LeBeau: un stop a lo más alto de los últimos 22 días menos tres veces lo que se mueve en un día normal (el ATR de 22 días). Sube cuando el precio marca máximos, así que va dejando atrás el stop sin que lo salte el meneo de cada día. Dice dónde está, lo que le queda de caída para tocarlo, si ha subido desde ayer y si hoy lo ha perdido; si va por debajo, el de quien apuesta a la baja (lo más bajo más tres ATR). Si el stop baja, lo normal es quedarse con el de antes. Necesita 24 días seguidos de precios. A secas, la primera que vigilas. También `/candelabro` |
| `/alligator bitcoin` | El caimán de Bill Williams: tres medias suavizadas del centro de cada día (entre lo más alto y lo más bajo), la mandíbula de 13 días adelantada 8, los dientes de 8 adelantada 5 y los labios de 5 adelantada 3. Si van enredadas (o a menos de un 0,5 % unas de otras), el mercado duerme y no hay tendencia; si se abren en orden, come hacia arriba o hacia abajo. Dice cómo está, las tres líneas, si hoy se ha despertado o cuántos días lleva así y lo abierta que tiene la boca. Necesita 21 días seguidos de precios. A secas, la primera que vigilas. También `/caiman` |
| `/connors bitcoin` | El RSI de Connors, para movimientos de pocos días: la media de tres cosas de 0 a 100, el RSI de 3 días, el RSI de 2 días de la racha (cuántos días seguidos lleva subiendo o bajando) y a cuántos de los últimos 60 días les fue peor que a hoy. Por encima de 90 suele aflojar y por debajo de 10, rebotar. Dice el de hoy, el de ayer y cada parte. Connors compara con 100 días; aquí son 60 para que salga con los 90 que guarda el bot. Necesita 63 días seguidos de precios. A secas, la primera que vigilas. También `/crsi` |
| `/fractales bitcoin` | Los fractales de Bill Williams de los últimos 60 días: un techo es el día más alto entre los dos de antes y los dos de después, y un suelo, el más bajo. Dice el último de cada uno, cuándo fue y lo lejos que está del precio, y si el precio ha roto el techo (señal de compra para Williams) o perdido el suelo (de venta). Un techo o un suelo no se sabe hasta dos días después. Necesita 5 días seguidos de precios. A secas, la primera que vigilas. También `/fractal` |
| `/pmo bitcoin` | El oscilador de momento de DecisionPoint (Carl Swenlin): lo que cambia el precio cada día, en %, suavizado dos veces (a 35 y a 20 días) y por 10, con su señal de 10 días. Subiendo un 1 % al día se queda en 10. Dice el de hoy y el de ayer, si está por encima o por debajo de cero, si va a más o a menos y si hoy ha cruzado su señal, que es lo que más cuenta. Necesita 65 días seguidos de precios. A secas, la primera que vigilas. También `/decisionpoint` |
| `/nvi bitcoin` | El índice de volumen negativo de Fosback, de 60 días: solo suma lo que hace el precio los días que se negocia menos que el anterior, que se dice que son los de quien sabe lo que hace. Al lado, lo mismo con los días de más volumen (el índice de volumen positivo) y lo que ha hecho todo el tramo. Si va por encima de su media, los días tranquilos van a más, y para Fosback es buena señal. Él usa la media de un año; aquí es de 30 días, que es lo que da lo guardado. Necesita 61 días seguidos con volumen. A secas, la primera que vigilas. También `/pvi` |
| `/laguerre bitcoin` | El RSI de Laguerre de John Ehlers: un RSI que en vez de medias usa un filtro de Laguerre (gamma 0,5), así que reacciona casi tan rápido como el precio y apenas tiembla. De 0 a 100: por encima de 80, sobrecompra, y por debajo de 20, sobreventa. Con tendencia se pega a 100 o a 0 días seguidos; lo que cuenta es cuando sale, y dice si hoy ha salido de una de las dos. Con la rayita de las dos últimas semanas. Necesita 20 días seguidos de precios. A secas, la primera que vigilas. También `/lrsi` |
| `/zlema bitcoin` | La media exponencial sin retraso de Ehlers y Way, de 20 días: antes de hacer la media, a cada precio le suma lo que ha cambiado en 9 días, que es lo que se queda atrás una exponencial normal. Dice a cuánto está al lado de la normal, si sube o baja, lo lejos que va el precio de cada una y si hoy la ha cruzado. Gira casi a la vez que el precio, pero con un tirón se pasa de largo. Necesita 30 días seguidos de precios. A secas, la primera que vigilas. También `/sinretraso` |
| `/guppy bitcoin` | Las doce medias de Daryl Guppy: seis exponenciales rápidas (de 3 a 15 días), las de quien entra y sale, y seis lentas (de 30 a 60), las de quien aguanta. Dice entre qué precios va cada grupo, si todas las rápidas van por encima de las lentas (al alza), por debajo (a la baja) o enredadas (sin tendencia), lo que hay entre los dos grupos y si se separan o se acercan, y si las lentas se abren, que es que quien aguanta lo tiene claro. Avisa el día que las rápidas se despegan. Necesita 61 días seguidos de precios. A secas, la primera que vigilas. También `/gmma` |
| `/acelerador bitcoin` | El oscilador acelerador de Bill Williams: el de `/awesome` menos su media de 5 días, en dinero y en % del precio, con las últimas 10 barras en verde si crecen y en rojo si menguan. Dice si el impulso coge o pierde fuerza, cuántos días lleva así, si hoy ha cruzado el cero y si se da lo que Williams buscaba para entrar: dos barras del mismo color del lado de cero que les toca, o tres si van contra él. Cambia antes que el impulso, y el impulso antes que el precio. Necesita 39 días seguidos de precios. A secas, la primera que vigilas. También `/ac` |
| `/bop bitcoin` | El balance de poder de Igor Livshin: lo que va de la apertura al cierre de cada día entre lo que va de lo más bajo a lo más alto, de -1 (abre arriba y cierra en lo más bajo) a +1, y su media de 14 días. Dice quién manda, compradores o vendedores (entre -0,05 y +0,05, ninguno), cuántos días de los 14 ha ganado cada uno, cómo va hoy y si hoy han pasado a mandar otros. Con los días de aquí, de medianoche a medianoche. Necesita 15 días seguidos de precios. A secas, la primera que vigilas. También `/balance` |
| `/vidya bitcoin` | La media dinámica de Tushar Chande, de 20 días: una exponencial que cada día da más o menos paso al precio según el oscilador de Chande de 9 días. Si todo son subidas (o bajadas) corre como la normal; si sube y baja a partes iguales, casi no se mueve. Dice a cuánto está al lado de la normal, si sube, baja o está quieta, lo lejos que va el precio de cada una, a qué velocidad va hoy (de 0 a 100 %) y si hoy la ha cruzado. Necesita 31 días seguidos de precios. A secas, la primera que vigilas |
| `/t3 bitcoin` | La media T3 de Tim Tillson: seis exponenciales de 5 días encadenadas y combinadas con su «factor de volumen» de 0,7, para que salga suave sin quedarse atrás. En línea recta va 1,8 días por detrás, menos que la exponencial de 5. Dice a cuánto está al lado de esa exponencial, si sube o baja, si hoy ha girado (que es como se usa: por el color de la línea), lo lejos que va el precio y si hoy la ha cruzado. Necesita 27 días seguidos de precios. A secas, la primera que vigilas. También `/tillson` |
| `/rwi bitcoin` | El índice de paseo aleatorio de Michael Poulos: lo que ha subido (de lo más bajo de hace n días a lo más alto de hoy) y lo que ha bajado, contra lo que se alejaría al azar, que es lo que se mueve al día (el ATR) por la raíz de n. Mira de 2 a 14 días atrás y se queda con el que más se aleja. Por encima de 1 se ha movido más que el azar: hay tendencia. Dice los dos, cuál gana, en cuántos días y si hoy ha cambiado. Necesita 16 días seguidos de precios. A secas, la primera que vigilas. También `/poulos` |
| `/sobres bitcoin 5` | Las envolventes: la media de 20 días y dos rayas a un tanto por ciento por encima y por debajo (sin decirlo, un 5 %; hasta un 50 %). Dice dónde está cada raya, si el precio va dentro o se sale y cuánto le falta, si hoy se ha salido o ha vuelto a entrar, y cuántos de los últimos 60 días cerró fuera por cada lado, para ver si el % le va a esa cripto: si se sale uno de cada tres días o más, te propone el doble, y si no se sale nunca, la mitad. Necesita 21 días seguidos de precios. A secas, la primera que vigilas. También `/envolventes` |
| `/vhf bitcoin` | El filtro vertical horizontal de Adam White, de 28 días: lo que va del cierre más bajo al más alto entre todo lo que ha subido y bajado cada día, de 0 (ida y vuelta) a 1 (en línea recta). Lo que cuenta es hacia dónde va: si sube contra hace una semana, la tendencia va a más; si baja, se apaga. Dice el de hoy y el de hace una semana y lo que ha hecho el precio en esos 28 días. Para ver si va de lado ahora mismo, `/lateral`. Necesita 36 días seguidos de precios. A secas, la primera que vigilas. También `/white` |
| `/cog bitcoin` | El centro de gravedad de John Ehlers, de 10 días: dónde cae el peso de los últimos cierres, en días. Aquí va centrado en cero: positivo si lo reciente vale más que lo de antes. Se compara con el de ayer, que hace de señal: si hoy lo pasa hacia arriba o hacia abajo, ha girado, casi sin retraso. Dice el de hoy y la señal, hacia dónde va, cuántos días lleva así y si hoy ha girado. Gira con cada tirón, así que conviene mirarlo junto a una media. Necesita 12 días seguidos de precios. A secas, la primera que vigilas. También `/gravedad` |
| `/td bitcoin` | La cuenta de Tom DeMark, la primera parte de su TD Sequential: cuántos cierres seguidos lleva por debajo (o por encima) del de cuatro días antes. Al llegar a nueve, el tramo se suele agotar: a la baja, posible suelo; al alza, posible techo. Dice por cuál va, cuántos le faltan si está a dos o menos, y el último nueve que hizo, cuándo, a qué precio y lo que se ha movido desde entonces. Cerrar igual que hace cuatro días corta la cuenta, y pasado el nueve vuelve a empezar. Necesita 13 días seguidos de precios. A secas, la primera que vigilas. También `/demark` |
| `/blau bitcoin` | El SMI, el índice de momento estocástico de William Blau (`/smi` ya es el salario mínimo de `/sueldo`): como `/estocastico`, pero mide lo lejos que cierra del centro de lo que se ha movido en 10 días (no desde lo más bajo) y lo suaviza dos veces con medias de 3, así que da menos saltos. Va de -100 a +100: por encima de +40 está caro para estos días y por debajo de -40, barato. Dice el de hoy, el de ayer y su señal (su media de 3 días), entre qué precios se ha movido, y si hoy ha cruzado la señal. Necesita 17 días seguidos de precios. A secas, la primera que vigilas. También `/smiblau` |
| `/alma bitcoin` | La media de Arnaud Legoux, de 9 días: pesa cada día con una campana corrida hacia los últimos (centrada al 85 % del tramo), así que casi no cuenta lo de hace una semana y lo de hoy no lo es todo. Va suave y se queda poco atrás: día y medio, frente a los cuatro de la media simple de 9 días. Dice a cuánto está al lado de la simple, si sube o baja, lo lejos que va el precio de cada una y si hoy la ha cruzado. Necesita 10 días seguidos de precios. A secas, la primera que vigilas. También `/legoux` |
| `/frama bitcoin` | La media fractal de John Ehlers, de 16 días: mira si los últimos días van en línea recta o llenan todo el hueco entre lo más alto y lo más bajo (la dimensión fractal, de 1 a 2), y según eso cuenta más o menos el precio de hoy. En tendencia corre detrás del precio; de lado casi no se mueve, así que da menos señales falsas. Dice a cuánto está, la dimensión, cuánto cuenta el precio de hoy, si sube o baja, lo lejos que va el precio y si hoy la ha cruzado. Necesita 32 días seguidos de precios. A secas, la primera que vigilas. También `/mediafractal` |
| `/pgo bitcoin` | El «Pretty Good Oscillator» de Mark Johnson: lo que se separa el precio de su media de 14 días, contado en días normales de movimiento (el ATR de 14 días). Si pasa de +3 o de -3 se ha escapado más de lo que explica el meneo de cada día, que es arrancar; volver a cero es que el tirón se acabó. Dice el de hoy y el de ayer, la media, lo que se mueve en un día normal, y si hoy ha salido o ha vuelto a cero. Necesita 16 días seguidos de precios. A secas, la primera que vigilas. También `/prettygood` |
| `/vwma bitcoin` | La media de 20 días pesando cada día por lo que se negoció, junto a la media normal de los mismos días. Si la de volumen va por encima, se negocia más cuando está caro: el volumen va con las subidas; si va por debajo, con las bajadas. Dice las dos, lo que se separan, lo lejos que va el precio y si hoy la ha cruzado. El volumen es el de CoinGecko, que se guarda al consultar los precios. Necesita 21 días seguidos con precio y volumen. A secas, la primera que vigilas. También `/mediavolumen` |
| `/ift bitcoin` | La transformada de Fisher inversa del RSI, de John Ehlers: coge el RSI de 5 días, lo suaviza con una media ponderada de 9 y lo aprieta entre -1 y +1, así que pasa poco tiempo en medio y los giros se ven claros. Volver por encima de -0,5 es su señal de compra y caer por debajo de +0,5, la de venta. Dice el de hoy y el de ayer, el RSI de 5 días y si hoy da señal. Para el giro del precio estirado, `/fisher`. Necesita 15 días seguidos de precios. A secas, la primera que vigilas. También `/fisherinversa` |
| `/ravi bitcoin` | El RAVI de Tushar Chande: lo que se separa la media de 7 días de la de 65, en % de la larga. Por encima de un 3 % hay tendencia (al alza si la corta va arriba, a la baja si va abajo); por debajo, va de lado. Dice el de hoy y el de hace una semana, para ver si la tendencia va a más o se apaga, y a cuánto está cada media. No dice si conviene comprar, sino si hay tendencia de verdad. Necesita 72 días seguidos de precios. A secas, la primera que vigilas. También `/rangeaction` |
| `/disparidad bitcoin` | El índice de disparidad de Steve Nison: lo que se separa el precio de su media de 14 días, en %. En vez de una raya fija como `/sobres`, lo compara con lo lejos que se ha ido esa misma cripto en lo guardado (hasta 90 días): si solo uno de cada diez días se fue más lejos, está estirado. Dice el de hoy y el de ayer, la media, lo más lejos que ha ido por arriba y por abajo, y si hoy ha cruzado su media. Necesita 15 días seguidos de precios, y para decir si está estirado, 30. A secas, la primera que vigilas. También `/nison` |
| `/wavetrend bitcoin` | El WaveTrend de LazyBear, de los más usados en cripto: mira lo que se separa el precio típico del día (lo más alto, lo más bajo y el cierre) de su media de 10 días, lo suaviza con una de 21 y le pone al lado su media de 4 como señal. Por encima de 60 se ha ido muy arriba y por debajo de -60, muy abajo. Lo que cuenta es el cruce: la rápida pasando por encima de la señal por debajo de -53 es su compra, y por debajo de la señal por encima de 53, su venta; cerca del cero, un cruce dice poco. Dice las dos líneas, las de ayer y si hoy se han cruzado. Necesita 43 días seguidos de precios. A secas, la primera que vigilas. También `/wt` |
| `/qqe bitcoin` | El QQE (Quantitative Qualitative Estimation): el RSI de 14 días suavizado con una media de 5, y una línea que lo sigue de lejos, a 4,236 veces lo que suele moverse ese RSI. Mientras va al alza, la línea va debajo y solo sube; para darse la vuelta, el RSI la tiene que cruzar, así que da muchas menos señales falsas que mirar el RSI a pelo. Dice el RSI suavizado, el de ayer, dónde está la línea, si va al alza o a la baja, cuántos días lleva así y si hoy ha girado. Por encima de 50, el RSI va del lado de las subidas. Necesita 60 días seguidos de precios. A secas, la primera que vigilas. También `/rsisuave` |
| `/demarker bitcoin` | El DeMarker de Tom DeMark: en los últimos 14 días, suma lo que cada techo ha pasado al de antes y lo que cada suelo ha caído por debajo del de antes, y mira qué parte es de los techos, de 0 a 1. Por encima de 0,7 es sobrecompra y por debajo de 0,3, sobreventa. A diferencia del RSI, no mira los cierres, sino lo alto y lo bajo de cada día. Dice el de hoy y el de ayer, cuántos días han hecho techo nuevo y cuántos suelo nuevo, y si hoy ha salido de una zona. Necesita 16 días seguidos de precios. A secas, la primera que vigilas. También `/dem` |
| `/kdj bitcoin` | El KDJ, el estocástico que sale en las webs chinas y en muchos exchanges: dónde cierra cada día entre lo más alto y lo más bajo de 9 días, suavizado en la K, la K suavizada en la D, y la J, que es tres veces la K menos dos la D. La J se adelanta y se sale de 0 a 100: por encima de 100 se ha estirado arriba y por debajo de 0, abajo. Que la K cruce la D hacia arriba es el cruce de oro, y hacia abajo, el de la muerte; cuentan más si pasan por debajo de 20 o por encima de 80. Dice las tres, el techo y el suelo de 9 días y si hoy se han cruzado. Necesita 19 días seguidos de precios. A secas, la primera que vigilas |
| `/pfe bitcoin` | La eficiencia fractal polarizada de Hannula: compara la línea recta entre el precio de hace 10 días y el de hoy con el camino que ha hecho día a día. Si son casi lo mismo, va recto; si ha dado muchas vueltas para llegar, va a tirones. Va de -100 a 100 con el signo de hacia dónde, suavizada con una media de 5: más allá de 50 va bastante recto, y cerca de cero, sin rumbo. Lo mide en % para que dé lo mismo en bitcoin que en una de céntimos. Dice la de hoy y la de ayer, si va a más o a menos, y lo que se ha movido en los 10 días. Necesita 16 días seguidos de precios. A secas, la primera que vigilas. También `/eficiencia` |
| `/pvo bitcoin` | El oscilador de volumen en %: como el MACD, pero con lo negociado en vez del precio. Lo que va la media de 12 días del volumen por encima de la de 26, en %, con su media de 9 como señal. Por encima de cero, el volumen crece; por debajo, se apaga. Lo junta con lo que ha hecho el precio en dos semanas: una subida con el volumen creciendo tiene a más gente detrás que una con el volumen apagándose. Dice el de hoy, el de ayer, la señal y si hoy la ha cruzado. El volumen es el de CoinGecko, que se guarda al consultar los precios. Necesita 35 días seguidos con precio y volumen. A secas, la primera que vigilas. También `/osciladorvolumen` |
| `/rmi bitcoin` | El índice de momento relativo de Roger Altman: el RSI de 14 días, pero comparando cada día con el de hace 5 en vez de con el de ayer. Así, un día malo en medio de una subida no le resta, y en tendencia se queda más arriba (o más abajo) que el RSI. Por encima de 70 es sobrecompra y por debajo de 30, sobreventa. Dice el de hoy, el de ayer, el RSI normal para compararlo, lo que ha hecho el precio en 5 días y si hoy ha salido de una zona. Necesita 20 días seguidos de precios. A secas, la primera que vigilas. También `/momentorelativo` |
| `/kst bitcoin` | El Know Sure Thing de Pring: junta lo que ha subido o bajado en 10, 15, 20 y 30 días, suavizado y pesando más lo largo, para ver el giro de fondo sin hacer caso de cada tirón. Dice si está por encima o por debajo de cero y si hoy ha cruzado su señal de 9 días. Necesita 54 días seguidos de precios. A secas, la primera que vigilas. También `/pring` |
| `/chande bitcoin` | El oscilador de momento de Chande de 14 días: suma lo que sube en los días de subida y lo que baja en los de bajada y los compara, de -100 a +100. Como el RSI pero sin suavizar, así que reacciona antes; en sobrecompra por encima de +50 y en sobreventa por debajo de -50, con el de ayer y cuántos días subió y bajó. Necesita 16 días seguidos de precios. A secas, la primera que vigilas. También `/cmo` |
| `/hurst bitcoin` | Si suele seguir la tendencia (tras subir, sigue subiendo) o volver a donde estaba (tras un tirón, lo deshace), con el exponente de Hurst de los últimos 180 días: por encima de 0,58 sigue, por debajo de 0,40 vuelve y en medio va al azar. Los cortes son más anchos que los de los libros porque con pocos meses el número baila. A secas, la primera que vigilas. Necesita 80 días seguidos guardados y no gasta consultas |
| `/donchian bitcoin` | El canal de Donchian: lo más alto y lo más bajo de los 20 días de antes de hoy, lo ancho que es y dónde está el precio dentro, o si lo rompe por arriba o por abajo, que era la señal de las «tortugas». A secas, la primera que vigilas. Necesita 21 días seguidos guardados y no gasta consultas |
| `/aroon bitcoin` | Cuánto hace del último máximo y del último mínimo de 25 días, con el Aroon de cada lado (100 si es de hoy, 0 si es de hace 25), y si manda la subida, la bajada o ninguna. A secas, la primera que vigilas. Necesita 26 días seguidos guardados y no gasta consultas |
| `/ichimoku bitcoin` | La nube de Ichimoku con los 9, 26 y 52 días de siempre: si el precio va por encima, dentro o por debajo, y cuántas de las cuatro señales van a favor de subir (el precio contra la nube, la línea rápida contra la lenta, el precio contra el de hace 26 días y el color de la nube que viene). A secas, la primera que vigilas. Necesita 78 días seguidos guardados y no gasta consultas |
| `/cci bitcoin` | El CCI de 20 días: cuánto se aparta el precio de su media, contado en lo que se suele apartar (el precio típico de cada día, con el alto, el bajo y el cierre). Casi tres de cada cuatro días está entre -100 y +100; por encima empuja hacia arriba y por debajo, hacia abajo, y de ±200 para fuera es raro. Te dice también si hoy ha cruzado el +100 o el -100. A secas, la primera que vigilas. Necesita 21 días seguidos guardados y no gasta consultas |
| `/williams bitcoin` | El %R de Williams de 14 días: de 0 si cierra en lo más alto de esas dos semanas a -100 si cierra en lo más bajo, con una barrita. Por encima de -20 es sobrecompra y por debajo de -80, sobreventa, y te dice si acaba de salir de una de las dos, que es la señal que miran los que lo usan. A secas, la primera que vigilas. Necesita 15 días seguidos guardados y no gasta consultas |
| `/sar bitcoin` | El Parabolic SAR de Wilder: si va subiendo o bajando, a qué precio se daría la vuelta mañana y cuánto le falta, cuándo giró la última vez y lo más alto (o bajo) desde entonces. El stop se acerca cada día al precio, más deprisa cuanto más dura la tendencia, así que sirve de stop que sube solo; con un botón te pones la `/alerta` a ese precio. A secas, la primera que vigilas. Necesita 20 días seguidos guardados y no gasta consultas. También `/parabolico` |
| `/keltner bitcoin` | El canal de Keltner: la media exponencial de 20 días y dos veces lo que se mueve al día (el ATR de 10) a cada lado, y si el precio está dentro o se sale con fuerza. Debajo, si está «apretada»: las bandas de Bollinger caben dentro del canal, que es el squeeze de los de bolsa; cuántos días lleva así y si se acaba de soltar, que suele ir antes de un movimiento fuerte. A secas, la primera que vigilas. Necesita 31 días seguidos guardados y no gasta consultas |
| `/fibonacci btc 90d` | Los niveles de Fibonacci entre el máximo y el mínimo del tramo (23,6%, 38,2%, 50%, 61,8% y 78,6%): si venía subiendo, hasta dónde podría corregir; si venía bajando, hasta dónde podría rebotar. Marca dónde está ahora y el nivel más cerca por debajo y por encima. Sin tramo, 90 días. Sale de lo guardado y no gasta consultas. También `/fibo` y `/retroceso` |
| `/caida bitcoin 30d` | Cuánto ha bajado desde el máximo del tramo y cuál fue su peor caída, de qué precio a cuál y cuánto tardó en volver (sin tramo, 30 días). Con `/caida cartera`, lo mismo con lo que vale tu cartera entera. Sale de lo guardado y no gasta consultas |
| `/caidas btc 10%` | Todas las veces que ha caído un 10 % o más desde un máximo: lo hondo que fue, de qué día a qué día y cuánto tardó en volver a ese precio, con lo que suele tardar (la mediana). Si está en una ahora, sale en rojo con lo que le falta. `/caida` solo dice la peor. Sin porcentaje, un 10 %; sin tramo, todo lo guardado; a secas, la primera que vigilas, y con `/caidas cartera`, todo lo que tienes. No gasta consultas. También `/recuperacion` |
| `/ulcer bitcoin 90d` | El índice de úlcera: cuánto han dolido las caídas, contando lo hondas que fueron y lo que tardaron en volver, no solo la peor. Con la peor caída y qué parte de los días cerró por debajo de su máximo. Va con el cierre de cada día y necesita 7. Con `/ulcer cartera`, el de tu cartera. A secas, 90 días de la primera que vigilas. También `/úlcera` |
| `/backtest btc 20%` | Qué habría pasado si hubieras vendido cada vez que subía un 20% y recomprado cada vez que bajaba un 20% desde la última operación, contra no tocar nada. Empieza con 1.000 € y usa los precios que tiene guardados, 90 días si no le dices otro tramo (`/backtest btc 15% 30d`). Te dice también dónde tocaría la próxima. Sin comisiones ni impuestos |
| `/sube bitcoin 30d` | Lo contrario: cuánto ha subido desde el mínimo del tramo y cuál fue su mejor subida, de qué precio a cuál (sin tramo, 30 días). También con `/minimo`. Sale de lo guardado y no gasta consultas |
| `/comparar btc eth sol 7d` | Qué tal le ha ido a cada una en ese tramo, de la mejor a la peor (sin tramo, 7 días; sin criptos, las que vigilas). Con una gráfica de todas juntas, empezando en el mismo punto para que un BTC de 60.000 y un DOGE de céntimos se puedan comparar. Con `/comparar cartera btc eth`, lo que tienes va como una línea más, en % y con las cantidades de hoy (`/comparar cartera` la pone contra las que vigilas). Con más de 6 va sin gráfica, que no se distinguirían las líneas |
| `/quieta` | La que menos se ha movido en las últimas 24 h de las que vigilas, del mínimo al máximo, y debajo las demás. Sale de lo guardado y no gasta consultas |
| `/correlacion btc eth 30d` | Si dos criptos suben y bajan a la vez (de -1 a +1), para saber si tu cartera está repartida de verdad (sin tramo, 30 días; sin criptos, las dos primeras que vigilas). Sale de lo guardado y no gasta consultas |
| `/beta sol` | Cuánto se mueve una cripto cuando bitcoin se mueve un 1 % (su beta) y cuánto caería de media si bitcoin cae un 10 %, con la correlación al lado: si van poco juntas, avisa de que la beta dice poco. Sin tramo, 90 días (`/beta sol 30d`, otro). A secas, todas las que vigilas o tienes, de la que más se mueve a la que menos. Necesita 14 días guardados de las dos y no gasta consultas |
| `/correlacion todas` | Todas contra todas, las que vigilas y las de tu cartera (hasta 8), en una imagen con un color por casilla: naranja las que van juntas y azul las que van al revés. Debajo, la pareja que más y la que menos, y la media: si pasa de +0,7, tenerlas todas reparte poco el riesgo. Con `90d` al final, otro tramo |
| `/juntas btc eth` | Te avisa una vez cuando dos criptos que siempre van a la vez llevan 10 días cada una por su lado (su correlación baja de 0,3), con lo que se ha movido cada una. Suele ser que a una le pasa algo. No repite hasta que vuelven a ir juntas. Las dos tienen que estar vigiladas o en la cartera; si en el mes ya no van juntas, te lo dice y no la pone. A secas, las que miras; con `no` al final, la quita |
| `/ratio eth btc 30d` | Cuánto vale una en la otra (1 ethereum = 0,03 bitcoin) y cuánto ha cambiado en ese tramo, con una gráfica en verde si sube o en rojo si baja y una raya donde empezó, el máximo, el mínimo y en qué punto del rango está. Si sube, a la primera le ha ido mejor (sin tramo, 30 días; sin criptos, las dos primeras que vigilas). Sale de lo guardado y no gasta consultas |
| `/convertir 0.05 bitcoin` | Cuánto es en euros al precio de ahora |
| `/convertir 500 eur solana` | Al revés: cuánta solana compras con 500 € (vale `500€`) |
| `/convertir 1 eth btc` | De una cripto a otra: cuánto bitcoin es 1 ethereum, y al revés |
| `/convertir 100000 sats` | En satoshis (cien millones son un bitcoin). Vale al revés, `/convertir 50 eur sats`, y entre criptos, `/convertir 1 eth sats` |
| `/si 1000 bitcoin 30d` | Cuánto tendrías hoy si hubieras metido 1.000 € hace 30 días (sin tramo, 30 días) |
| `/dca 50 bitcoin semanal 90d` | Lo mismo metiendo 50 € cada semana, con lo invertido y el precio medio. También `diario` o `mensual`; sin decirlo, semanal y 90 días |
| `/objetivo bitcoin 100000` | Cuánto valdría tu cartera si bitcoin llegara a ese precio, y cuánto ganarías sobre lo invertido. Vale `100k`, y también para ver una bajada |
| `/volver` | Lo que valdría tu cartera si cada cripto volviera a su máximo de 90 días, y si volviera a su mínimo, con lo que pone cada una, a qué precio y qué día fue. Con `/volver 30d`, los del tramo que digas, hasta un año. Las estables se quedan como están. Gasta una consulta. También `/maximos` |
| `/municion` | Lo que tienes guardado en estables (USDT, USDC o DAI), qué parte es de tu cartera y cuánto bitcoin comprarías con todo hoy y si cae un 10, un 20 o un 30 %, con el precio medio que te quedaría en cada caso. Con `/municion eth`, para comprar otra, la tengas o no. Gasta una consulta. También `/balas` |
| `/promediar btc 50000` | Cuánto comprar al precio de ahora, en cantidad y en dinero, para que tu precio medio baje a 50.000. Vale `50k`. Si ya te sale más barato, o si pides uno por debajo del precio de ahora (que comprando no se llega), te lo dice. Sin comisiones. También `/promedio` |
| `/posicion 1000 2% -10%` | Cuánto meter para no perder más de un 2 % de tus 1.000 si cae un 10 % y salta el stop: 200. Con la cripto delante, `/posicion btc 1000 2% -10%`, también cuánto bitcoin es y a qué precio poner el stop, y el stop puede ser un precio: `/posicion btc 1000 2% 58000`. Si el stop está tan cerca que puedes meterlo todo, te lo dice. Sin cripto no gasta consultas. También `/tamaño` |
| `/liquidacion btc x10` | A qué precio te liquidan una posición con apalancamiento, al precio de ahora o al de entrada que digas (`@60000`), en largo o en `corto`, y lo que le queda. Con `avisa` al final te pone una `/alerta` a tres cuartos del camino, que se quita como las otras. Va con margen aislado, un 0,4 % de mantenimiento (el de Binance para bitcoin) y sin comisiones ni funding, así que el de tu exchange puede salir un poco distinto. También `/liquidar` |
| `/apy eth 4%` | Cuánto ethereum tendrías dejando el de tu cartera en staking al 4 % al año, en 1, 3, 5 y 10 años, y lo que valdría al precio de hoy. Con `/apy 2 eth 4%`, de la cantidad que digas, y con `5a` (o `5 años`) al final, solo a esos años. El APY ya lleva el interés compuesto. Lo cobrado de verdad se apunta con `/recompensa`. También `/interés` |
| `/plan 10000 50 semanal` | Cuánto tardas en llegar a 10.000 metiendo 50 cada semana (también `diario` o `mensual`; sin decirlo, semanal), hacia qué mes y cuánto habrás metido. Cuenta lo que ya vale tu cartera. Con `8%` al final, suponiendo que dé eso al año, y cuánto pone ese interés. No gasta consultas si tiene los precios guardados. También `/ahorro` |
| `/retirar 200` | Lo contrario que `/plan`: cuánto te dura la cartera si sacas 200 cada mes (también `diario` o `semanal`), hasta qué mes, cuánto sacarías en total y cuánto tendrías que bajar para que te durara unos años más. Con `5%` al final, suponiendo que lo que queda dé eso al año. Sin contar Hacienda. No gasta consultas si tiene los precios guardados. También `/sacar` |
| `/meta 10000` | Cuánto le falta a tu cartera para llegar a esa cifra, en dinero y en %, con una barra de lo que llevas. Vale `10k`. Se queda guardada y te aviso una vez cuando llegue; `/meta` a secas te la enseña y `/meta no` la quita. También `/goal` |
| `/meta btc 0.1` | Lo mismo, pero en cantidad: lo que te falta para tener 0,1 bitcoin valga lo que valga, con la barra y lo que te costaría hoy. Una por cripto, y te aviso una vez al llegar. `/meta` a secas las enseña todas y `/meta btc no` quita esa |
| `/equilibrio` | A qué precio dejas de perder con cada cripto de tu cartera y cuánto le falta, de la que más lejos está a la que menos, y cuánto tendría que subir todo junto. Solo con las que dicen lo que te costaron |
| `/doble` | A qué precio tiene que llegar cada cripto de tu cartera para que dobles lo que metiste, cuánto le falta y cuánto tendría que subir todo junto. Solo con las que dicen lo que te costaron |
| `/gratis btc` | Cuánto vender para recuperar lo que metiste y que lo que te quede te salga gratis. Cuenta lo que ya sacaste con otras ventas (no lo que te costó lo que queda, que baja al vender) y las recompensas no, que no las pagaste. Con FIFO te dice lo de Hacienda y cuánto vender para sacar también eso, y un botón lleva a `/sivendo`. Si aún no llega, a qué precio, con un botón para ponerte la alerta. A secas, todas. También `/recuperar` |
| `/mitad` | Al revés que `/doble`: a qué precio perderías la mitad de lo que metiste en cada cripto y cuánto puede bajar hasta ahí, la que menos aguanta primero. Solo con las que dicen lo que te costaron |
| `/exportar bitcoin 30d` | Te manda un CSV con los precios guardados (sin tramo, 30 días) |
| `/exportar movimientos` | Te manda un CSV con todas tus compras y ventas, lo que ganaste en cada venta y tus notas |
| `/importar` | Apunta de golpe tus compras y ventas de Binance, Kraken o Coinbase. Mándale al bot el CSV como archivo: el de Binance sale en Órdenes → Historial de operaciones → Exportar; el de Kraken, exportando las operaciones (Trades), y si llega en un .zip, vale el trades.csv de dentro; el de Coinbase, en Perfil → Informes → Generar informe (el de transacciones). De Coinbase se salta lo que no es comprar o vender: los cambios entre criptos, los envíos y las recompensas. Te dice lo que ha leído y lo que se salta (lo que no es contra tu moneda, lo de margen, las criptos que no conoce) y solo apunta al pulsar Importar. Cada una lleva el exchange en la nota y la comisión dentro del importe. No apunta lo que ya tenías apuntado ni lo anterior a tu último movimiento |
| `/binance` | Lo que tienes de verdad en Binance contra lo apuntado en el bot: lo que está sin apuntar, lo que está apuntado y no aparece (puede estar en otro sitio) y lo que cuadra. Cuenta lo bloqueado en órdenes y Simple Earn flexible; futuros y staking bloqueado no. Necesita una clave de **solo lectura** en `BINANCE_API_KEY` y `BINANCE_API_SECRET` del `.env` (sin ella, te explica cómo crearla). El bot solo lee y nunca enseña la clave |
| `/backup` | Te manda un zip con la base de datos entera: precios, compras, ventas y alertas. También `/respaldo` |
| `/restaurar` | Vuelve a poner una copia sin entrar en el servidor: mándale al bot el zip de `/backup` (o reenvía el de la semana), te dice cuántas compras, alertas y precios trae y de cuándo es, y solo la pone al pulsar Restaurar. Antes comprueba que no esté dañada y aparta lo de ahora en `prices-antes.db`. Hasta 20 MB, que es lo que Telegram deja bajar a un bot |
| `/rellenar btc 90d` | Baja de CoinGecko los precios pasados que no tiene, para que `/rsi`, `/media`, `/racha` y compañía funcionen sin esperar semanas. Solo mete lo que falta, así que se puede repetir. Sin tramo, todo lo que quepa en `HISTORY_DAYS` (hasta un año); a secas, las que vigilas. Hasta 90 días viene un precio por hora y con más, uno al día. Gasta una consulta por cripto |
| `/mercado` | Lo que vale todo el mercado cripto, cómo va en 24 h y qué parte es de Bitcoin, Ethereum y las estables |
| `/dominancia` | Qué parte de todo el mercado es bitcoin y cuántos puntos ha ganado o perdido en 24 h, 7 y 30 días, para saber si el dinero se va a las altcoins o vuelve a bitcoin. Debajo, la parte de Ethereum, las estables y el resto. CoinGecko solo da la de ahora, así que en `--loop` guarda una foto al día (una consulta más al día) y compara con esas: los primeros días no tiene con qué. También `/altcoins` |
| `/dominancia 90d` | La gráfica de qué parte del mercado ha sido bitcoin en esos días, con cuántos puntos ha ganado o perdido, lo más alto y lo más bajo. Sale de las fotos que guarda una vez al día, así que no gasta consultas y necesita al menos 7. Un número suelto son días (`/dominancia 30`) |
| `/dominancia avisa 60` | Te avisa cuando bitcoin llega a ser esa parte del mercado, hacia arriba o hacia abajo según dónde esté al ponerlo. Lo mira con la foto que guarda una vez al día, así que no gasta consultas de más y te llega como mucho un día tarde. Avisa una vez y se quita solo. `/dominancia avisa no` lo quita antes |
| `/puesto solana` | En qué puesto va por tamaño de mercado. `/puesto` a secas, los avisos que tienes |
| `/puesto solana avisa 10` | Te avisa si entra en el top 10, o si sale, según dónde esté al ponerlo. Una por cripto, todas en una consulta cada 6 horas. Avisa una vez y se quita sola. `/puesto solana avisa no` lo quita antes |
| `/altseason` | Si es temporada de altcoins: cuántas de las 50 más grandes le han ganado a bitcoin en 30 días, de 0 a 100. Con 75 o más es temporada de altcoins y con 25 o menos, de bitcoin. Debajo, las tres que más y las tres que menos, y si alguna de las tuyas le gana. No cuenta estables, oro ni copias de otra (como WBTC o stETH). El índice de siempre mira 90 días, pero CoinGecko solo da 30 en esta consulta, así que este salta antes. Gasta una consulta. También `/temporada` |
| `/altseason avisa` | Te avisa cuando empieza la temporada de altcoins (75 o más) o la de bitcoin (25 o menos). Lo mira una vez al día (unas 30 consultas al mes) y avisa una vez cada vez que empieza: para volver a avisar tiene que alejarse 5. Si al ponerlo ya es temporada, espera a la próxima. `/altseason avisa no` lo quita |
| `/halving` | Cuántos días faltan para el próximo halving de Bitcoin, cuánto va de ciclo y cuánto bajará lo que se paga por bloque. La fecha es aproximada y no gasta consultas |
| `/cumple` | Los años de Bitcoin, los días que lleva funcionando y cuánto falta para su cumpleaños (el 3 de enero) |
| `/whitepaper` | Los años del whitepaper de Bitcoin, los días desde que Satoshi lo publicó y cuánto falta para que cumpla (el 31 de octubre) |
| `/merge` | Los años desde The Merge, cuando Ethereum dejó la minería, los días que lleva y cuánto falta para el aniversario (el 15 de septiembre) |
| `/ethereum` | Los años de Ethereum desde que arrancó, los días que lleva, a cuánto salió en la preventa y cuánto falta para su cumpleaños (el 30 de julio) |
| `/adios` | El tiempo que lleva Satoshi sin aparecer desde su último mensaje en el foro (el 12 de diciembre de 2010) y cuánto falta para que se cumpla otro año |
| `/pizza` | Lo que valdrían hoy los 10.000 BTC que se pagaron por dos pizzas en 2010, y cuánto falta para el Bitcoin Pizza Day |
| `/mundo` | Lo que le tocaría a cada persona del mundo si se repartieran los 21 millones de bitcoin, en sats y en dinero al precio de hoy |
| `/millonario` | Cuánto bitcoin (u otra, `/millonario eth`) necesitas para tener un millón al precio de hoy y, si la tienes en la cartera, cuánto llevas del camino |
| `/sat` | Lo que vale un satoshi (la cien millonésima parte de un bitcoin) y cuántos te dan 1, 10 y 100. Para cantidades exactas, `/convertir 50 eur sats` |
| `/lambo` | Cuántos Lamborghinis te da tu cartera, a unos 250.000 cada uno, y cuánto te falta para el siguiente |
| `/enletras` | Lo que vale tu cartera escrito en letras, como en un cheque: «Mil doscientos treinta y cuatro euros con cincuenta céntimos». También `/cheque` |
| `/ballena` | Qué bicho eres según los bitcoin que tienes: gamba (menos de 1), cangrejo, pulpo, pez, delfín, tiburón, ballena (desde 1.000) o ballena jorobada, y cuánto te falta para el siguiente. No gasta consultas |
| `/cafe` | Cuántos cafés te da tu cartera, a 1,50 cada uno, y para cuánto tiempo tienes tomando uno al día |
| `/iphone` | Cuántos iPhone Pro te da tu cartera, a unos 1.500 cada uno, y cuánto te falta para el siguiente |
| `/alquiler` | Cuántos meses de alquiler te paga tu cartera, a unos 1.100 al mes, lo de un piso normal en España |
| `/oro` | Cuántos gramos de oro te da tu cartera, con el precio de hoy (lo saca de PAX Gold, que es una onza por token) |
| `/netflix` | Cuántos meses de Netflix te paga tu cartera, con el plan Estándar a 13,99 al mes |
| `/ps5` | Cuántas PS5 Pro te da tu cartera, a unos 800 cada una, y cuánto te falta para la siguiente. También `/playstation` |
| `/tesla` | Cuántos Tesla Model 3 te da tu cartera, a unos 40.000 cada uno, y cuánto te falta para el siguiente |
| `/spotify` | Cuántos meses de Spotify te paga tu cartera, con el Premium Individual a 11,99 al mes |
| `/cana` | Cuántas cañas te da tu cartera, a unos 3 cada una, y cuántas rondas para cuatro si invitas tú. También `/caña` y `/cerveza` |
| `/switch` | Cuántas Nintendo Switch 2 te da tu cartera, a unos 470 cada una, y cuánto te falta para la siguiente. También `/nintendo` |
| `/cine` | Cuántas entradas de cine te da tu cartera, a unos 9 cada una, y para cuánto tienes yendo una vez por semana. También `/peli` |
| `/gimnasio` | Cuántos meses de gimnasio te paga tu cartera, a unos 40 al mes. También `/gym` |
| `/vuelo` | Cuántos viajes a Nueva York te da tu cartera, a unos 600 ida y vuelta desde Madrid, y cuánto te falta para el siguiente. También `/viaje` y `/avion` |
| `/super` | Cuántos carros de la compra te da tu cartera, a unos 100 cada uno, y para cuánto comes con uno a la semana. También `/supermercado` |
| `/kebab` | Cuántos kebabs te da tu cartera, a unos 6 cada uno, y para cuánto cenas con uno cada viernes. También `/doner` |
| `/metro` | Cuántos meses de abono de transporte te paga tu cartera, a unos 30 al mes. También `/abono` y `/bus` |
| `/luz` | Cuántos meses de factura de la luz te paga tu cartera, a unos 60 al mes. También `/factura` |
| `/libro` | Cuántos libros te da tu cartera, a unos 20 cada uno, y para cuánto tienes leyendo uno al mes. También `/leer` |
| `/concierto` | Cuántas entradas de concierto te da tu cartera, a unos 50 cada una, y cuántos conciertos para dos si invitas tú. También `/musica` |
| `/airpods` | Cuántos AirPods Pro te da tu cartera, a unos 250 cada uno, y cuánto te falta para los siguientes. También `/auriculares` |
| `/zapatillas` | Cuántos pares de zapatillas te da tu cartera, a unos 120 cada par, y cuántos años vas calzado estrenando unas cada temporada. También `/zapas` |
| `/ave` | Cuántos viajes en AVE a Barcelona te da tu cartera, a unos 80 ida y vuelta desde Madrid, y para cuánto tienes con una escapada al mes. También `/tren` |
| `/menu` | Cuántos menús del día te da tu cartera, a unos 13 cada uno, y para cuánto comes fuera de lunes a viernes. También `/comida` |
| `/hotel` | Cuántas noches de hotel te da tu cartera, a unos 100 cada una, y cuántas escapadas de finde son. También `/noche` |
| `/peluqueria` | Cuántos cortes de pelo te da tu cartera, a unos 15 cada uno, y para cuánto vas peinado cortándote una vez al mes. También `/pelo` |
| `/macbook` | Cuántos MacBook Air te da tu cartera, a unos 1.300 cada uno, y cuánto te falta para el siguiente. También `/portatil` y `/mac` |
| `/bici` | Cuántas bicis de carretera te da tu cartera, a unos 800 cada una, y cuánto te falta para la siguiente. También `/bicicleta` |
| `/churros` | Cuántos chocolates con churros te da tu cartera, a unos 4 cada uno, y para cuánto tienes desayunando unos cada domingo. También `/chocolate` |
| `/loteria` | Cuántos décimos de Navidad te da tu cartera, a 20 cada uno, y los días que faltan para el sorteo del 22 de diciembre. También `/lotería` y `/decimo` |
| `/piso` | Cuántos metros cuadrados de piso en Madrid te da tu cartera, a unos 5.500 el m², y cuánto te falta para uno de 70 m². También `/casa` y `/vivienda` |
| `/futbol` | Cuántas entradas de fútbol te da tu cartera, a unos 60 cada una, y para cuántas temporadas tienes yendo a todos los partidos en casa. También `/fútbol` y `/partido` |
| `/taxi` | Cuántos taxis al aeropuerto te da tu cartera, con la tarifa fija de 33 de Madrid a Barajas, y cuántas escapadas son contando ida y vuelta. También `/aeropuerto` y `/cabify` |
| `/tortilla` | Cuántos pinchos de tortilla te da tu cartera, a unos 3 cada uno, y para cuánto tienes con uno cada mañana. También `/pincho` |
| `/videojuego` | Cuántos videojuegos nuevos te da tu cartera, a unos 80 cada uno, y para cuánto tienes comprando uno al mes. También `/juego` y `/juegos` |
| `/sofa` | Cuántos sofás de tres plazas de IKEA te da tu cartera, a unos 500 cada uno, y cuánto te falta para el siguiente. También `/sofá` y `/ikea` |
| `/coche` | Cuántos coches nuevos te da tu cartera, a unos 20.000 un utilitario, y cuánto te falta para el siguiente. También `/coches` y `/auto` |
| `/boda` | Cuántas bodas te da tu cartera, a unos 25.000 una con cien invitados, y cuánto te falta para la siguiente. También `/bodas` y `/casarse` |
| `/jamon` | Cuántos jamones ibéricos te da tu cartera, a unos 500 la pata de bellota, y cuánto te falta para el siguiente. También `/jamón` y `/jamones` |
| `/rolex` | Cuántos Rolex te da tu cartera, a unos 10.000 un Submariner nuevo, y cuánto te falta para el siguiente. También `/reloj` |
| `/aceite` | Cuántos litros de aceite de oliva virgen extra te da tu cartera, a unos 8 el litro, y cuánto te falta para el siguiente. También `/aove` y `/oliva` |
| `/paella` | Cuántas paellas para cuatro te da tu cartera, a unos 60 en un restaurante, y cuánto te falta para la siguiente. También `/paellas` |
| `/croquetas` | Cuántas raciones de croquetas te da tu cartera, a unos 10 la de ocho caseras, y cuánto te falta para la siguiente. También `/croqueta` |
| `/pan` | Cuántas barras de pan te da tu cartera, a unos 1,20 en la panadería, y cuánto te falta para la siguiente. También `/barras` |
| `/emoji` | Cómo va tu cartera en las últimas 24 h, en una cara: de 💀 si baja más de un 10% a 🚀 si sube más de un 10%, pasando por 😐 si casi no se mueve. También `/cara` y `/animo` |
| `/tiempo` | Lo mismo que `/emoji`, pero como el parte del tiempo: de 🌪️ huracán si baja más de un 10% a 🌋 erupción si sube más de un 10%, pasando por ☁️ nublado si casi no se mueve. También `/clima` y `/parte` |
| `/carnet` | Cuántos carnets de conducir te da tu cartera, a unos 800 en autoescuela aprobando a la primera, y cuánto te falta para el siguiente. También `/carne` y `/autoescuela` |
| `/navidad` | Los días que faltan para Navidad y cuántas cestas navideñas te da tu cartera, a unos 100 cada una. También `/cesta` y `/xmas` |
| `/nochevieja` | Los días que faltan para Nochevieja, cuánto llevas de año y cuántas botellas de cava te da tu cartera, a unos 10 cada una. También `/findeaño` y `/uvas` |
| `/roscon` | Los días que faltan para Reyes y cuántos roscones te da tu cartera, a unos 25 cada uno. También `/roscón` y `/reyes` |
| `/bigmac` | Cuántos Big Mac te da tu cartera, a unos 5,50 cada uno |
| `/gasolina` | Cuántos litros de gasolina te da tu cartera, a unos 1,80 el litro, y cuántos depósitos de 50 litros son |
| `/sueldo` | Cuántos meses (o años) de salario mínimo es tu cartera, con el SMI de 2026: 1.221 € en 14 pagas. Solo en euros |
| `/tendencias` | Las 7 criptos que más se buscan hoy en CoinGecko, con un botón en cada una para ver su precio y ponerle una alerta |
| `/tendencias avisa` | Te avisa cuando una de tu cartera o de las que vigilas entra en esa lista. Lo mira cada 6 horas (unas 120 consultas al mes) y de cada cripto avisa una vez a la semana como mucho. `/tendencias avisa no` lo quita |
| `/top` | Las 5 que más suben y las 5 que más bajan hoy de las 100 más grandes, con su precio |
| `/top 7d` | Lo mismo en la semana (también `1h`, `30d`, `semana` o `mes`), con botones para pasar de un tramo a otro. Sale en la misma consulta, así que no gasta más |
| `/mapa` | Una imagen con las 30 más grandes en recuadros, cada uno del tamaño de lo que vale y en verde o en rojo según cuánto se ha movido en 24 h: cuanto más fuerte el color, más se ha movido. Las que vigilas o tienes en la cartera llevan borde. Arriba, lo que se ha movido el conjunto, pesando cada una por lo que vale. Sin estables ni copias de otra, como en `/altseason`. Gasta una consulta. También `/calor` |
| `/sectores` | Qué tipo de cripto sube hoy y cuál baja: memes, inteligencia artificial, DeFi, privacidad, videojuegos... 16 sectores con un par de ejemplos de cada uno, del que más sube al que más baja, y cuál tira del mercado. Cada sector va por lo que valen juntas todas sus criptos, según las categorías de CoinGecko. Gasta una consulta. También `/narrativas` |
| `/aleatoria` | Una de las 100 más grandes al azar, con su puesto, su precio y cómo va hoy. No saca las que ya vigilas ni las estables. Con un botón para pedir otra |
| `/caraocruz` | ¿Compro o vendo? Lo decide una moneda al aire (`/caraocruz btc`, con la cripto). Es de broma y no gasta consultas |
| `/dado` | Qué hacer con tu cripto según un dado: del 1 (vende todo) al 6 (compra más). También con la cripto, `/dado sol`. De broma, como `/caraocruz` |
| `/ppt piedra` | Piedra, papel o tijera contra el bot: si ganas, compra; si gana él, ni la toques; si empatáis, HODL. Vale `tijeras` y los emojis ✊ ✋ ✌️. También `/jugar` |
| `/adivina 70000` | Adivina a cuánto está Bitcoin, o la que digas (`/adivina eth 2500`), y te dice cuánto te has desviado, con nota: de 🎯 ¡Clavado! a 🧊 Ni de lejos. También `/adivinar` |
| `/frase` | Una frase famosa del mundo cripto al azar, de Satoshi, Hal Finney, Buffett y otros, con quién la dijo y cuándo. No gasta consultas |
| `/consejo` | Un consejo de inversión malísimo al azar, de broma, como el de comprar en máximos o apalancarse x100. No gasta consultas |
| `/excusa` | Una excusa al azar para cuando la cartera va mal, de broma, como que es culpa de la Fed o que los lunes no cuentan. No gasta consultas |
| `/refran` | Un refrán de toda la vida cambiado al mundo cripto, como «A quien madruga, el halving le ayuda». También `/refrán` y `/dicho`. No gasta consultas |
| `/horoscopo aries` | Tu horóscopo cripto de hoy, de broma, con la cripto y el número de la suerte. Vale con tilde (`/horóscopo géminis`) y en todo el día te dice lo mismo. No gasta consultas |
| `/galleta` | Tu galleta de la suerte, de broma, con una frase y seis números de la suerte. En todo el día te sale la misma. También `/fortuna`. No gasta consultas |
| `/tarot` | Sacas una carta del tarot cripto, de broma, como La Ballena o El Rug Pull, con lo que significa. También `/carta`. No gasta consultas |
| `/bola ¿vendo?` | La bola mágica contesta a lo que le preguntes, de broma: sí, no o que esperes al halving. También `/bola8`. No gasta consultas |
| `/chiste` | Un chiste de cripto al azar. No gasta consultas |
| `/dato` | Un dato curioso de cripto al azar, de las pizzas de 2010 al disco duro del vertedero. También `/curiosidad`. No gasta consultas |
| `/quiz` | Una pregunta de cultura cripto con tres respuestas en botones. Al pulsar te dice si has acertado y te ofrece otra. También `/trivial`. No gasta consultas |
| `/glosario fomo` | Lo que significa una palabra cripto: hodl, fomo, fud, dca, ath, ballena... A secas, la lista de las que sabe |
| `/miedo` | El índice de miedo y codicia del mercado (0 pánico, 100 euforia), con el de ayer y el de hace una semana. Viene de alternative.me y no gasta consultas de CoinGecko |
| `/miedo 90d` | La gráfica del índice en ese tramo (de una semana a un año) con sus cinco zonas de color, y debajo la media, lo más bajo, lo más alto y cuántos días pasó en los extremos. Sale en claro o en oscuro, como `/imagenes` |
| `/miedo avisa` | Te avisa cuando el índice baja a 20 o menos (pánico) o sube a 80 o más (euforia), con cómo estaba ayer y hace una semana. Con `/miedo avisa 25 75`, a los que digas; con uno solo, `/miedo avisa 25`, el mismo trecho por arriba. Avisa una vez cada vez que entra, no cada día que sigue ahí: para volver a avisar tiene que alejarse 5. Si al ponerlo ya está ahí, espera a la próxima. Lo mira como mucho una vez por hora y no gasta consultas de CoinGecko. `/miedo avisa no` lo quita |
| `/sesgo` | Con qué humor del mercado compras y vendes: cuántas de tus compras y ventas fueron con miedo extremo, miedo, neutral, codicia o codicia extrema (el índice de alternative.me del día de cada una), y cómo van hoy las compras de cada grupo. Te dice si sueles comprar con codicia o vender con miedo, a partir de tres. Solo cuenta las de `/compra` y `/venta`, que llevan fecha. También `/humor` |
| `/comisionred` | Lo que cuesta ahora mover bitcoin, con prisa y sin ella, en dinero y en sat/vB, para un envío normal de una entrada y dos salidas. Te dice si está barata, normal o cara comparada con lo normal de la semana. Viene de mempool.space y no gasta consultas de CoinGecko. También `/mempool` |
| `/dificultad` | Cuándo toca el próximo ajuste de dificultad de bitcoin (cada 2.016 bloques, unas dos semanas), cuánto falta y cuánto se espera que suba o baje, con lo que cambió el anterior. Debajo, la potencia de minado (el hashrate) con una barrita de tres meses y cómo ha cambiado en 30 días: si cae un 10% o más, avisa de que muchos mineros están apagando máquinas. Viene de mempool.space y no gasta consultas de CoinGecko. También `/hashrate` y `/mineria` |
| `/hashribbons` | Las *hash ribbons* de bitcoin: la media de 30 días del hashrate contra la de 60. Cuando la primera cae por debajo, los mineros están capitulando (apagan máquinas y suelen vender), y el final de esa racha ha coincidido con los fondos de otros ciclos. Dice si están capitulando, si las medias se acaban de cruzar, si acaba de terminar (la señal de compra) o si el minado va sano, con una barrita del último año y las capitulaciones de los dos últimos años. Junta las rachas separadas por menos de una semana y no cuenta las de menos de siete días, que con datos diarios se cruzan cada dos por tres. Viene de mempool.space. También `/ribbons`, `/mineros` y `/capitulacion` |
| `/gwei` | Lo que cuesta ahora hacer algo en Ethereum: enviar ETH, enviar un token como USDT o USDC y un cambio en Uniswap, en tu moneda, con el gas en gwei según la prisa (sin prisa, normal o con prisa). Saca las propinas de los últimos 20 bloques de un nodo público (publicnode.com) y la base del próximo, que es lo que se quema sí o sí. Para pasarlo a dinero usa el último precio guardado de ethereum o, si no lo vigilas, gasta una consulta de CoinGecko. También `/gaseth` (`/gas` ya era el de la gasolina) |
| `/lightning` | Cómo está la red Lightning, la de pagos rápidos y baratos que va encima de bitcoin: cuánto bitcoin tiene dentro (en BTC y en dólares), cuántos nodos y canales, cómo ha cambiado todo en 30 días y lo nuevo de las últimas 24 h. Dice si crece o encoge (desde un 5% en el mes). Solo cuenta lo público. Viene de 1ml.com, porque mempool.space dejó de actualizarlo en agosto de 2026. No gasta consultas de CoinGecko. También `/ln` |
| `/comisionred 5` | Te avisa una vez cuando el envío de media hora baje a 5 sat/vB o menos, para pasar bitcoin a tu monedero cuando sale barato. Lo mira en cada consulta, en mempool.space. Si ya está así, te lo dice y no pone nada. `/comisionred no` lo quita |
| `/gwei 1` | Lo mismo con el gas de Ethereum: te avisa una vez cuando la tarifa normal baje a 1 gwei o menos. Vale con decimales (`/gwei 0,5`), porque ahora suele ir por debajo de 1. `/gwei no` lo quita |
| `/spread btc eth` | El precio de ahora en CoinGecko y en Binance, uno al lado del otro, y cuánto se separan (la que más, arriba). Con ⚠️ si pasa del 3%, que suele ser un dato malo: con esas el bot no te avisa hasta que cuadran. A secas, las que vigilas. Gasta una consulta. Solo en euros o dólares |
| `/funding btc` | Lo que pagan cada 8 horas en los futuros de Binance los que apuestan a que sube a los que apuestan a que baja, la media de la semana y un nivel: de "muchos apostando a que baja" a "muy apalancado al alza", que es cuando suelen venir las caídas bruscas. A secas, la primera que vigilo. No gasta consultas de CoinGecko. También `/financiacion` |
| `/funding btc avisa` | Te avisa cuando el funding de esa cripto se va a uno de los dos extremos: muy apalancado al alza (así suelen venir las caídas bruscas) o muchos apostando a que baja (a veces rebota de golpe). Mira la media de la semana, una vez por hora, y avisa al entrar en el extremo, no mientras sigue ahí. `/funding btc no` lo quita |
| `/oi btc` | Cuánto hay apostado en los futuros de Binance (el interés abierto) y cómo ha cambiado en 24 h, 7 y 30 días, con una barrita del mes. Lo cruza con el precio de la semana: si entra dinero mientras sube, si sube solo porque cierran los que apostaban a la baja, si se desinfla... Va en contratos y no en dólares, para que la subida del precio no parezca dinero nuevo. No gasta consultas de CoinGecko. También `/interesabierto` |
| `/longshort btc` | Cuántas cuentas de los futuros de Binance apuestan a que sube y cuántas a que baja, con una barrita del mes y su media, y lo mismo entre los que más mueven, contando por dinero. Lo compara con su propio mes, porque en bitcoin lo normal ya es un 65-75% a que sube: avisa si hoy hay más gente de lo normal a un lado, o si los pequeños y los grandes van cada uno por su lado. A secas, la primera que vigilo. No gasta consultas de CoinGecko. También `/largos` |
| `/longshort btc avisa` | Te avisa cuando en esa cripto se va más gente de lo normal a apostar a un lado: 5 puntos o más por encima o por debajo de la media de su mes. Lo mira cada cuatro horas (Binance lo da por días) y avisa al entrar, no mientras sigue ahí. `/longshort btc no` lo quita |
| `/profundidad btc` | Cuántos dólares habría que comprar o vender de golpe en Binance para mover el precio un 0,5%, un 1% y un 2%, hacia arriba y hacia abajo, sumando las órdenes que hay puestas. Dice si hay más esperando para comprar o para vender. Si el libro se acaba antes de llegar, lo marca con un + delante. Es una foto de ahora, solo de Binance al contado. A secas, la primera que vigilo. No gasta consultas de CoinGecko. También `/liquidez` |
| `/premium` | La prima de Coinbase: cuánto más (o menos) se paga por bitcoin en Coinbase que en Binance. Coinbase es donde compran los fondos y los grandes de EE. UU., así que si allí pagan más es que compran con ganas. Da la de ahora, una barrita de las dos últimas semanas con su media y entre qué cifras se ha movido. Al precio de Binance le quita lo que el USDT se separa del dólar, para que no parezca prima lo que no lo es. `/premium eth` lo saca de otra que esté en los dos. No gasta consultas de CoinGecko. También `/prima` |
| `/kimchi` | La prima kimchi: cuánto más (o menos) se paga por bitcoin en Corea, en Upbit, que en Binance. Corea pone trabas a sacar dinero del país, así que su precio puede separarse: si pagan mucho más, hay euforia (en los techos de 2018 y de 2021 pasó del 20%). Da la de hoy, una barrita del mes con su media y entre qué cifras se ha movido. Pasa los wones a dólares con el cambio del BCE (de frankfurter.dev, que no da fines de semana: esos días vale el del viernes), y no con el USDT de Upbit, que en Corea también va con prima. `/kimchi eth` lo saca de otra que esté en los dos. No gasta consultas de CoinGecko. También `/corea` |
| `/direccion bc1q... frío` | Vigila esa dirección de bitcoin con ese nombre y, mientras está en `--loop`, te avisa en cuanto entra o sale algo, sin esperar a que se confirme: cuánto, en BTC y en dinero, y con cuánto se queda. Sirve para tu monedero frío o para seguir a una ballena. Hasta 10. `/direccion` a secas, las que vigilo con lo que tiene cada una; `/direccion quitar frío`, deja de vigilarla. Las mira en mempool.space, así que ellos ven qué direcciones consultas. También `/monedero` |
| `/direccion 0x... ledger` | Lo mismo con una de ethereum (las que empiezan por `0x`). Avisa cuando cambia su saldo en ETH, ya confirmado, unos segundos después del bloque. Solo mira el ETH, no los tokens como USDT. La consulta va a un nodo público (publicnode.com), que ve qué direcciones miras, y el enlace a etherscan.io. Para que el aviso lleve su valor en dinero, vigila también ethereum o tenla en la cartera |
| `/buscar btc` | Encuentra el id de CoinGecko de una cripto |
| `/copia` | Las líneas `WATCHLIST`, `PORTFOLIO` y `RESUMEN_DIARIO` como están ahora, con lo cambiado por Telegram, listas para pegar en el `.env`. Para guardarlo por si cambias de servidor |
| `/ajustes` | Lo que tienes puesto en el `.env`: la moneda, cada cuánto consulta, los días que guarda, el resumen, el aviso de movimientos bruscos, el de máximos y mínimos y las horas tranquilas |
| `/consultas` | Cuántas consultas a CoinGecko llevas este mes |
| `/bot` | Si sigue funcionando: desde cuándo está encendido, cuándo fue el último ciclo y las consultas del mes. También con `/ping` |
| `/version` | Qué versión del bot está corriendo y, si lo bajaste con git, de qué día es el último cambio. También `/versión` |
| `/invitar` | Un código para que otra persona use tu bot con sus propias cosas: te da un enlace `t.me/tubot?start=CÓDIGO` que solo hay que abrir y darle a Iniciar (o, si no va, `/start CÓDIGO` escrito al bot por privado). Vale una vez y caduca en 24 h. Hasta 10 invitados. Cada uno tiene sus avisos, su cartera, sus alertas y sus resúmenes, y no ve nada tuyo ni puede usar `/binance` ni `/consultas`. Los precios se piden una vez para todos, así que un invitado no gasta consultas de más (salvo las que pida él a mano). Lo de tu `.env` que no es la lista ni la cartera (la hora del resumen, los avisos bruscos...) vale para todos. `/dominancia` la ven con tu histórico, que es del mercado y no de nadie |
| `/usuarios` | A quién has invitado y desde cuándo, con un ✖ para quitarlo (`/expulsar`). Lo suyo no se borra, por si vuelve |
| `/mute` | Te pregunta cuánto tiempo callarse, con botones: 1 h, 4 h o hasta las 8:00 (si ya está callado, o tienes alguna cripto callada, te dice hasta cuándo) |
| `/mute 2h` | Calla los avisos ese rato, con un botón para deshacerlo |
| `/mute hasta 8:00` | Calla los avisos hasta esa hora (si ya ha pasado, la de mañana) |
| `/mute 7d salvo 10%` | Callado, pero si alguna de las que vigilas se mueve más de ese % en 24 h te escribe igual, como mucho una vez al día por cripto. Para irte de vacaciones sin perderte un desplome. Un `/mute` nuevo sin `salvo` lo quita |
| `/mute bitcoin 2h` | Calla solo esa cripto; las demás siguen avisando. Sus `/alerta` esperan a que vuelva |
| `/unmute` | Vuelve a avisar, también de las que callaste una a una, y te cuenta lo que te has perdido: cuánto se ha movido cada una que vigilas mientras callaba, entre qué precios, y tu cartera. Si el silencio se acaba solo, te llega lo mismo al acabarse |
| `/unmute bitcoin` | Vuelve a avisar solo de esa |
| `/ayuda` | Los comandos por temas (tu cartera, avisos, Hacienda…), con un botón para cada uno |
| `/ayuda alarmas` | Los de un tema. `/ayuda todo` saca la lista entera de golpe |
| `/ayuda alerta` | Ese comando con ejemplos de todo lo que admite |

En los comandos vale el símbolo de las más conocidas en vez del id: `/precio btc`,
`/alerta eth 3000`, `/compra sol 2`. Para las demás, el id de `/buscar`.

Al escribir `/` en el chat te salen solos. Solo contesta a tu chat id, y si
estaba apagado, al volver ignora lo que le escribiste hace más de 10 minutos.

Si algo tarda más de medio segundo, como una gráfica, arriba del chat sale
*escribiendo…* hasta que te contesta.

Si un comando no existe pero se parece a otro (`/preico btc`), te pregunta si
querías decir ese, con un botón para hacerlo sin volver a escribirlo.

Si te equivocas al escribir, edita el mensaje (mantenlo pulsado → Editar) y te
contesto al nuevo. Si el de antes ya apuntó algo, como una `/compra` o una
`/alerta`, no lo repito y te lo digo.

**Botones en los avisos:**

Cada aviso lleva debajo unos botones para reaccionar de un toque:

- **📈 Gráfica**: la de las últimas 24 h, como `/historico`.
- **🎯 Si vuelve a 64.000**: te avisa una vez si vuelve al precio que acaba de
  cruzar, como `/alerta`.
- **🔁 Otra a +5%**: solo cuando salta una `/alerta`. Te pone otra un 5 % más
  allá del precio de ahora, hacia donde iba (si bajaba, `-5%`).
- **🔕 Callar 1 h**: como `/mute 1h`.

Si en un mensaje vienen varias criptos, salen los botones de las tres primeras.

También puedes **contestar al aviso** (deslizándolo) sin decir de qué cripto
hablas: `gráfica 7d`, `luego 2h`, `cállate 4h`, `cómo va`, o un `70000` o `+5%`
para ponerle otra alerta. Si en el mensaje salían varias, te pregunta de cuál.

`/mute` a secas te deja elegir cuánto con un toque, y al callarlo sale un
**🔔 Volver a avisar** por si te arrepientes.

`/precio` de una sola lleva **🔔 Si sube un 5%** y **🔔 Si baja un 5%**, que
te ponen esa `/alerta` desde lo que vale ahora, y un **📈 Gráfica** con la de
las últimas 24 h si tiene precios guardados.

`/status`, `/resumen`, `/cartera`, `/alertas` y `/precio` de varias llevan un
**🔄 Actualizar** para volver a pedirlos de un toque. Cambia ese mismo mensaje en
vez de mandarte otro, y arriba te dice a qué hora está al día. Los tramos de
`/top` y las partes de `/resumen partes`, igual.

**Alertas de una sola vez:**

Escríbele `/alerta bitcoin 70000` y te avisa cuando llegue a 70.000, suba o
baje, según dónde esté ahora. Avisa una vez y se borra sola, sin tocar el `.env`
ni reiniciar. Vale cualquier cripto, aunque no esté en `WATCHLIST`, y puedes
escribir el precio como `70.000` o `0,35`. Si estás en `/mute`, no se pierde: te
avisa al volver si sigue en ese precio.

Si no quieres hacer cuentas, ponlo en porcentaje: `/alerta bitcoin +10%` o
`/alerta solana -5%`. Calcula el precio con lo que vale en ese momento y te
contesta a cuánto ha quedado. El signo es obligatorio, que un `10%` a secas no
dice si esperar a que suba o a que baje.

Para que no se te acumulen alertas viejas, ponles caducidad al final:
`/alerta bitcoin 70000 7d` o `/alerta solana +10% 12h`. Si en ese tiempo no
llega, se borra sola y te manda un ⌛ sin sonido para que lo sepas. `/alertas`
te enseña cuándo caduca cada una. Las que pongas sin tramo no caducan nunca.

Lo que escribas después del precio (o del tramo) se guarda como nota y te sale
con el aviso: `/alerta bitcoin 70000 vender la mitad`. Así te acuerdas de por
qué la pusiste.

El resumen del día (y `/resumen`) te enseña las que están a menos de un 3 % de
saltar. Si no hay ninguna tan cerca, te dice cuántas tienes y cuál está más
cerca, para que no se te olviden. Los domingos, además, las que llevan más de tres
meses puestas y siguen a más de un 30 %, con el `/quitar` listo por si ya no te sirven.

Con `cartera` en vez de una cripto, mira lo que vale todo lo que tienes junto:
`/alerta cartera 5000` o `/alerta cartera -10%`. Si en un ciclo falta el precio
de alguna, ese ciclo no la mira, que el total saldría más bajo de lo que es y
daría un aviso falso.

**Cambiar lo que vigila sin tocar el `.env`:**

`/vigilar` admite lo mismo que `WATCHLIST`, con espacios en vez de dos puntos:
`/vigilar solana 10`, `/vigilar solana %5` o `/vigilar bitcoin 55000 75000`
(con un `-` dejas un lado sin vigilar: `/vigilar ethereum - 4000`). Se aplica al
momento, sin reiniciar, y se guarda aunque se apague.

El `.env` sigue siendo la base y lo que hagas por Telegram va encima. Si una
cripto la has tocado por Telegram, manda eso aunque luego cambies el `.env`.
`/vigilar` te lo marca con *(desde Telegram)*.

**Ver cómo van ahora mismo:**
```
python main.py --status
```
Te manda a Telegram un resumen con el precio de todo lo que vigilas y cuánto ha
cambiado en las últimas 24 horas. Ese dato lo da CoinGecko en la misma consulta,
así que sale desde el primer momento aunque acabes de instalarlo.

Debajo de cada una te dice a qué precio saltaría el siguiente aviso y cuánto le
falta, por ejemplo `↑ €64.000,00 (+1.59%) · ↓ €63.000,00 (-0.90%)`. Así sabes si
está a punto de avisarte o le queda mucho.

**Ver cuánto vale lo que tienes:**
```
PORTFOLIO=bitcoin:0.016:1000,ethereum:0.4:1000
```
Cada una es `cripto:cantidad:lo que te costó`. La cantidad es la que te sale en
el exchange; lo que te costó es opcional, pero sin eso no sabe si ganas o
pierdes. El resumen (`--status`, `/status` y el diario) añade al final lo que
vale cada una, cuánto llevas ganado o perdido con ella y el total. Debajo de
cada una te pone qué parte del total es, a cuánto te salió de media y a cuánto
está ahora (`38% del total · te salió a €62.500,00 · ahora €76.258,00`). Si solo
quieres eso, escríbele `/cartera`.

`/cartera` además te manda una gráfica de lo que ha valido, con una línea
discontinua en lo que invertiste. Ojo: usa las cantidades de ahora, así que es
lo que habría valido lo que tienes hoy, no tu historial de compras. Empieza a
tener datos en cuanto el bot lleva un rato en `--loop`.

**Sacar los precios a una hoja de cálculo:**

`/exportar bitcoin 30d` te manda por Telegram un archivo `.csv` con todos los
precios guardados de ese tramo, con la fecha en tu hora. Va con punto y coma y
coma decimal, que es como lo abre bien Excel en español con doble clic. Solo
tiene lo que el bot ha ido guardando, así que no llega más atrás de
`HISTORY_DAYS` ni de cuando lo instalaste.

`/exportar movimientos` hace lo mismo con todo lo apuntado con `/compra` y
`/venta`: fecha, cantidad, importe, precio por unidad, ganancia de cada venta y
nota. Lo del `PORTFOLIO` del `.env` no sale, porque no tiene fecha.

**Saber cuánto tendrías si hubieras comprado:**

`/si 1000 bitcoin 30d` te dice cuánto valdrían hoy 1.000 € metidos en Bitcoin
hace 30 días, y cuánto habrías ganado o perdido. Sale de los precios que ya
tiene guardados, así que no gasta consultas, pero solo vale con las criptos que
vigila y no llega más atrás de cuando lo instalaste.

**Saber cuánto valdría tu cartera a un precio:**

`/objetivo bitcoin 100000` te dice cuánto valdría todo lo que tienes si Bitcoin
llegara a 100.000 €, cuánto es respecto a hoy y, si apuntaste lo que pagaste,
cuánto ganarías. Las demás criptos las deja a su precio de ahora. Solo vale con
las que tienes en la cartera.

**Apuntar compras y ventas desde el móvil:**

No hace falta tocar el `.env` cada vez que compras. Escríbele
`/compra bitcoin 0.01 600` y suma 0,01 a lo que tienes y 600 € a lo que te
costó. Si no pones el precio (`/compra solana 3`), lo apunta a lo que vale en
ese momento. Si prefieres poner a cuánto te salió cada una, como lo enseña el
exchange, va con `@`: `/compra bitcoin 0.01 @60000`.

`/venta bitcoin 0.005 350` lo resta, y lo que te costó baja en la misma
proporción: si vendes la mitad, se va la mitad de lo invertido. El último número
es lo que te dieron, o con `@` a cuánto cada una; sin él, se apunta al precio de
ahora. `/venta bitcoin todo` la saca de la cartera.

`/ganancias` suma lo que has sacado con cada venta, contando lo que te costó
esa parte al precio medio. Las ventas apuntadas antes de esto no guardaban el
precio, así que no entran.

Si te equivocas, cada respuesta lleva un **↩️ Deshacer** que la deja como
estaba. `/movimientos` te enseña las últimas que has apuntado, y `/deshacer`
quita la última (repítelo para ir más atrás). Para quitar una antigua sin tocar
las de después, `/borrar` y su número.

Como con `/vigilar`, el `.env` es la base y lo de Telegram va encima. Si una
cripto la cambias por Telegram, deja de mirar lo que ponga de ella `PORTFOLIO`.

**Callar los avisos un rato:**
```
python main.py --mute 2h
```
No te avisa durante dos horas. Vale `30m`, `2h` o `1d`; sin letra se entienden
horas. También hasta una hora: `--mute "hasta 8:00"` (si ya ha pasado, la de
mañana). Sigue mirando y guardando precios, solo se calla.

Para volver antes de tiempo:
```
python main.py --unmute
```

El silencio se guarda, así que aguanta aunque reinicies o se apague el servidor.
Y `--status` te sigue funcionando: lo que se calla son los avisos automáticos, no
lo que pidas tú.

**Enterarte de los desplomes:**

```
MOVIMIENTO_BRUSCO=8%/1h
```
Te avisa si cualquiera de tus criptos sube o baja un 8% en menos de una hora,
aunque no cruce ninguno de sus niveles. Cuenta desde el punto más alto o más
bajo de esa hora, así que también pilla un "sube un 10% y lo devuelve todo".
Tras un aviso, solo vuelve a avisar si se mueve otro 8% desde ahí.

**Saber cuándo marca un máximo o un mínimo:**

```
MAXIMOS_MINIMOS=30d
```
Te avisa cuando una de tus criptos supera el precio más alto de los últimos 30
días, o baja del más bajo. Lo mira con los precios que ya tiene guardados, así
que no gasta consultas, pero necesita llevar esos 30 días funcionando: hasta
entonces no dice nada, para no llamar "máximo de 30 días" a algo de anteayer.
Avisa como mucho una vez al día de cada cosa, que en plena subida cada ciclo es
un máximo nuevo. Tiene que ser de 2 días o más, y no más de los que guarda
`HISTORY_DAYS`.

**Enterarte si tu cartera se hunde:**

```
CAIDA_CARTERA=20%
```
Si tienes `PORTFOLIO`, te avisa cuando tu cartera vale un 20% menos que su
récord, el mismo de `/record`. Si sigue bajando, vuelve a avisar al 40%, al
60%... pero no en cada ciclo. Cuando vuelve al récord del que cayó, también te lo
dice, con lo hondo que llegó a caer y los días que ha tardado, y empieza de cero.
Con `/mute cartera 1d` lo callas; si al volver sigue igual de abajo, te llega.

**Enterarte cuando tu cartera pasa de una cifra redonda:** no hay que poner nada.
La primera vez que pasa de 100, 200, 500, 1.000, 2.000, 5.000... te llega un 🎉.
Si baja y vuelve a pasarla no repite, y lo que ya tenías al arrancar no cuenta.

**Enterarte si una sola cripto se come la cartera:**

```
CONCENTRACION=70%
```
Si tienes `PORTFOLIO` y una cripto pasa a ser el 70% de lo que vale, te avisa
una vez, con lo que caería la cartera si esa cae un 20%. No repite mientras
siga por ahí; si baja del 65% y vuelve a pasar, sí. También se calla con
`/mute cartera`.

**Enterarte si una cripto se pasa de subidas o de bajadas:**

```
AVISO_RSI=si
```
Te avisa una vez cuando una que vigilas entra en sobrecompra (RSI de 70 o más)
o en sobreventa (30 o menos), sin tener que preguntar con `/rsi`. No repite
mientras siga por ahí; para volver a avisar tiene que bajar de 65 o subir de 35.
Necesita 15 días seguidos guardados de esa cripto y se calla con
`/mute bitcoin`.

**Enterarte de una cruz dorada o de la muerte:**

```
AVISO_CRUCE=si
HISTORY_DAYS=366
```
Te avisa cuando la media de 50 días de una que vigilas pasa por encima de la de
200 (🌟 cruz dorada) o por debajo (☠️ cruz de la muerte). Para que no salte y
vuelva a saltar el mismo día cuando van casi iguales, tienen que separarse un
0,5 %. La primera vez que mira solo apunta dónde está, que eso no es un cruce.
Necesita 200 días guardados: con `HISTORY_DAYS` más corto no arranca, y con
`/rellenar btc` no tienes que esperar. Se calla con `/mute bitcoin`.

**Enterarte cuando una cripto se mueve más de lo normal:**

```
AVISO_VOLUMEN=si
```
Te avisa una vez cuando lo negociado en 24 h de una que vigilas pasa del triple
de lo normal (la mediana de sus últimos 30 días), que suele ser que hay noticia
detrás. No repite hasta que baje del doble. El volumen viene en la misma
consulta que el precio, así que no gasta más. Necesita una semana guardando
volumen: `/rellenar` no lo baja. Se calla con `/mute bitcoin`.

**Enterarte cuando una cripto se queda demasiado quieta:**

```
AVISO_CALMA=si
```
Te avisa una vez cuando una que vigilas lleva 7 días moviéndose mucho menos de lo
normal: una de las semanas más tranquilas (el 10 % de abajo) de lo que tiene
guardado. Se dice que va antes de un movimiento fuerte, aunque no hacia dónde y
no siempre se cumple: por eso te cuenta cuánto se movió la semana siguiente las
otras veces. No repite hasta
que vuelva a moverse. Necesita 38 días guardados: con `/rellenar btc` no tienes
que esperar. Se calla con `/mute bitcoin`.

**Enterarte si una estable se sale de su dólar:**

No hay que poner nada. Si tienes o vigilas USDT, USDC o DAI (`tether`,
`usd-coin` o `dai`) y se aleja más de un 1 % de su dólar, te avisa una vez, y
otra cuando vuelva a menos del 0,5 %. El precio en dólares viene en la misma
consulta de siempre, así que no gasta consultas aunque tu moneda sea el euro.
Se calla con `/mute tether`.

**Que no se pierda nada si se muere el servidor:**

```
COPIA_SEMANAL=si
```
Te manda cada 7 días, sin sonar, un zip con la base de datos. Con `/backup` la
pides cuando quieras. Ojo: lleva todas tus compras y ventas y se queda en el chat.

Para recuperarla, mándale ese zip al bot y pulsa Restaurar. Si pasa de 20 MB, a
mano: para el bot, descomprime el zip y pon el `prices.db` en `data/` (o donde diga
`DATABASE_PATH`). Lo del `.env` no va en la copia; para eso está
`/copia`.

**Recibir un resumen cada mañana:**

Pon la hora en el `.env`:
```
RESUMEN_DIARIO=09:00
```
Mientras esté en modo `--loop`, te manda cada día a esa hora lo mismo que
`--status`. Si a esa hora estaba apagado, te lo manda al volver, pero solo hasta
dos horas tarde. Con `--mute` tampoco llega.

Si alguna compra apuntada por Telegram cumple años ese día, te la recuerda con
lo que vale hoy: `🎂 Hace 1 año compraste 0,01 de Bitcoin por €600,00: hoy vale
€1.100,00 🔺 +83.33%`. Las del 29 de febrero, el 28 los años que no son
bisiestos.

Desde Telegram puedes cambiar la hora con `/horario 8:30` o quitarlo con
`/horario no`, sin tocar el `.env`. Lo que pongas ahí manda sobre el `.env`.

Si además tienes `PORTFOLIO`, los domingos a esa misma hora te llega **tu
semana**: cuánto ha ganado o perdido la cartera en 7 días, cada cripto de la que
mejor ha ido a la que peor y la gráfica de la semana. Sale de los precios que ya
tiene guardados, así que no gasta consultas, pero necesita que el bot lleve
unos días en `--loop`. Con `/semana` lo pides cuando quieras.

Y el día 1 de cada mes, también a esa hora, te llega **tu mes**: lo mismo, pero
del mes que acaba de terminar, del día 1 al último. Con `/mes` ves el que va en
curso. Si `HISTORY_DAYS` es menor de 31, saldrá solo el trozo que tenga.

Y el 1 de enero, **tu año**: cuánto ha ido la cartera, la cripto que mejor y la
que peor, el mejor y el peor mes, cuántas compras y ventas hiciste, lo ganado
vendiendo y tu mejor y tu peor compra, mirada a 31 de diciembre. Con
`/anual 2025` lo ves de cualquier año, también el que va en curso. Para que la
cartera salga del año entero, `HISTORY_DAYS=366`.

Y entre el 15 y el 28 de diciembre, una sola vez, **lo que te ahorrarías en
Hacienda**: si llevas ganancia vendiendo este año y algo de tu cartera va en
pérdidas, lo mismo que `/compensar`, a tiempo de venderlo antes del 1 de enero.
Si no hay nada que ahorrar, no te llega nada.

Y entre el 1 y el 15 de abril, cuando abre la campaña, **la Renta**: si el año
pasado vendiste algo o cobraste staking, lo mismo que `/impuestos` de ese año,
con dos botones para sacar el informe en PDF y el CSV venta a venta. Las
pérdidas también salen, que si no las declaras no las puedes restar luego.

**Que no te despierte:**
```
HORAS_TRANQUILAS=23-8
```
De 11 de la noche a 8 de la mañana los avisos llegan sin sonar ni vibrar. No
se pierde ninguno: por la mañana los tienes todos. Lo que le preguntes por
Telegram sí suena, que si escribes es que estás despierto.

Desde Telegram lo cambias con `/dormir 0-7` o lo quitas con `/dormir no`, y
manda sobre el `.env`.

**Ver el histórico de una cripto:**
```
python main.py --history bitcoin
```
Lista los últimos precios guardados y, debajo, un gráfico de una línea con la
forma que ha tenido, más el máximo, el mínimo, la media y cuánto ha variado.

---

El panel web (`--panel`), el widget del móvil, `/panel` y `/enlace` van en
[el panel](panel.md).
