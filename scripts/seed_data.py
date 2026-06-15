"""
Carga datos de ejemplo (recetas + reseñas) en el sistema vía la Recipe API.
Útil para preparar una demo rápida.

Uso (con el sistema corriendo):
    pip install requests
    python scripts/seed_data.py
"""
import os
import sys

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:5000")
TIMEOUT = 30

RECIPES = [
    {
        "title": "Pasta Alfredo",
        "description": "Pasta cremosa con pollo",
        "ingredients": ["pasta", "crema", "pollo", "queso"],
        "steps": ["Cocer la pasta", "Preparar la salsa", "Mezclar todo"],
        "reviews": [
            {"author": "Yehoshua", "comment": "La receta está muy buena y fácil", "sentiment_service": "local"},
            {"author": "Ana", "comment": "Quedó horrible y muy salada", "sentiment_service": "local"},
            {"author": "Luis", "comment": "Es una receta normal, sin más", "sentiment_service": "local"},
        ],
    },
    {
        "title": "Tacos al Pastor",
        "description": "Tacos de cerdo marinado con piña",
        "ingredients": ["tortilla", "cerdo", "piña", "cebolla", "cilantro"],
        "steps": ["Marinar la carne", "Asar", "Servir en tortillas"],
        "reviews": [
            {"author": "Mariana", "comment": "Deliciosos y recomendables", "sentiment_service": "local"},
        ],
    },
]


def main():
    print(f"Sembrando datos en {API_BASE_URL} ...")
    try:
        health = requests.get(f"{API_BASE_URL}/health", timeout=TIMEOUT)
        print(f"  health -> HTTP {health.status_code}")
    except requests.exceptions.RequestException as exc:
        print(f"  No se pudo contactar a la API: {exc}")
        sys.exit(1)

    for recipe in RECIPES:
        reviews = recipe.pop("reviews", [])
        resp = requests.post(f"{API_BASE_URL}/recipes", json=recipe, timeout=TIMEOUT)
        if resp.status_code != 201:
            print(f"  Error creando receta '{recipe['title']}': HTTP {resp.status_code} {resp.text}")
            continue
        recipe_id = resp.json()["id"]
        print(f"  Receta creada: {recipe['title']} (id={recipe_id})")

        for review in reviews:
            r = requests.post(
                f"{API_BASE_URL}/recipes/{recipe_id}/reviews", json=review, timeout=TIMEOUT
            )
            if r.status_code == 201:
                print(f"    + reseña ({review['sentiment_service']}) -> {r.json().get('sentiment')}")
            else:
                print(f"    ! reseña falló: HTTP {r.status_code} {r.text}")

    print("Listo. Usa 'GET /recipes' o el cliente para ver los datos.")


if __name__ == "__main__":
    main()
