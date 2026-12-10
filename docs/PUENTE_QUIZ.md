# Puente con STAR CITIZEN QUIZ!

NOVA puede presentar el concurso de **STAR CITIZEN QUIZ!** (la app de concursos y sorteos del canal de Twitch): lee las preguntas, cuenta el tiempo y anuncia respuestas, podio y ganadores.

## Cómo funciona

QUIZ! escribe cada frase y se la manda a NOVA por un puente local. NOVA **solo la dice en voz alta** y la enseña en la Cabina.

- Las frases no pasan por la IA ni ejecutan comandos. El chat de Twitch no puede darle órdenes a NOVA.
- NOVA no decide nada del concurso: puntos, tickets, ganadores y premios son cosa de QUIZ!.
- Con NOVA cerrada o el puente apagado, QUIZ! funciona igual con sus propias frases en pantalla.

## Activarlo

1. En NOVA: **Ajustes › 🏆 QUIZ!**, enciende el puente. El puerto de fábrica es 2957; cámbialo si otro programa lo usa.
2. Pulsa **COPIAR LA CLAVE**. La clave no se enseña en pantalla, porque la ventana puede salir en directo.
3. En QUIZ!: **NOVA-AI › Emparejar**, pega la clave y pon el mismo puerto.

**NUEVA CLAVE** invalida la anterior. QUIZ! deja de poder usar el puente hasta que pegues la nueva.

## Seguridad

| Medida | Detalle |
|---|---|
| Solo este PC | Escucha en `127.0.0.1`. En Windows abre el puerto en exclusiva (`SO_EXCLUSIVEADDRUSE`). |
| Apagado de fábrica | Sin encenderlo, no se abre ningún puerto. |
| Clave de emparejamiento | 32 bytes aleatorios (`secrets`), comparada en tiempo constante. Tras 10 intentos fallidos en un minuto, el puente se bloquea 60 s. |
| Sin navegadores | Se rechazan las peticiones con `Origin` o `Sec-Fetch-*`: una página web no puede hacer hablar a NOVA. |
| Host comprobado | Solo `127.0.0.1:<puerto>` o `localhost:<puerto>`, contra el *DNS rebinding*. |
| Límites | Cuerpo de 4 KB como máximo. Frases de 400 caracteres. 6 frases seguidas y 20 por minuto. Los identificadores repetidos se ignoran. Conexiones que no mandan nada se cierran a los 5 s. |
| Texto limpio | Se quitan los caracteres de control e invisibles (incluidos los de cambio de dirección). |
| Copias de seguridad | La clave no viaja en ellas. El puerto y el interruptor son de este PC y no se importan. |

## Protocolo (versión 1)

Todas las peticiones llevan la cabecera `Authorization: Bearer <clave>`. Las respuestas son JSON.

### `GET /quiz/v1/estado`

Devuelve:

```json
{"ok": true, "protocolo": 1, "app": "NOVA AI", "version": "2.1.8", "hablando": false, "volumen_frase": true}
```

### `POST /quiz/v1/decir`

Requiere `Content-Type: application/json`. Cuerpo:

```json
{"v": 1, "id": "quiz-42-q3-open", "tipo": "pregunta", "texto": "Pregunta 3 de 20…"}
```

Campos:

- `id`: de 1 a 64 caracteres entre `A-Z a-z 0-9 _ . : -`. Un `id` repetido no se vuelve a decir.
- `tipo`: de 1 a 32 caracteres entre `a-z 0-9 _`. Solo se usa para el registro.
- `texto`: de 1 a 400 caracteres, en el idioma en que se debe decir.
- `volumen`: entero opcional de 0 a 100 (100 por defecto). Solo se envía si `estado` anuncia `volumen_frase: true`. Se multiplica por el volumen general de NOVA, sin modificarlo. Cero no encola audio. Solo afecta a frases nuevas; no interrumpe audio ya aceptado.
- Si el puente antiguo no anuncia la capacidad, el cliente debe omitir el campo para volumen 100 o abstenerse de enviar la frase. Nunca asumir que un puente antiguo aplicará una atenuación.

Respuestas:

| Código | Significado |
|---|---|
| `202` | Puesta en cola para decirla. |
| `200` con `"repetida": true` | Ya se había recibido ese `id`. |
| `400` | Cuerpo no válido. |
| `401` | Clave incorrecta. |
| `403` | Viene de un navegador o de otro host. |
| `413` | Petición demasiado grande. |
| `415` | No es JSON. |
| `429` | Demasiadas frases; se puede reintentar más tarde con el mismo `id`. |

### `POST /quiz/v1/callar`

Calla a NOVA en el acto. Esto incluye lo que estuviera diciendo por su cuenta.

## Privacidad

El puente no guarda nada. Las frases solo se dicen y salen en la Cabina, como cualquier otra respuesta de NOVA. Pueden incluir el nombre público de Twitch de un participante, por ejemplo el del ganador de un sorteo. QUIZ! nunca manda datos privados: ni correos ni datos de entrega del premio.

## Pruebas

```bash
python -m unittest discover -s tests
```
