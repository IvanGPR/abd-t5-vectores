"""Pregúntale a los apuntes. Buscador semántico sobre Qdrant."""

import json
from pathlib import Path

from qdrant_client import QdrantClient, models

URL_QDRANT = "http://localhost:6333"
COLECCION = "apuntes"
MODELO = "intfloat/multilingual-e5-small"
TAMANO = 500
SOLAPE = 100


def cargar_modelo():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODELO)


def vectorizar_fragmentos(modelo, textos):
    vectores = modelo.encode(
        ["passage: " + t for t in textos], normalize_embeddings=True
    )
    return [v.tolist() for v in vectores]


def vectorizar_pregunta(modelo, pregunta):
    return modelo.encode("query: " + pregunta, normalize_embeddings=True).tolist()


def dimension(modelo):
    return len(vectorizar_pregunta(modelo, "dimensión"))


# Fase 1 · Leer y trocear
def leer_apuntes(carpeta):
    apuntes = {}
    for ruta in sorted(Path(carpeta).glob("*.md")):
        if ruta.is_file():
            tema = ruta.stem
            apuntes[tema] = ruta.read_text(encoding="utf-8")
    return apuntes

def trocear(texto, tamano, solape):
    if not 0 <= solape < tamano:
        raise ValueError("Se requiere 0 <= solape < tamano")
    fragmentos = []
    paso = tamano - solape
    for inicio in range(0, len(texto), paso):
        fragmentos.append(texto[inicio:inicio + tamano])
        if inicio + tamano >= len(texto):
            break
    return fragmentos


# Fase 2 · Guardar en Qdrant
def crear_coleccion(cliente, nombre, dim):
    if cliente.collection_exists(nombre):
        cliente.delete_collection(nombre)
    cliente.create_collection(
        collection_name=nombre,
        vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE),
    )
    cliente.create_payload_index(
        collection_name=nombre,
        field_name="tema",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True,
    )


def indexar(cliente, nombre, modelo, apuntes, tamano, solape, trocea=trocear):
    if not 0 <= solape < tamano:
        raise ValueError("Se requiere 0 <= solape < tamano")
    crear_coleccion(cliente, nombre, dimension(modelo))
    total = 0
    for tema, texto in apuntes.items():
        fragmentos = trocea(texto, tamano, solape)
        if not fragmentos:
            continue
        vectores = vectorizar_fragmentos(modelo, fragmentos)
        puntos = []
        for posicion, fragmento in enumerate(fragmentos):
            punto = models.PointStruct(
                id=total + posicion,
                vector=vectores[posicion],
                payload={"tema": tema, "posicion": posicion, "texto": fragmento},
            )
            puntos.append(punto)

        cliente.upsert(collection_name=nombre, points=puntos, wait=True)
        total += len(puntos)
    return total


# Fase 3 · Buscar
def buscar(cliente, nombre, modelo, pregunta, k=3, tema=None):
    filtro = None
    if tema is not None:
        filtro = models.Filter(must=[
            models.FieldCondition(key="tema", match=models.MatchValue(value=tema))
        ])
    res = cliente.query_points(
        collection_name=nombre,
        query=vectorizar_pregunta(modelo, pregunta),
        query_filter=filtro,
        limit=k,
        with_payload=True,
    )

    resultados = []
    for p in res.points:
        resultados.append({
            "tema": p.payload["tema"],
            "posicion": p.payload["posicion"],
            "texto": p.payload["texto"],
            "puntuacion": p.score,
        })
    return resultados


# Fase 4 · Medir
def leer_preguntas(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def acierta(resultados, evidencia):
    for resultado in resultados:
        for frase in evidencia:
            if frase in resultado["texto"]:
                return True
    return False


def recall_at_k(cliente, nombre, modelo, preguntas, k=3):
    if not preguntas:
        return 0.0
    aciertos = 0
    for pregunta in preguntas:
        resultados = buscar(cliente, nombre, modelo, pregunta["pregunta"], k=k)
        if acierta(resultados, pregunta["evidencia"]):
            aciertos += 1
    return aciertos / len(preguntas)


# Fase 5 · Trocear respetando los párrafos
def trocear_por_parrafos(texto, tamano, solape):
    if not 0 <= solape < tamano:
        raise ValueError("Se requiere 0 <= solape < tamano")
    fragmentos = []
    actual = ""
    for parrafo in texto.split("\n\n"):
        if not parrafo:
            continue
        if actual and len(actual) + 2 + len(parrafo) <= tamano:
            actual += "\n\n" + parrafo
            continue
        if actual:
            fragmentos.append(actual)
        if len(parrafo) > tamano:
            fragmentos.extend(trocear(parrafo, tamano, solape))
            actual = ""
        else:
            actual = parrafo
    if actual:
        fragmentos.append(actual)
    return fragmentos


if __name__ == "__main__":
    import sys

    aqui = Path(__file__).resolve().parent
    cliente = QdrantClient(url=URL_QDRANT)
    modelo = cargar_modelo()
    apuntes = leer_apuntes(aqui / "datos" / "apuntes")
    n = indexar(cliente, COLECCION, modelo, apuntes, TAMANO, SOLAPE)
    print(f"{n} fragmentos indexados")
    pregunta = " ".join(sys.argv[1:]) or "¿Qué es el teorema CAP?"
    for r in buscar(cliente, COLECCION, modelo, pregunta):
        print(f"\n[{r['tema']} · {r['puntuacion']:.3f}]\n{r['texto']}")
