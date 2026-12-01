<p align="center">
  <img src="docs/img/logo.png" width="120" alt="NOVA AI">
</p>

<p align="center">
  <a href="https://github.com/0zzyt0/NOVA-AI/releases/latest/download/NOVA.AI.Setup.exe">
    <img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F_DESCARGAR-NOVA_AI_Setup.exe_(Windows_10%2F11)-38d6ff?style=for-the-badge&logo=windows&logoColor=white" height="46" alt="Descargar NOVA AI">
  </a>
</p>

<h1 align="center">NOVA AI</h1>
<p align="center"><b>Asistente de vuelo por voz para Star Citizen</b> · <a href="README.md">English</a> · Español<br>
Te escucha, te responde con voz natural, pulsa las teclas del juego por ti y sabe qué está pasando en tu partida.<br>
<i>Versión 2.1.8 · Windows 10/11 · español, English, català, français, Deutsch · todo gratis y de código abierto</i></p>

<p align="center">
  <a href="LEEME.md">Guía completa (LEEME)</a> ·
  <a href="../../releases/latest">Manual de usuario (PDF)</a> ·
  <a href="../../issues">Opiniones y errores</a> ·
  <a href="LICENSE">Licencia MIT</a> ·
  <a href="#code-signing-policy">Code signing policy</a> ·
  <a href="README.md">English</a>
</p>

![Cabina de NOVA AI](docs/img/cabina.jpg)

## Qué hace

