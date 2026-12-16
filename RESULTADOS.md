# Resultados de la fase 4

## Medidas

recall@3 con las 15 preguntas de `datos/preguntas.json`. Fragmentos de 600
caracteres como mucho. Al menos cuatro filas, y al menos una configuración
medida sin solape y con solape.

| Tamaño | Solape | Fragmentos | recall@3 |
|---:|---:|---:|---:|
| 300 | 0 | 387 | 0.47 |
| 300 | 60 | 480 | 0.73 |
| 500 | 0 | 232 | 0.6 |
| 500 | 100 | 288 | 0.87 |

## Configuración elegida

`TAMANO = 500` · `SOLAPE = 100`

Por qué (tres o cuatro líneas):
Porque tras hacer las pruebas son los parametros de configuracion que me ha generado un mayor recall de entre todas las configuraciones que se han probado.


## ¿Qué preguntas fallan y por qué?

Mira qué devuelve `buscar()` para una pregunta que falle con tu configuración.
¿Está la respuesta cerca, en el fragmento de al lado? ¿La pregunta usa palabras
que no aparecen en los apuntes?

Con TAMANO = 500 y SOLAPE = 100, fallan 2 de las 15 preguntas según la métrica de la práctica.

1. ¿Por qué no se debe usar KEYS en producción? 
El buscador devuelve los fragmentos 15, 9 y 10 de Redis. Los tres hablan de claves, pero ninguno explica que KEYS recorre todo el espacio de claves. Esa explicación está en el fragmento 40, lejos de los tres recuperados. El buscador encuentra el tema correcto, pero no el motivo por el que se desaconseja usar ese comando.

2. ¿Qué orden bloqueante saca el elemento de mayor prioridad y espera si la cola está vacía? 
El primer resultado, el fragmento 34, sí contiene la respuesta: BZPOPMAX. Incluso muestra un ejemplo en el que espera si la cola está vacía. Sin embargo, la frase que comprueba acierta(versiones bloqueantes), está en el fragmento 35, justo al lado. Por eso la métrica cuenta la pregunta como fallo aunque el primer resultado permita responderla.