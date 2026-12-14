"""Elige de dónde salen los datos.

- Acciones y ETFs: Twelve Data si existe el secret TWELVEDATA_API_KEY; si no, Yahoo Finance (uso personal).
- Criptomonedas: CoinGecko con clave paga si existe COINGECKO_API_KEY; si no, la API gratuita (uso personal).

config.json -> "fuente": {"modo": "auto" | "yahoo" | "licenciada"}
  auto        usa la fuente con licencia cuando está la clave (lo normal)
  yahoo       fuerza Yahoo aunque esté la clave
  licenciada  exige la clave: si falta, el radar se detiene en vez de publicar datos de Yahoo
"""
from __future__ import annotations

import os

ATRIB_COINGECKO = {"nombre": "CoinGecko", "url": "https://www.coingecko.com", "texto": "Data provided by CoinGecko"}
ATRIB_FNG = {"nombre": "alternative.me", "url": "https://alternative.me/crypto/fear-and-greed-index/",
             "texto": "Índice de Miedo y Codicia: alternative.me"}


def _modo(cfg: dict) -> str:
    return ((cfg or {}).get("fuente") or {}).get("modo", "auto")


def acciones_licenciadas(cfg: dict) -> bool:
    modo = _modo(cfg)
    hay = bool(os.getenv("TWELVEDATA_API_KEY", "").strip())
    if modo == "licenciada" and not hay:
        raise SystemExit("config pide fuente licenciada pero falta el secret TWELVEDATA_API_KEY")
    return modo != "yahoo" and hay


def cripto_licenciada(cfg: dict) -> bool:
    modo = _modo(cfg)
    hay = bool(os.getenv("COINGECKO_API_KEY", "").strip())
    if modo == "licenciada" and not hay:
        raise SystemExit("config pide fuente licenciada pero falta el secret COINGECKO_API_KEY")
    return modo != "yahoo" and hay


def licenciada(cfg: dict) -> bool:
    """El sitio se considera 'con licencia' solo si las dos fuentes lo están."""
    return acciones_licenciadas(cfg) and cripto_licenciada(cfg)


def fuentes(cfg: dict) -> dict:
    """Lo que el sitio muestra como origen de los datos (y las atribuciones que piden los proveedores)."""
    from fuente_licenciada import ATRIBUCION as ATRIB_TD

    acc, cri = acciones_licenciadas(cfg), cripto_licenciada(cfg)
    atrib = ([ATRIB_TD] if acc else []) + ([ATRIB_COINGECKO] if cri else []) + [ATRIB_FNG]
    return {"modo": "licenciada" if acc and cri else ("mixta" if acc or cri else "personal"),
            "acciones": "twelvedata" if acc else "yahoo", "cripto": "coingecko_pro" if cri else "coingecko_demo",
            "atribuciones": atrib}
