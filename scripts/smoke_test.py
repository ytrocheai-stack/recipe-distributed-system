"""
Smoke-test end-to-end del sistema. No requiere Gemini (usa el servicio 'local').
Imprime PASS/FAIL por cada paso y termina con código != 0 si algo falla.

Uso (con el sistema corriendo):
    pip install requests
    python scripts/smoke_test.py
"""
import os
import sys

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:5000")
TIMEOUT = 30

failures = 0


def check(name, condition, detail=""):
    global failures
    status = "PASS" if condition else "FAIL"
    if not condition:
        failures += 1
    print(f"[{status}] {name}" + (f" -> {detail}" if detail else ""))


def main():
    print(f"Smoke test contra {API_BASE_URL}\n")

    # 1. Health
    try:
        r = requests.get(f"{API_BASE_URL}/health", timeout=TIMEOUT)
    except requests.exceptions.RequestException as exc:
        print(f"[FAIL] health -> no se pudo conectar: {exc}")
        sys.exit(1)
    check("health responde 200", r.status_code == 200, f"HTTP {r.status_code}")
    check("mongodb conectado", r.json().get("mongodb") == "connected")

    # 2. Crear receta
    payload = {
        "title": "Receta de prueba",
        "description": "Generada por smoke_test",
        "ingredients": ["a", "b"],
        "steps": ["paso 1"],
    }
    r = requests.post(f"{API_BASE_URL}/recipes", json=payload, timeout=TIMEOUT)
    check("crear receta -> 201", r.status_code == 201, f"HTTP {r.status_code}")
    recipe_id = r.json().get("id") if r.status_code == 201 else None
    check("la receta tiene id", bool(recipe_id), str(recipe_id))

    if not recipe_id:
        print("\nNo se puede continuar sin id de receta.")
        sys.exit(1)

    # 3. Obtener receta
    r = requests.get(f"{API_BASE_URL}/recipes/{recipe_id}", timeout=TIMEOUT)
    check("obtener receta -> 200", r.status_code == 200)

    # 4. Reseña con servicio local
    review = {
        "author": "smoke",
        "comment": "La receta está muy buena y fácil",
        "sentiment_service": "local",
    }
    r = requests.post(f"{API_BASE_URL}/recipes/{recipe_id}/reviews", json=review, timeout=TIMEOUT)
    check("crear reseña local -> 201", r.status_code == 201, f"HTTP {r.status_code}")
    if r.status_code == 201:
        check(
            "la reseña fue clasificada como positive",
            r.json().get("sentiment") == "positive",
            str(r.json().get("sentiment")),
        )

    # 5. Listar reseñas de la receta
    r = requests.get(f"{API_BASE_URL}/recipes/{recipe_id}/reviews", timeout=TIMEOUT)
    check("listar reseñas de receta -> 200", r.status_code == 200)
    check("hay al menos 1 reseña", isinstance(r.json(), list) and len(r.json()) >= 1)

    # 6. Filtro por sentimiento
    r = requests.get(f"{API_BASE_URL}/reviews", params={"sentiment": "positive"}, timeout=TIMEOUT)
    check("listar reviews positive -> 200", r.status_code == 200)

    # 7. Validaciones de error
    r = requests.get(f"{API_BASE_URL}/recipes/not-an-id", timeout=TIMEOUT)
    check("id inválido -> 400", r.status_code == 400, f"HTTP {r.status_code}")

    r = requests.post(
        f"{API_BASE_URL}/recipes/{recipe_id}/reviews",
        json={"author": "x", "comment": "y", "sentiment_service": "otro"},
        timeout=TIMEOUT,
    )
    check("sentiment_service inválido -> 400", r.status_code == 400, f"HTTP {r.status_code}")

    # 8. Eliminar receta (borra reseñas en cascada)
    r = requests.delete(f"{API_BASE_URL}/recipes/{recipe_id}", timeout=TIMEOUT)
    check("eliminar receta -> 200", r.status_code == 200)

    r = requests.get(f"{API_BASE_URL}/recipes/{recipe_id}", timeout=TIMEOUT)
    check("receta eliminada -> 404", r.status_code == 404)

    print(f"\nResultado: {'TODO OK' if failures == 0 else str(failures) + ' fallo(s)'}")
    sys.exit(0 if failures == 0 else 1)


if __name__ == "__main__":
    main()
