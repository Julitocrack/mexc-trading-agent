"""Toma capturas del dashboard local (http://127.0.0.1:5173) para el README.

Usa un navegador sin ventana; la API key se lee de backend/.env y se escribe en el formulario de la UI local
(no se imprime ni se guarda en las capturas). Requiere el backend y la UI en ejecución.
Uso: backend/.venv/bin/python scripts/capturas_dashboard.py
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"
URL = "http://127.0.0.1:5173"
KEY = next(l.split("=", 1)[1].strip() for l in (ROOT / "backend/.env").read_text().splitlines() if l.startswith("API_KEY="))

OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1360, "height": 900}, device_scale_factor=2, locale="es-MX",
                    color_scheme="light")
    pg.goto(URL)
    pg.fill("input[type=password]", KEY)
    pg.click("button.primary")
    pg.wait_for_selector("text=Cómo decide el agente", timeout=30000)
    pg.wait_for_selector("svg[aria-label='Precio de BTC con su promedio y las operaciones del agente']", timeout=30000)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=OUT / "dashboard_completo.png", full_page=True)
    pg.locator("section.hero").screenshot(path=OUT / "dashboard_estado.png")
    pg.locator("section.panel", has_text="Cómo decide el agente").screenshot(path=OUT / "dashboard_como_decide.png")
    pg.locator("section.panel", has_text="Precio de BTC y decisiones").screenshot(path=OUT / "dashboard_precio.png")
    pg.locator("section.panel", has_text="Historial de decisiones").screenshot(path=OUT / "dashboard_historial.png")
    # Asistente: una pregunta sugerida y su respuesta
    pg.click("button.chip-btn:has-text('¿Cómo vamos?')")
    pg.wait_for_function("document.querySelectorAll('.msg.assistant:not(.typing)').length >= 2 && !document.querySelector('.typing')",
                         timeout=180000)
    pg.wait_for_timeout(800)
    pg.locator("section.chat").screenshot(path=OUT / "dashboard_asistente.png")
    b.close()
print("Capturas guardadas en", OUT)
