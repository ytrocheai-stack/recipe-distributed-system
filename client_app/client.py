"""
Cliente de consola para Recipe Distributed System.

Permite probar el sistema sin Postman: crear/listar/ver/actualizar/eliminar
recetas, agregar reseñas eligiendo el servicio de sentimiento ('local' o
'gemini') y consultar reseñas.

Uso:
    pip install -r requirements.txt
    python client.py
"""
import json
import os

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:5000")
REQUEST_TIMEOUT = 30


def _print_response(response):
    print(f"\n[HTTP {response.status_code}]")
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print(response.text)
    print()


def _input_list(prompt):
    raw = input(prompt).strip()
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def create_recipe():
    payload = {
        "title": input("Título: ").strip(),
        "description": input("Descripción: ").strip(),
        "ingredients": _input_list("Ingredientes (separados por coma): "),
        "steps": _input_list("Pasos (separados por coma): "),
    }
    _print_response(
        requests.post(f"{API_BASE_URL}/recipes", json=payload, timeout=REQUEST_TIMEOUT)
    )


def list_recipes():
    _print_response(requests.get(f"{API_BASE_URL}/recipes", timeout=REQUEST_TIMEOUT))


def get_recipe():
    recipe_id = input("ID de la receta: ").strip()
    _print_response(
        requests.get(f"{API_BASE_URL}/recipes/{recipe_id}", timeout=REQUEST_TIMEOUT)
    )


def update_recipe():
    recipe_id = input("ID de la receta: ").strip()
    print("Deja vacío un campo para no modificarlo.")
    payload = {}
    title = input("Nuevo título: ").strip()
    if title:
        payload["title"] = title
    description = input("Nueva descripción: ").strip()
    if description:
        payload["description"] = description
    ingredients = _input_list("Nuevos ingredientes (coma): ")
    if ingredients:
        payload["ingredients"] = ingredients
    steps = _input_list("Nuevos pasos (coma): ")
    if steps:
        payload["steps"] = steps
    _print_response(
        requests.put(
            f"{API_BASE_URL}/recipes/{recipe_id}", json=payload, timeout=REQUEST_TIMEOUT
        )
    )


def delete_recipe():
    recipe_id = input("ID de la receta: ").strip()
    _print_response(
        requests.delete(f"{API_BASE_URL}/recipes/{recipe_id}", timeout=REQUEST_TIMEOUT)
    )


def add_review():
    recipe_id = input("ID de la receta: ").strip()
    author = input("Autor: ").strip()
    comment = input("Comentario: ").strip()
    service = ""
    while service not in ("local", "gemini"):
        service = input("Servicio de sentimiento [local/gemini]: ").strip().lower()
        if service not in ("local", "gemini"):
            print("  Debe ser 'local' o 'gemini'.")
    payload = {"author": author, "comment": comment, "sentiment_service": service}
    _print_response(
        requests.post(
            f"{API_BASE_URL}/recipes/{recipe_id}/reviews",
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
    )


def list_recipe_reviews():
    recipe_id = input("ID de la receta: ").strip()
    _print_response(
        requests.get(
            f"{API_BASE_URL}/recipes/{recipe_id}/reviews", timeout=REQUEST_TIMEOUT
        )
    )


def list_all_reviews():
    sentiment = input(
        "Filtrar por sentimiento [positive/negative/neutral o vacío]: "
    ).strip().lower()
    params = {"sentiment": sentiment} if sentiment else None
    _print_response(
        requests.get(f"{API_BASE_URL}/reviews", params=params, timeout=REQUEST_TIMEOUT)
    )


def health():
    _print_response(requests.get(f"{API_BASE_URL}/health", timeout=REQUEST_TIMEOUT))


MENU = """
========= Recipe Distributed System - Cliente =========
1. Crear receta
2. Listar recetas
3. Ver detalle de receta
4. Actualizar receta
5. Eliminar receta
6. Agregar opinión a una receta (elige local/gemini)
7. Ver opiniones de una receta
8. Ver todas las opiniones (con filtro opcional)
9. Verificar estado del sistema (health)
10. Salir
=======================================================
"""


def main():
    actions = {
        "1": create_recipe,
        "2": list_recipes,
        "3": get_recipe,
        "4": update_recipe,
        "5": delete_recipe,
        "6": add_review,
        "7": list_recipe_reviews,
        "8": list_all_reviews,
        "9": health,
    }
    print(f"Conectando a {API_BASE_URL}")
    while True:
        print(MENU)
        choice = input("Elige una opción: ").strip()
        if choice == "10":
            print("¡Hasta luego!")
            break
        action = actions.get(choice)
        if action is None:
            print("Opción inválida.")
            continue
        try:
            action()
        except requests.exceptions.RequestException as exc:
            print(f"\n[ERROR de conexión] No se pudo contactar a la API: {exc}\n")


if __name__ == "__main__":
    main()