- **Te escucha:** mantén una tecla, un botón del ratón o del HOTAS, o simplemente di su nombre: *«Nova, baja el tren»*. El nombre lo eliges tú.
- **Habla tu idioma:** español, inglés, catalán, francés o alemán. La ventana, su voz, lo que entiende, los comandos, los hologramas y el manual cambian con el idioma, y te trata siempre de usted.
- **Maneja la nave:** lee tus teclas de Star Citizen (`actionmaps.xml`) y las pulsa por ti: tren, pista, escudos, salto cuántico… Con un editor para crear tus propios comandos y secuencias.
- **Conversa y busca** (con tu clave gratuita de IA): lore, naves, minería, planos de fabricación, misiones y precios con datos del parche LIVE (scmdb.net, UEX Corp, Star Citizen Wiki, VerseGuide, StarMap…).
- **Te dice dónde comprar:** *«¿Dónde compro un P4-AR?»* y te contesta por voz con las tiendas y los precios, sin abrir el navegador.
- **Sigue tu partida:** lee el `Game.log` en directo: dónde estás, quién entra en tu nave, la torre, contratos, combate, curas en camilla médica, cargas…
- **Telemetría en directo (2.1):** con la telemetría local del juego (4.10.2 LIVE y 5.0) sabe tu salud, sed, hambre, oxígeno, hidrógeno, combustible cuántico, escudos, casco y viaje cuántico reales: te avisa en voz y contesta al momento «¿cuánto hidrógeno me queda?». Se activa con un botón en *Juego › Avisos del juego*. Cada alerta sale también en holograma con su icono (ámbar: aviso, rojo: grave). En la 5.0, además: cuenta atrás del viaje cuántico, aviso de tren recogido al acercarte al suelo, objetivo del contrato seguido y, al decir «Nova, muéstrame el estado», una ficha con todos tus valores.
- **Hologramas sobre el juego:** fichas de jugadores (con su organización), objetivos de recompensa, planetas, lunas y lugares, con efectos cinematográficos, ligeros o ninguno.
- **Chat del juego y Discord:** *«Nova, envía mensaje al chat…»* lo traduce y lo escribe por ti; las fichas pueden llegar a tu canal de Discord si dices «sí».
- **Recuerda:** un Diccionario de consultas con unas 7.000 entradas que contesta sin gastar IA, lo que le cuentas, un cuaderno de bitácora de cada sesión y una copia de tu última conversación en la Cabina (*«Nova, ¿de qué hablamos la última vez?»*).
- **Star Citizen en tu idioma:** en español enlaza el [Gestor de traducción automático](https://github.com/0zzyt0/StarCitizen-Traduccion-ES) de 0zzyt0, que instala y mantiene al día la traducción de la comunidad; en los demás idiomas instala el `global.ini` que elijas.
- **Brilla en el juego:** un overlay con su logo (siete diseños **animados** o uno fijo) que cambia de color según lo que hace: escuchando, entendido, buscando o hablando.
- **Tus controles, a salvo:** guarda copia de tus teclas de Star Citizen (teclado, ratón, HOTAS/HOSAS) y de lo que ha aprendido, y te ofrece reponerlas cuando el juego se actualiza.

## Accesibilidad: juega con la voz

Star Citizen pide muchas manos: palanca, acelerador, ratón, atajos de teclado, combinaciones de teclas que hay que mantener y escribir en el chat. NOVA AI permite pasar buena parte de eso a la voz. Por eso puede ayudar mucho a jugadores con alguna **discapacidad física o movilidad reducida**: falta de una mano, de dedos o de un brazo, poca fuerza o destreza, temblores, lesiones por esfuerzo repetitivo… y también a quien pilota con una sola mano en la palanca.

- **Sin pulsar nada:** di su nombre (*«Nova, …»*) y te escucha, sin tecla. O usa para hablar cualquier tecla, botón del ratón o botón del HOTAS, también un pedal USB que envíe una tecla.
- **Tus controles, por voz:** tren de aterrizaje, pedir permiso de aterrizaje, VTOL, escudos, energía, armas, luces, cuántico, crucero, desacoplado, bengalas y chaff, siguiente objetivo… Nova lee tus propias teclas del juego (`actionmaps.xml`), así que no hay que memorizar ni pulsar combinaciones.
- **Adiós a las combinaciones difíciles:** en el editor de comandos una frase puede mantener una tecla pulsada o pulsar varias seguidas. Ya trae *«secuencia de despegue»* y *«secuencia de aterrizaje»*, y puedes crear las tuyas. Para respetar los Términos de RSI sobre macros, el modo prudente con las teclas (activado de serie) limita cada comando a lo que harías con una pulsación: teclas mantenidas 3 s como máximo, sin esperas encadenadas y sin clics de ratón dentro de las secuencias.
- **Escribir sin teclado:** *«Nova, envía mensaje al chat: necesito un médico en Lorville»* y lo escribe ella en el chat del juego, traducido si quieres.
- **Información sin soltar los mandos:** pregúntale por naves, armas, minería, misiones o dónde comprar algo y te lo dice en voz alta, sin salir del juego ni abrir el navegador. Los avisos importantes del juego también te los cuenta por voz y en holograma.
- **Temporizadores por voz:** *«avísame en 3 horas del refinado»*.
- **Se adapta a tu forma de hablar:** el asistente inicial entrena su nombre con tu voz, y puedes ajustar la sensibilidad del micrófono y el silencio que espera antes de dar la frase por terminada.

Un ejemplo: con una sola mano en la palanca, *«Nova, listo para volar»*, *«pide permiso para despegar»*, *«sube el tren»* y, en combate, *«bengalas»* o *«siguiente atacante»*, sin soltarla nunca. Pilotar y apuntar siguen necesitando palanca, ratón o mando; Nova se encarga de casi todo lo demás. Si usas NOVA AI por accesibilidad y echas algo en falta, cuéntalo en [Issues](../../issues): es una prioridad.

## Novedades de la 2.1

### 2.1.8: Nova presenta STAR CITIZEN QUIZ!

- **Puente con STAR CITIZEN QUIZ!** (la app de concursos y sorteos del canal de Twitch): Nova lee las preguntas, avisa de los últimos segundos y anuncia la respuesta, el podio y el ganador del sorteo. QUIZ! le manda las frases ya escritas y Nova solo las dice: no pasan por la IA y el chat de Twitch no puede darle órdenes.
- Se enciende en **Ajustes › 🏆 QUIZ!**, con **puerto personalizable** (2957 de serie; cámbialo si otro programa lo usa) y **clave de emparejamiento** (COPIAR LA CLAVE y pegarla en QUIZ!). Apagado de serie, solo escucha en este PC y la clave no se enseña en pantalla ni va en las copias de seguridad. Detalles en [`docs/PUENTE_QUIZ.md`](docs/PUENTE_QUIZ.md).

### 2.1.7: ventana más ordenada, logos animados y última sesión de Cabina

- **Menú más corto:** **Cabina · Juego SC · ADN y Memoria · Ajustes** (ahora con icono de engranaje). Desaparece la sección *Nova*:
  - **Ajustes › Voz y audio:** su voz, la salida de sonido, el micrófono y cómo hablarle.
  - **Ajustes › ADN e Inteligencia:** su nombre y el tuyo, el **modo reposo**, los motores de IA, la personalidad y el ahorro de tokens.
  - **Ajustes › Pantalla** con sus propias pestañas: **Overlay** (con los hologramas), **Tipo de agente y estados** (logo y colores de estado), **Vista previa** y **Aspecto**.
  - **Ajustes › Fuentes** y **Ajustes › Discord**, cada uno en su pestaña.
  - *Información* se llama ahora **ADN y Memoria**: Diccionario, Lo que sabe de ti y Bitácora y estadísticas.
- **Logos animados del overlay:** siete diseños nuevos (NOVA latiendo, Núcleo, Radar con barrido, Onda de voz, Órbitas, Escudo hexagonal y Retícula) en un desplegable, teñidos con los colores de estado. Son WebP animados con transparencia de verdad, así que el borde se ve suave encima del juego. Los logos fijos (o tu PNG) se usan con *Sin efectos*.
- **Probar en pantalla** el tiempo que quieras (de 1 a 30 s; 5 s de serie), recorriendo todos los estados.
- **Última sesión de Cabina:** al cerrar NOVA se guarda una copia de toda la conversación (aunque la limpiaras con 🧹). La lees en *ADN y Memoria › Bitácora y estadísticas* y Nova la puede consultar.

| | |
|---|---|
| ![Ajustes: ADN e Inteligencia](docs/img/adn.jpg)<br><sub>**Ajustes › ADN e Inteligencia:** identidad, modo reposo, motores de IA y personalidad</sub> | ![Tipo de agente y estados](docs/img/agente.jpg)<br><sub>**Ajustes › Pantalla › Tipo de agente y estados:** logos animados y fijos y colores de estado</sub> |
| ![Vista previa](docs/img/overlay.jpg)<br><sub>**Ajustes › Pantalla › Vista previa:** el logo sobre una escena del juego y *Probar en pantalla* con el tiempo que elijas</sub> | ![Última sesión de Cabina](docs/img/cabina_sesion.jpg)<br><sub>**ADN y Memoria › Bitácora y estadísticas:** la copia de la última sesión de la Cabina</sub> |

### 2.1.6: copias de seguridad de tus controles

- **Juego SC › Teclas y joystick › Copia de seguridad de tus controles:** guarda tus teclas de teclado, ratón, mando y HOTAS/HOSAS (`actionmaps.xml`), tus opciones (`attributes.xml`) y los perfiles exportados de cada versión del juego (LIVE, PTU…) en *Documentos\NOVA AI\Copias de seguridad*, fuera del juego y de NOVA.
- Si cambias tus controles te pregunta (con el juego cerrado) si quieres guardarlos; si Star Citizen se actualiza y tus teclas desaparecen, te ofrece **reponerlas**, mezclando las tuyas con lo nuevo y enseñándote las opciones nuevas que revisar.
- Lo que NOVA ha aprendido (ajustes sin claves, comandos, memoria, diccionario y bitácora) se copia antes de cada actualización y una vez al día.

### 2.1.5: motores de IA que no se quedan callados

- **NOVA ya no trae claves de IA de serie:** consigue las tuyas, gratis (2 minutos, sin tarjeta). Una sola casilla para cualquier clave: la pegas y NOVA reconoce el servicio, la guarda y la prueba.
- **Cambio inteligente:** NOVA usa **todos los modelos gratuitos** de cada servicio (Gemini 5, Groq 3, OpenRouter) antes de pasar al siguiente, y trata cada fallo según su causa (límite por minuto, cupo del día, servidor saturado, clave no válida).

### 2.1.0 – 2.1.4: telemetría en directo, hologramas de alerta y Gestor de traducción

- **Telemetría del juego en directo** (telemetría local de Star Citizen): salud, sed, hambre, oxígeno, hidrógeno, combustible cuántico, escudos, casco, viaje cuántico y contrato seguido, con avisos en voz y respuestas al momento sin IA.
- **Hologramas de alerta** con su icono (ámbar: aviso, rojo: grave), ficha de estado (*«Nova, muéstrame el estado»*), cuenta atrás del viaje cuántico, aviso de tren recogido y contrato seguido.
- **Español:** enlace al [Gestor de traducción automático](https://github.com/0zzyt0/StarCitizen-Traduccion-ES).

## Novedades de la 2.0

- **Ventana reorganizada** (y otra vez en la 2.1.7, ver arriba): **Juego SC** (comandos de voz, teclas y joystick, avisos del juego con perfiles de nave, chat e idioma del juego), **Nova** (identidad, voz, escucha e inteligencia), **Pantalla** (overlay, hologramas y aspecto), **Información** (fuentes y servidores, diccionario, lo que sabe de ti, bitácora y Discord) y **Ajustes** (el único sitio donde se cambia el idioma, ventana y bandeja, actualizaciones, copias y empezar de cero). Un **buscador de ajustes** en la cabecera (o `Ctrl+F`) te lleva directo a cualquier opción.
- **Estilos de voz:** siete estilos ya afinados con el aire de las IA de a bordo del cine (mayordomo de a bordo, ordenador de la nave, copiloto cercano, IA táctica…). Son voces sintéticas de Microsoft Edge y **no imitan a ningún actor ni personaje**.
- **Efectos de voz:** el filtro *IA de cabina* mucho más marcado, y además *comunicador del casco*, *radio* y *walkie-talkie* (ruido, chasquido y pitido de cambio), con intensidad ajustable.
- **Nombres del juego pronunciados en inglés** en español, catalán, francés y alemán (*Crusader*, *Hurston*, *Cutlass*…), con tu propia lista de pronunciación editable.
- **Temas de color** de la ventana, **logos nuevos del overlay** (o tu propio PNG), **4 modelos de holograma**, **4 formas de aparecer** y **letra más gruesa**, que se lee mejor sobre el juego.
- **Copias de seguridad:** exporta e importa en un archivo `.novacopia` tus ajustes, comandos, memoria, diccionario y bitácora. **Nunca lleva tus claves de IA.**
- **Primer inicio:** el asistente te enseña dónde ha encontrado el **Game.log** y te deja elegirlo.
- **Instalador:** eliges **carpeta y unidad** (con el espacio libre), pesa menos (imágenes del manual en WebP) y tiene un modo desatendido que se prueba en Windows con GitHub Actions.
- **Avisos:** la zona de armisticio se anuncia una sola vez al entrar y otra al salir; *Probar en pantalla* dura 15 s; la vista previa del overlay lleva de fondo una escena del juego.
- **Mistral** es de pago desde agosto de 2026: sale de la cadena de motores de fábrica, pero puedes poner tu propia clave.

### A tu gusto

**Siete temas de color** (*Ajustes › Pantalla › Aspecto*). Los colores de estado (verde, amarillo, rojo y morado) no cambian, para que sigan significando lo mismo:

![Los siete temas de color](docs/img/temas.jpg)

| | |
|---|---|
| ![Tipo de agente y estados](docs/img/agente.jpg)<br><sub>**Logo del overlay** (2.1.7): siete diseños animados, seis fijos o **tu propio PNG**, teñidos con los colores de estado</sub> | ![Estilos de voz](docs/img/voz_estilos.jpg)<br><sub>**Estilos de voz** con el aire de las IA de a bordo del cine, y nombres del juego dichos en inglés</sub> |

**Efectos de voz:** IA de cabina, comunicador del casco, radio y walkie-talkie, cada uno con su intensidad.

<p align="center"><img src="docs/img/voz_efectos.jpg" width="720" alt="Efecto de voz e intensidad"></p>

![Qué hace cada efecto de voz](docs/img/voz_espectro.jpg)

**Hologramas nuevos:** cuatro modelos de tarjeta (Clásico, Biselado, Cristal y Táctico), cuatro formas de aparecer y letra más gruesa.

| | |
|---|---|
| ![Los cuatro modelos de holograma](docs/img/holo_modelos.jpg)<br><sub>**Modelos de tarjeta** sobre el juego</sub> | ![Ajustes de los hologramas](docs/img/holo_ajustes.jpg)<br><sub>**Ajustes › Pantalla › Overlay:** modelo, cómo aparece y grosor de la letra</sub> |

<p align="center"><img src="docs/img/holo_animacion.gif" width="720" alt="Las cuatro formas de aparecer y desaparecer de un holograma"></p>
<p align="center"><sub>Las cuatro formas en que un holograma aparece y desaparece sobre el juego: <b>Proyector</b>, <b>Barrido</b>, <b>Despliegue</b> y <b>Transmisión</b>.</sub></p>

<details>
<summary><b>Versiones anteriores (1.5, 1.4.1, 1.4, 1.3.1, 1.3, 1.2.2, 1.2 y 1.1)</b></summary>

## Novedades de la 1.5

- **Compras en la bitácora:** Nova lee del `Game.log` lo que compras (con el nombre del objeto en tu idioma) y lo apunta en la bitácora y en el resumen de la sesión; las *Estadísticas de piloto* suman los aUEC gastados en tiendas. Si una compra falla, te avisa.
- **Lo que te equipas** (armadura, armas, MedPens) se agrupa en una línea de la bitácora, y Nova te avisa cuando el tubo de atraque de **tu** nave está listo.
- **Game.log más fino:** saltos cuánticos siguiendo el marcador de un compañero de grupo, invitaciones y entradas al grupo, y errores de salto solo cuando son tuyos.
- **El manual en cinco idiomas:** el PDF y el manual de dentro de NOVA AI vienen en español, inglés, catalán, francés y alemán, cada uno con sus capturas.
- **Arreglos:** el desinstalador de la 1.4 no se abría (instala la 1.5 encima y tendrás el corregido); el subtítulo del instalador sale en tu idioma; en inglés, catalán, francés y alemán la ficha de jugador del chat, los datos de los hologramas y varios textos de la ventana ya no salen en español, y ponerle nombre a la IA funciona con frases naturales.

## Novedades de la 1.4.1

- **El cuestionario anónimo ya funciona:** el botón *Cuestionario* aparece en el lateral, debajo de *Consulta el Manual*.

## Novedades de la 1.4

- **Sigue en la bandeja de Windows:** cierra la ventana y Nova se queda junto al reloj, escuchándote, con el overlay en el juego y los temporizadores en marcha. Clic en el icono para abrirla; clic derecho para MUTE, modo reposo o *Salir de NOVA AI*. Se puede desactivar en *Ajustes › General › Ventana y bandeja*.
- **Modo reposo** (*Ajustes › Voz y audio*): tras los minutos que elijas sin hablarle (o nunca, lo que viene de serie), Nova descansa y el overlay queda tenue. Se despierta con tu tecla de hablar, el botón ☀ o escribiéndole, o, si lo eliges, por su nombre. También puedes decir *«Nova, modo reposo»* o usar el botón 💤 de la Cabina.
- **Recorrido guiado:** tras el asistente inicial (o la primera vez que abres la 1.4), Nova te enseña en un minuto dónde está cada opción. Se repite desde *Ajustes › General*.
- **Cuestionario anónimo:** valora NOVA AI del 1 al 10 y cuéntanos tus ideas. Se publica como issue público aquí, sin tu nombre, tu gametag ni datos de tu equipo. Nova te lo recuerda una vez a los 3 días y nunca insiste.

**Micrófono, juego limpio y motores de IA:**

- **Micrófono más robusto:** Nova prueba tu micrófono por varias vías de audio de Windows (MME, DirectSound, WASAPI) y a su frecuencia nativa (por ejemplo 48 kHz). Si no puede abrirlo, usa el micrófono predeterminado de Windows y te lo dice. En *Ajustes › Voz y audio* ves qué dispositivo está abierto de verdad y te avisa si solo llega silencio total (auriculares silenciados con su botón o bloqueo en la privacidad de Windows) o una señal muy baja.
- **Ganancia del micrófono** (×1 a ×8) en *Ajustes › Voz y audio*; el asistente inicial la sube solo si tu voz llega muy baja.
- **Botón MUTE** en el medidor del micrófono (lateral izquierdo): con **MUTE ON** (verde) Nova no oye nada, ni la tecla ni su nombre.
- **Modo prudente con las teclas** (*Nave y comandos › Lectura del juego y teclas*, activado por defecto): un comando de voz nunca hace más de lo que harías tú con una pulsación: sin esperas largas encadenadas, sin clics de ratón dentro de secuencias, teclas mantenidas 3 s como máximo y nunca en bucle, en línea con los Términos de RSI sobre macros.
- **Consultas a RSI y envíos a Discord solo si dices «sí»:** los objetivos de recompensa ya no se buscan solos y las fichas ya no se mandan solas a Discord. Cada ficha se guarda 10 minutos y entre consultas a la web de RSI pasan al menos 2 s.
- **Mistral sustituye a DeepSeek** como motor de IA gratuito (plan Experiment, sin tarjeta). DeepSeek sigue funcionando si ya tenías su clave.
- **Edge ya no ofrece guardar tus claves** como contraseñas.
- Traducciones corregidas (estado del overlay, hologramas de ejemplo, la etiqueta «TÚ» del chat) y GitHub Actions actualizadas.

## Novedades de la 1.3.1

- **Cabina sin barras de desplazamiento:** la columna derecha se adapta a tu pantalla; si no cabe, *Situación* y *Temporizadores* se pliegan solos con un resumen («2 activos»). Pulsa su cabecera para abrirlos o plegarlos.
- **Accesos rápidos en el lateral izquierdo**, encima de la señal del micrófono.
- **«Acerca de» renovado:** música nueva y animación más rápida y alocada al ritmo de la canción, ahora también traducida.

## Novedades de la 1.3

![NOVA AI en inglés, alemán, francés y catalán](docs/img/idiomas.jpg)

- **Cinco idiomas**: español, English, català, français y Deutsch. Se eligen en el primer paso del instalador (propone el de tu Windows) o en *Ajustes › General*. Cambia la ventana, la voz de Nova (Edge y Piper), lo que entiende, los comandos de voz, los hologramas, la bitácora, las normas de uso y el manual. Quien ya usaba NOVA AI sigue en español.
- **«Add your Language global.ini of Star Citizen [HERE]»** (traducido a cada idioma), en *Datos y memoria › Traducción del juego*: instala el `global.ini` de la comunidad en tu idioma con copia de seguridad, ajusta `user.cfg` y Nova lo usa para entender el `Game.log`. Se deshace con un botón. En los idiomas distintos del español se desactivan la traducción de 0zzyt0 y su descarga de Google Drive.
- **Ventana nueva «Cristal holográfico»**, ordenada por tareas: **Cabina**, **Nave y comandos**, **Nova** (identidad e idioma, voz, micrófono, cómo hablarle, audio, inteligencia y ahorro de tokens), **Overlay y hologramas**, **Datos y memoria** y **Ajustes**. Cada sección tiene sus pestañas y una línea que explica para qué sirve.
- **Efectos en tres niveles** para el logo y los hologramas: **cinematográficos** (destellos, barrido y aberración cromática), **ligeros** (para equipos modestos o si emites en directo) o **sin efectos**.
- **«¿Dónde compro…?»** por voz con los datos de UEX Corp, sin abrir el navegador.
- **Comprobar las páginas de consulta** desde *Datos y memoria › Páginas de consulta*: Nova prueba cada página en línea y te dice cuáles responden.
- **Licencia MIT**: NOVA AI pasa a ser software libre y se compila desde este repositorio con GitHub Actions.

### 1.2.2

- **Interruptor «NOVA ACTIVA»** en la Cabina: detiene a Nova al momento y cancela todas las búsquedas en curso.
- **Mensajes al chat del juego:** «Nova, envía mensaje al chat…» lo traduce con Google Translate y lo escribe en el chat (F12).
- **Discord:** cada ficha de jugador (y cada objetivo de recompensa) se manda sola, con foto y logotipo; la Cabina dice si llegó.
- **Sonidos de los hologramas a tu gusto:** varios para elegir o un audio tuyo, con volumen para cada uno.
- **Diccionario de consultas:** su memoria física en un .txt por grupos y en orden alfabético (unas 7.000 entradas del juego, con sus variantes). Contesta desde ahí sin gastar IA (overlay en morado) y memoriza lo que aprende en internet (en blanco). No caduca nunca.
- **Ahorro de tokens:** respuestas guardadas de datos fijos, planetas y lugares sin IA y traducciones gratis.
- **Más páginas de la comunidad:** StarMap (API pública), SPViewer, Universal Item Finder (CStone) y SC Haulers.
- **Manual dentro del programa** (📖 Consulta el Manual) con guía rápida y glosario, y Nova se presenta si le preguntas «¿quién eres?».

### 1.2: hologramas y actualizaciones

- **Se actualiza sola:** al iniciar y al cerrar mira las Releases de este repositorio y te pregunta si quieres actualizar ahora, más tarde o al cerrar.
- **Fichas en holograma sobre el juego**, con animación de proyector y opacidad, tamaño, posición y duración a tu gusto.
- **Ficha policial UEE** de un jugador: foto, datos y logotipo de su organización (los datos ocultos salen como `REDACTED`).
- **Cazarrecompensas:** al aceptar una recompensa sobre un jugador, ficha del objetivo con el sello «OBJETIVO DE CAZA».
- **Planetas, lunas y lugares planetarios** (cuevas, puestos, bases) de [verseguide.com](https://verseguide.com): al pedirlos por voz o al llegar cerca, con el cuerpo girando en 3D.

### 1.1

- **Buscar jugadores:** *«Nova, búscame a un jugador»* → escribes el apodo en la Cabina y te da su ficha pública de RSI. Se guarda en la bitácora y, si quieres, se manda a Discord.
- **Temporizadores** persistentes para refinados, contratos o lo que quieras, con aviso por voz.
- **Rutas de comercio** con el beneficio real según las SCU de tu nave, el stock, la demanda y tu dinero (UEX).
- **Perfiles de nave:** avisos distintos por nave y comandos que solo valen en ciertas naves.
- **Estado de los servidores de RSI** al arrancar.
- **Fijar objetivo por voz** anotado en la bitácora, **estadísticas** de todas tus sesiones y botón **🧹 Limpiar** en la Cabina.

</details>

## Capturas

| | |
|---|---|
| ![Juego SC: comandos de voz](docs/img/juego.jpg)<br><sub>**Juego SC:** tus comandos de voz y sus teclas</sub> | ![Juego SC: teclas y joystick](docs/img/lectura.jpg)<br><sub>**Teclas y joystick:** tus teclas de Star Citizen, cómo las pulsa Nova y la copia de tus controles</sub> |
| ![Ajustes: voz y audio](docs/img/voz_estilos.jpg)<br><sub>**Ajustes › Voz y audio:** estilos de voz, motor, efectos y micrófono</sub> | ![Ajustes: motores de IA](docs/img/ia.jpg)<br><sub>**Ajustes › ADN e Inteligencia:** motores de IA (pega cualquier clave) y personalidad</sub> |
| ![Ajustes: Pantalla › Overlay](docs/img/hologramas.jpg)<br><sub>**Ajustes › Pantalla › Overlay:** los hologramas y sus ajustes</sub> | ![Ajustes: fuentes](docs/img/datos.jpg)<br><sub>**Ajustes › Fuentes:** páginas de consulta y su comprobación</sub> |
| ![Diccionario de consultas](docs/img/diccionario.jpg)<br><sub>**ADN y Memoria › Diccionario:** contesta sin gastar IA</sub> | ![Bitácora y estadísticas](docs/img/bitacora.jpg)<br><sub>**ADN y Memoria › Bitácora y estadísticas** de tus sesiones</sub> |
| ![Ajustes: general](docs/img/ajustes.jpg)<br><sub>**Ajustes › General:** idioma, ventana y bandeja, actualizaciones</sub> | ![Hologramas](docs/img/holo_ajustes.jpg)<br><sub>**Ajustes de los hologramas:** opacidad, tiempo, tamaño, modelo y cuándo aparecen</sub> |

<sub>Todas las pantallas están también en inglés, catalán, francés y alemán (*Ajustes › General › Idioma*).</sub>

## Instalación

1. Descarga **[`NOVA.AI.Setup.exe`](https://github.com/0zzyt0/NOVA-AI/releases/latest/download/NOVA.AI.Setup.exe)** (el botón de arriba; en la [página de la versión](../../releases/latest) tienes también el `.zip` portátil y los manuales en PDF).
2. Ábrelo y acepta el permiso de administrador (se instala en `C:\Program Files\NOVA AI`; con **Elegir carpeta…** puedes elegir otra carpeta o unidad).
3. **Elige tu idioma** (propone el de tu Windows).
4. Acepta las Normas de uso y la Política de privacidad, en tu idioma ([ES](NORMAS_Y_PRIVACIDAD.md) · [EN](NORMAS_Y_PRIVACIDAD.en.md) · [CA](NORMAS_Y_PRIVACIDAD.ca.md) · [FR](NORMAS_Y_PRIVACIDAD.fr.md) · [DE](NORMAS_Y_PRIVACIDAD.de.md)), y pulsa **Iniciar**.
5. Al terminar, abre **NOVA AI** desde el escritorio: un asistente de 7 pasos la deja lista para tu voz.

El instalador descarga Python 3.12 si no lo tienes (solo para Nova), crea los accesos directos y registra el desinstalador. Todos los detalles están en el [LEEME](LEEME.md) y en el manual en PDF de *Releases*, disponible en los cinco idiomas.

> [!IMPORTANT]
> **Los ejecutables todavía no están firmados.** La firma digital gratuita está solicitada a SignPath Foundation (ver [Code signing policy](#code-signing-policy)).
>
> - **«Windows protegió su PC» (SmartScreen):** pulsa *Más información → Ejecutar de todas formas*.
> - **Control inteligente de aplicaciones** (Windows 11, *Seguridad de Windows › Control de aplicaciones y navegador*): si está en **Activado**, bloquea cualquier programa sin firmar y no permite excepciones. Para instalar NOVA AI hay que ponerlo en **Desactivado** (el `.zip` portátil también se bloquea) o esperar a la versión firmada. Desde la actualización de Windows de abril de 2026 se puede volver a activar después sin reinstalar Windows. Si está en **Evaluación**, Windows decide solo y puede dejarlo pasar.
>
> Para comprobar que el archivo es el original, compara la huella SHA-256 que muestra GitHub junto a cada archivo de la Release con la de tu descarga: `certutil -hashfile "NOVA.AI.Setup.exe" SHA256`.

<p align="center"><img src="docs/img/asistente.jpg" width="720" alt="Configuración inicial: tu juego y su Game.log"></p>

## Motores de IA y claves

NOVA AI usa servicios gratuitos, en una **cadena de motores**: si un modelo se queda sin cuota, salta al siguiente.

| # | Servicio | Modelos gratuitos que usa |
|---|---|---|
| 1 | Google Gemini | 5 (`gemini-flash-lite-latest`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.6-flash`, `gemini-3.8-flash`) |
| 2 | Groq | 3 (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`) |
| 3 | OpenRouter | `openrouter/free` |

*Mistral* (de pago desde agosto de 2026) y *DeepSeek* son opcionales: solo entran en la cadena si pones tu propia clave.

El instalador de *Releases* **no trae claves de IA**: Nova obedece los comandos de voz desde el primer momento, y para conversar y buscar necesita al menos una clave gratuita. Se consiguen en 2 minutos y sin tarjeta (Gemini y Groq son las recomendadas): el capítulo 11 del manual, *Tus propias API Keys*, lo explica paso a paso. Después se pegan en ***Ajustes › ADN e Inteligencia***, en la casilla *Pega aquí cualquier clave*: NOVA reconoce de qué servicio es, la guarda y la prueba. Con la clave de un servicio, Nova usa todos sus modelos gratuitos y, si uno se queda sin cupo, salta sola al siguiente (y te dice cuándo vuelve cada uno). Nova contesta siempre en el idioma que hayas elegido.

**Sin claves de fábrica (desde la 2.1.5):** las versiones anteriores podían traer claves de IA de serie, pero eran las mismas para todos y los cupos gratuitos (que van por proyecto u organización, no por usuario) se agotaban entre todos. Ahora cada piloto pone las suyas. Al actualizar, NOVA quita de tus ajustes solo las claves que coincidan con las antiguas de fábrica; las tuyas se quedan.

**Servicio del cuestionario anónimo:** el cuestionario se envía a un pequeño Cloudflare Worker que guarda el token de GitHub y crea el issue, así que el programa no lleva ningún token. Su código y los pasos para desplegarlo están en [`servicios/cuestionario`](servicios/cuestionario). Si compilas tu propia versión, pon la dirección de tu servicio en `core/survey.py` o déjala vacía para ocultar el cuestionario.

## Opiniones, errores e ideas

¿Lo has probado? Cuéntalo en **[Issues](../../issues)**: qué te ha gustado, qué falla y qué echas en falta. Para un error ayuda mucho indicar el idioma elegido, la versión de Windows, qué le dijiste a Nova y el archivo `nova.log` (*Ajustes › General › Archivos › Registro*). Se aceptan opiniones en cualquiera de los cinco idiomas.

## Ejecutar desde el código

```bat
git clone https://github.com/0zzyt0/NOVA-AI.git
cd NOVA-AI
INSTALAR_CONSOLA.bat   :: crea el entorno .venv e instala lo necesario (modo portátil)
INICIAR.bat
```

Requisitos: Windows 10/11 y Python 3.11–3.13. Para ver los mensajes técnicos, usa `DEPURAR.bat`.

## Compilar el instalador

Los ejecutables (`NOVA AI Setup.exe`, `NOVA AI.exe`, `Desinstalar NOVA AI.exe`) son programas pequeños en Go, solo con su biblioteca estándar. El icono, el manifiesto y la información de versión se generan con [`build/winres.py`](build/winres.py), sin herramientas externas.

```bash
build/build_win.sh                    # todo de una vez (Go 1.24+ y Python 3); el resultado queda en dist/
NOVA_STAGE=exes build/build_win.sh    # 1.º solo los .exe del programa y el instalador ligero
NOVA_STAGE=pack build/build_win.sh    # 2.º empaqueta esos .exe (ya firmados) en el instalador todo en uno
```

Las versiones públicas se compilan con **GitHub Actions** ([`.github/workflows/compilar.yml`](.github/workflows/compilar.yml), «Compilar y firmar») en los servidores de GitHub, al publicar una etiqueta `v*` o a mano: compila los .exe, los manda a firmar, empaqueta el instalador, lo manda a firmar y deja como artefacto el `Setup.exe`, el `.zip` portátil y `SHA256SUMS.txt`. La firma solo se activa cuando el proyecto tiene configurado SignPath; sin ella el flujo produce la misma versión sin firmar. Más detalles en [`build/LEEME_COMPILAR.md`](build/LEEME_COMPILAR.md).

## Estructura

| Carpeta | Contenido |
|---|---|
| `nova.py` | Arranque: idioma inicial, datos nuevos, el oído, la voz y la ventana |
| `core/` | Reconocimiento y síntesis de voz, motores de IA, comandos y teclas, Game.log y telemetría en directo, hologramas, overlay, bitácora y copia de la Cabina (`cabin.py`), memoria, copias de tus controles, fuentes de datos, traducción e idiomas (`i18n.py`, `lang_data.py`, `manual_tr.py`) |
| `gui/` | Ventana local (HTML + JS) y servidor; `gui/web/manual/` es el manual y `gui/web/acerca/` la ventana «Acerca de» |
| `instalador/` | Instalador y desinstalador gráficos en cinco idiomas (PowerShell + WPF) |
| `build/` | Fuentes de los .exe (Go), generador de recursos de Windows e iconos |
| `.github/workflows/` | Compilación y firma con GitHub Actions |
| `servicios/cuestionario/` | Cloudflare Worker del cuestionario anónimo (crea el issue sin meter un token en el programa) |
| `recursos/idiomas/` | Textos de la ventana y de Nova en inglés, catalán, francés y alemán |
| `recursos/logos/` | Logos del overlay: fijos (`*.png`) y animados (`animados/*.webp`, hechos con `build/generar_logos_animados.py`) |
| `datos/comandos.json` | Comandos de voz de fábrica (español) y `datos/comandos.<idioma>.json` con sus frases en cada idioma |
| `NORMAS_Y_PRIVACIDAD*.md` | Normas de uso y Política de privacidad en los cinco idiomas |
| `core/quiz_bridge.py` | Puente local con STAR CITIZEN QUIZ!: NOVA dice las frases del concurso (ver `docs/PUENTE_QUIZ.md`) |
| `tests/` | Pruebas con la biblioteca estándar: `python -m unittest discover -s tests` |

## Privacidad

Tus datos se quedan en tu PC (`%LOCALAPPDATA%\NOVA AI\datos`): sin servidores propios, sin cuentas y sin telemetría, y no se hacen grabaciones. Lo que le pides a Nova se envía como texto al servicio de IA que responde, como si lo escribieras en su web; los textos que no están ya traducidos se traducen con Google Translate. El detalle completo está en las [Normas de uso y Política de privacidad](NORMAS_Y_PRIVACIDAD.md).

## Acerca de

<p align="center"><img src="docs/img/acerca.gif" width="520" alt="Acerca de"></p>

**NOVA AI · Versión oficial 2.0**, de **Aaron B. Roldan** (gametag de Star Citizen: **0zzyt0**). Desarrollado con el motor de IA **Claude Opus 5.5** (Anthropic).

**Agradecimientos** a la **Org. Defcorp**, y gracias a: Faibo, Galleg0, Sr.Scott, AlpacaInTrouble, Lother… ¡y muchos más!

## Licencia

NOVA AI es **software libre bajo la [licencia MIT](LICENSE)**: puedes usarlo, modificarlo y compartirlo, también dentro de otros proyectos, siempre que conserves el aviso de copyright y la licencia. Resumen en español y derechos de terceros en [LICENCIA.txt](LICENCIA.txt).

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

*Firma de código gratuita de SignPath.io, con certificado de SignPath Foundation.* Los ejecutables de Windows (`NOVA AI Setup.exe`, `NOVA AI.exe` y `Desinstalar NOVA AI.exe`) se compilan desde este repositorio con GitHub Actions y se firman solo después de que el aprobador revise y autorice cada versión.

**Team roles / Roles del equipo**

- Committers and reviewers / Autores y revisores: [Aaron B. Roldan (@0zzyt0)](https://github.com/0zzyt0)
- Approvers / Aprobadores: [Aaron B. Roldan (@0zzyt0)](https://github.com/0zzyt0)

**Privacy policy / Política de privacidad**

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it. What each online feature sends, and how to turn it off, is described in the privacy policy shown during installation: [English](NORMAS_Y_PRIVACIDAD.en.md) · [Español](NORMAS_Y_PRIVACIDAD.md) · [Català](NORMAS_Y_PRIVACIDAD.ca.md) · [Français](NORMAS_Y_PRIVACIDAD.fr.md) · [Deutsch](NORMAS_Y_PRIVACIDAD.de.md).

## In English

The English README is here: **[README.md](README.md)**.

## Derechos de terceros

Star Citizen®, Squadron 42®, Roberts Space Industries® y Cloud Imperium® son marcas registradas de Cloud Imperium Rights LLC. Todas las referencias a Star Citizen que aparecen en NOVA AI (logotipos, nombres de naves, personajes, objetos, lugares y demás contenidos del juego) pertenecen a sus legítimos titulares y están sujetas a sus propios derechos de uso. NOVA AI es un proyecto de fans, independiente y sin ánimo de lucro: no está afiliado, patrocinado ni respaldado por Cloud Imperium Games.

Las páginas de consulta [scmdb.net](https://scmdb.net), [UEX Corp](https://uexcorp.space), [Star Citizen Wiki](https://starcitizen.tools), [VerseGuide](https://verseguide.com), StarMap, SPViewer, [Universal Item Finder (CStone)](https://finder.cstone.space) y SC Haulers, así como el sitio de [Roberts Space Industries](https://robertsspaceindustries.com), son propiedad de sus respectivos autores, tienen sus propias condiciones de uso y sus contenidos están protegidos. NOVA AI se limita a **consultarlas en línea y a leer la información que publican**, igual que lo haría cualquier persona desde su navegador: **no modifica, altera ni manipula sus datos, no los redistribuye** (los datos de scmdb.net, con licencia CC BY-NC-ND 4.0, no se incluyen en este repositorio: se descargan en cada equipo) **y no se atribuye su autoría**. Lo mismo se aplica a Google Translate, a los `global.ini` de las comunidades de traducción y a la traducción al español de 0zzyt0.

<p align="center"><b>o7 · Nos vemos en el 'verso</b></p>
