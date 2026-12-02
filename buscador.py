"""Buscador tolerante de canciones: encuentra la canción aunque el nombre esté mal escrito.

Es un ejemplo de búsqueda informada (tema 2.1 del Proyecto Integrador, Etapa 2):
    - estados:   cada canción de la carpeta es una posible respuesta
    - heurística: qué tan parecido es lo que escribió el usuario al título (distancia de Levenshtein)
    - objetivo:  la canción con la mejor calificación
Así "shuman galina" encuentra "04 Schumann - La gallina ciega" aunque tenga dos errores.

Uso:
    python buscador.py musica shuman galina      # busca en la carpeta musica
    python buscador.py musica                    # pregunta qué buscar (Enter vacío para salir)
    python buscador.py --prueba                  # autoverificación
"""
import os
import sys
import unicodedata

from reproductor import EXTENSIONES      # mismos formatos de audio que el reproductor

UMBRAL = 0.65    # calificación mínima (0 a 1) para mostrar un resultado


def normalizar(texto):
    """Minúsculas y sin acentos: 'Cítara' -> 'citara'."""
    sin_acentos = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn")


def palabras(texto):
    return [p for p in "".join(c if c.isalnum() else " " for c in normalizar(texto)).split() if p]


def levenshtein(a, b):
    """Cuántas letras hay que insertar, borrar o cambiar para pasar de a a b.

    Programación dinámica: solo se guarda la fila anterior de la tabla, O(len(a)·len(b)) en tiempo.
    """
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        for j, cb in enumerate(b, 1):
            actual.append(min(anterior[j] + 1,                 # borrar
                              actual[j - 1] + 1,               # insertar
                              anterior[j - 1] + (ca != cb)))   # cambiar (o nada si son iguales)
        anterior = actual
    return anterior[-1]


def parecido(p, q):
    """De 0 a 1: 1 es idéntica. Si p es el inicio de q ('schu' en 'schumann') cuenta como 1."""
    if q.startswith(p):
        return 1.0
    return 1 - levenshtein(p, q) / max(len(p), len(q))


def calificar(consulta, titulo):
    """Promedio, palabra por palabra de la consulta, de su mejor parecido con una palabra del título."""
    buscadas, del_titulo = palabras(consulta), palabras(titulo)
    if not buscadas or not del_titulo:
        return 0.0
    return sum(max(parecido(p, q) for q in del_titulo) for p in buscadas) / len(buscadas)


def buscar(consulta, titulos):
    """Lista de (calificación, título) que pasan el umbral, de la mejor a la peor."""
    resultados = [(calificar(consulta, t), t) for t in titulos]
    return sorted((r for r in resultados if r[0] >= UMBRAL), key=lambda r: -r[0])


def titulos_de(carpeta):
    return sorted(os.path.splitext(f)[0] for f in os.listdir(carpeta)
                  if f.lower().endswith(EXTENSIONES) and not f.startswith("."))


def mostrar(consulta, titulos):
    resultados = buscar(consulta, titulos)
    if not resultados:
        print(f'  sin resultados para "{consulta}"')
    for calificacion, titulo in resultados:
        print(f"  {calificacion:4.0%}  {titulo}")


def prueba():
    assert levenshtein("shuman", "schumann") == 2
    assert levenshtein("", "abc") == 3 and levenshtein("gato", "gato") == 0
    assert normalizar("Cítara") == "citara"
    titulos = ["01 Clementi - Sonatina en Do, Vivace", "02 Milhaud - Tambourin", "03 Mussorgsky - Promenade",
               "04 Schumann - La gallina ciega", "05 Schumann - Caballero del caballito",
               "06 Strauss - Bosques de Viena (cítara)"]
    assert buscar("shuman galina", titulos)[0][1] == "04 Schumann - La gallina ciega"
    assert buscar("musorski", titulos)[0][1] == "03 Mussorgsky - Promenade"
    assert buscar("citara", titulos)[0][1] == "06 Strauss - Bosques de Viena (cítara)"
    assert buscar("tamburin", titulos)[0][1] == "02 Milhaud - Tambourin"
    assert {t for _, t in buscar("schu", titulos)} == {titulos[3], titulos[4]}
    assert buscar("beethoven", titulos) == []
    assert len(buscar("viena", titulos)) == 1, "ciega no se parece lo suficiente a viena"
    print("prueba: todo correcto")


if __name__ == "__main__":
    if "--prueba" in sys.argv:
        prueba()
    elif len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    elif len(sys.argv) > 2:
        mostrar(" ".join(sys.argv[2:]), titulos_de(sys.argv[1]))
    else:
        titulos = titulos_de(sys.argv[1])
        while consulta := input("Buscar: ").strip():
            mostrar(consulta, titulos)
