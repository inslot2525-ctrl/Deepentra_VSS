"""Regenerate every frontend mock from the real API, so mocks never drift from the backend. Owner: Aditya.
Run after any seed or contract change:  python make_mocks.py
"""
import json
import os

from fastapi.testclient import TestClient

import main

MOCKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "src", "mocks")
ENDPOINTS = {
    "students.json": "/students",
    "flags.json": "/flags",
    "journey_S012.json": "/students/S012/journey",
    "lookalikes_S012.json": "/students/S012/lookalikes",
    "gap_S012.json": "/students/S012/gap",
    "targets_S012.json": "/students/S012/target",
    "effects.json": "/insights/effects",
    "fairness.json": "/insights/fairness",
    "review_S012.json": "/students/S012/review",
    "reviews.json": "/reviews",
    **{f"grade_card_S012_{m}.json": f"/students/S012/grade-card?month={m}" for m in ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]},
}

if __name__ == "__main__":
    os.makedirs(MOCKS, exist_ok=True)
    with TestClient(main.app) as c:
        for name, path in ENDPOINTS.items():
            r = c.get(path)
            r.raise_for_status()
            with open(os.path.join(MOCKS, name), "w", encoding="utf-8") as f:
                json.dump(r.json(), f, ensure_ascii=False, indent=2)
            print(f"{name:24} <- GET {path}")
