"""Pruebas de la fuente con licencia (Twelve Data + CoinGecko Pro) sin conectarse a nada.

Las respuestas imitan las formas que documentan Twelve Data y CoinGecko. Correr con:
    python -m pytest tests -q
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "radar"))

import cripto  # noqa: E402
import fuente_licenciada as fl  # noqa: E402
import proveedor  # noqa: E402

HOY = date(2026, 12, 11)


class Resp:
    def __init__(self, data, status=200, texto=None):
        self._data, self.status_code, self.text = data, status, texto if texto is not None else json.dumps(data)

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise fl.requests.HTTPError(str(self.status_code))


def serie(n=2600, desde=50.0, paso=0.02):
    dias = pd.bdate_range(end=pd.Timestamp(HOY), periods=n)
    return [{"datetime": d.strftime("%Y-%m-%d"), "open": "1", "high": "1", "low": "1",
             "close": f"{desde + i * paso:.4f}", "volume": "1000"} for i, d in enumerate(dias)]


ESTAD = {
    "meta": {"symbol": "KO", "currency": "USD"},
    "statistics": {
        "valuations_metrics": {"market_capitalization": 300e9, "enterprise_value": 330e9, "trailing_pe": 25.1,
                               "forward_pe": 22.0, "peg_ratio": 3.1, "price_to_sales_ttm": 6.5, "price_to_book_mrq": 10.2,
                               "enterprise_to_revenue": 7.0, "enterprise_to_ebitda": 20.0},
        "financials": {"gross_margin": 61.5, "profit_margin": 24.0, "operating_margin": 30.0,
                       "return_on_assets_ttm": 8.0, "return_on_equity_ttm": 40.0,
                       "income_statement": {"revenue_ttm": 46e9, "gross_profit_ttm": 28.6e9, "ebitda": 16e9,
                                            "diluted_eps_ttm": 2.5, "quarterly_revenue_growth": 3.0,
                                            "quarterly_earnings_growth_yoy": 5.0},
                       "balance_sheet": {"total_cash_mrq": 12e9, "total_debt_mrq": 44e9, "total_debt_to_equity_mrq": 170.0,
                                         "current_ratio_mrq": 1.1},
                       "cash_flow": {"levered_free_cash_flow_ttm": 9e9}},
        "stock_statistics": {"shares_outstanding": 4.3e9, "short_percent_of_shares_outstanding": 0.8,
                             "percent_held_by_insiders": 0.7, "percent_held_by_institutions": 63.0},
        "stock_price_summary": {"beta": 0.6},
        "dividends_and_splits": {"trailing_annual_dividend_yield": 2.9, "payout_ratio": 68.0,
                                 "ex_dividend_date": "2026-12-20"},
    },
}

PERFIL = {"symbol": "KO", "name": "The Coca-Cola Company", "exchange": "NYSE", "sector": "Consumer Defensive",
          "industry": "Beverages", "employees": 70000, "website": "https://www.coca-colacompany.com",
          "description": "Bebidas.", "type": "Common Stock", "country": "United States"}


def divs():
    out, d = [], date(2016, 3, 1)
    while d < HOY:
        out.append({"ex_date": d.isoformat(), "amount": round(0.35 + (d.year - 2016) * 0.03, 3)})
        d += timedelta(days=91)
    return {"meta": {"symbol": "KO"}, "dividends": list(reversed(out))}


def resultados():
    return {"meta": {"symbol": "KO", "currency": "USD", "period": "Annual"}, "income_statement": [
        {"fiscal_date": f"{y}-12-31", "year": y, "sales": 38e9 + (y - 2021) * 2e9, "cost_of_goods": 15e9,
         "gross_profit": 23e9 + (y - 2021) * 1e9, "operating_expense": {"research_and_development": None},
         "operating_income": 11e9 + (y - 2021) * 0.5e9, "non_operating_interest": {"income": 0.5e9, "expense": 0.9e9},
         "pretax_income": 12e9, "income_tax": 2.2e9, "net_income": 9.5e9 + (y - 2021) * 0.4e9,
         "eps_basic": 2.2 + (y - 2021) * 0.1, "eps_diluted": 2.19 + (y - 2021) * 0.1,
         "diluted_shares_outstanding": 4.3e9, "ebitda": 13e9} for y in (2025, 2024, 2023, 2022, 2021)]}


def balance():
    return {"meta": {"symbol": "KO", "currency": "USD"}, "balance_sheet": [
        {"fiscal_date": f"{y}-12-31", "year": y,
         "assets": {"current_assets": {"cash_and_cash_equivalents": 9e9, "other_short_term_investments": 3e9,
                                       "inventory": 4e9, "total_current_assets": 28e9},
                    "non_current_assets": {"goodwill": 18e9, "intangible_assets": 14e9}, "total_assets": 100e9},
         "liabilities": {"current_liabilities": {"short_term_debt": 4e9, "total_current_liabilities": 25e9},
                         "non_current_liabilities": {"long_term_debt": 40e9}, "total_liabilities": 74e9},
         "shareholders_equity": {"total_shareholders_equity": 26e9, "retained_earnings": 70e9}}
        for y in (2025, 2024, 2023, 2022, 2021)]}


def flujo():
    return {"meta": {"symbol": "KO", "currency": "USD"}, "cash_flow": [
        {"fiscal_date": f"{y}-12-31", "year": y, "free_cash_flow": 9e9,
         "operating_activities": {"operating_cash_flow": 11e9, "stock_based_compensation": 0.3e9},
         "investing_activities": {"capital_expenditures": -2e9},
         "financing_activities": {"common_dividends": -8e9, "common_stock_repurchase": -1e9}}
        for y in (2025, 2024, 2023, 2022, 2021)]}


class TD:
    """Imita la API de Twelve Data y anota qué se consultó."""

    def __init__(self, tipo_serie="Common Stock"):
        self.llamadas = []
        self.tipo_serie = tipo_serie

    def __call__(self, url, params=None, headers=None, timeout=None):
        params = params or {}
        ruta = url.rsplit("/", 1)[-1]
        self.llamadas.append((ruta, params.get("symbol")))
        assert params.get("apikey") == "clave-de-prueba"
        if "fredgraph" in url:
            return Resp(None, texto="observation_date,DGS10\n2026-12-09,4.10\n2026-12-10,4.20\n")
        if ruta == "time_series":
            assert params["order"] == "asc"
            return Resp({"meta": {"symbol": params["symbol"], "currency": "USD", "type": self.tipo_serie},
                         "values": serie(), "status": "ok"})
        if ruta == "statistics":
            return Resp(ESTAD)
        if ruta == "profile":
            return Resp(PERFIL)
        if ruta == "dividends":
            return Resp(divs())
        if ruta == "income_statement":
            return Resp(resultados())
        if ruta == "balance_sheet":
            return Resp(balance())
        if ruta == "cash_flow":
            return Resp(flujo())
        if ruta == "quote":
            syms = params["symbol"].split(",")
            data = {s: {"symbol": s, "close": "101.5", "percent_change": "1.25"} for s in syms}
            return Resp(data[syms[0]] if len(syms) == 1 else data)
        raise AssertionError(f"ruta inesperada {url}")


def fred_o_td(td):
    def f(url, params=None, headers=None, timeout=None):
        if "fredgraph" in url:
            return Resp(None, texto="observation_date,DGS10\n2026-12-09,4.10\n2026-12-10,4.20\n")
        return td(url, params, headers, timeout)
    return f


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    monkeypatch.setenv("TWELVEDATA_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(fl, "FICHAS", tmp_path)
    monkeypatch.setattr(fl.time, "sleep", lambda s: None)
    cfg = {"tasa_descuento": 9, "crecimiento_terminal": 2.5,
           "fuente": {"creditos_por_minuto": 10000, "renovar_fundamentales_cada": 1, "diferencia_aaa": 0.8}}
    fl.configurar(cfg)
    return cfg


def test_accion_completa(entorno):
    td = TD()
    with mock.patch.object(fl.requests, "get", side_effect=td):
        a = fl.leer_activo("KO", 5.0, entorno, HOY)
    fc = a.pop("_ficha")
    assert a["fuente"] == "twelvedata" and a["tipo"] == "EQUITY" and a["moneda"] == "USD"
    assert a["precio"] == pytest.approx(50 + 2599 * 0.02)
    assert a["target"] is None and a["consenso"] is None
    assert a["eps"] == 2.5 and a["pe"] == 25.1 and a["payout"] == 68.0
    assert a["yield"] and 0 < a["yield"] < 25 and a["yield5"]
    assert a["prox_div"] == "2026-12-20"
    assert a["g_fuente"].startswith("histórico") and 0 <= a["g"] <= 15
    assert a["graham"] and a["dcf"]
    assert len(a["serie"]) == 120 and a["ma200"] and a["rsi"] is not None
    m = fc["metricas"]
    # Porcentajes de Twelve Data pasados a fracción, como en las fichas de siempre
    assert m["margen_neto"] == pytest.approx(0.24) and m["roe"] == pytest.approx(0.40)
    assert m["margen_bruto"] == pytest.approx(28.6 / 46, abs=1e-4)
    assert m["rend_dividendo"] == pytest.approx(2.9) and m["deuda_patrimonio"] == pytest.approx(1.7)
    assert m["deuda_neta_ebitda"] == pytest.approx((44 - 12) / 16, abs=0.01)
    assert fc["anual"]["resultados"]["periodos"] == ["2021-12", "2022-12", "2023-12", "2024-12", "2025-12"]
    assert fc["anual"]["balance"]["filas"]["deuda"][0] == 44e9
    assert fc["ratios"] and fc["calidad"]["puntos"] is not None
    assert fc["perfil"]["moneda_balance"] == "USD" and fc["perfil"]["industria"] == "Beverages"
    assert "estimaciones" not in fc and "trimestral" not in fc
    rutas = {r for r, _ in td.llamadas}
    assert rutas == {"time_series", "statistics", "profile", "dividends", "income_statement", "balance_sheet", "cash_flow"}


def test_fuera_de_turno_reusa_ficha_propia_y_no_la_de_yahoo(entorno, tmp_path):
    entorno["fuente"]["renovar_fundamentales_cada"] = 10 ** 9  # nunca le toca
    (tmp_path / "KO.json").write_text(json.dumps({"tk": "KO", "anual": {"resultados": {"periodos": ["x"], "filas": {"ventas": [1]}}},
                                                  "perfil": {"nombre": "Yahoo"}}))
    td = TD()
    with mock.patch.object(fl.requests, "get", side_effect=td):
        a = fl.leer_activo("KO", 5.0, entorno, HOY)
    fc = a.pop("_ficha")
    assert fc.get("anual") == {}, "una ficha de Yahoo no se reutiliza"
    assert {r for r, _ in td.llamadas} == {"time_series", "statistics", "profile", "dividends"}

    # La ficha que armó Twelve Data sí se reutiliza: ni perfil, ni dividendos, ni estados.
    fc["fuente"] = "twelvedata"
    fc["anual"] = {"resultados": {"periodos": ["2025-12"], "filas": {"ventas": [46e9], "bpa": [2.5]}}}
    (tmp_path / "KO.json").write_text(json.dumps(fc))
    td2 = TD()
    with mock.patch.object(fl.requests, "get", side_effect=td2):
        b = fl.leer_activo("KO", 5.0, entorno, HOY)
    assert {r for r, _ in td2.llamadas} == {"time_series", "statistics"}
    assert b["_ficha"]["anual"]["resultados"]["filas"]["ventas"] == [46e9]
    assert b["yield"] == a["yield"]


def test_etf_y_simbolos(entorno):
    td = TD(tipo_serie="ETF")
    with mock.patch.object(fl.requests, "get", side_effect=td):
        a = fl.leer_activo("BRK-B", 5.0, entorno, HOY)
    assert a["tipo"] == "ETF" and a["graham"] is None and "anual" not in a["_ficha"]
    assert all(s == "BRK.B" for _, s in td.llamadas)
    assert fl.es_merval("GGAL.BA") and not fl.es_merval("GGAL")


def test_error_de_la_api_se_informa(entorno):
    def falla(url, params=None, headers=None, timeout=None):
        return Resp({"code": 404, "message": "symbol not found", "status": "error"})
    with mock.patch.object(fl.requests, "get", side_effect=falla):
        with pytest.raises(RuntimeError, match="symbol not found"):
            fl.leer_activo("XXXX", 5.0, entorno, HOY)


def test_cotizaciones_mercados_y_tasa(entorno):
    td = TD()
    with mock.patch.object(fl.requests, "get", side_effect=fred_o_td(td)):
        q = fl.cotizaciones(["KO", "BRK.B"])
        assert set(q) == {"KO", "BRK.B"}
        uno = fl.cotizaciones(["KO"])
        assert uno["KO"]["close"] == "101.5"
        mer = fl.mercados()
        assert fl.tasa_aaa(entorno) == 5.0
    tks = [m["tk"] for m in mer]
    assert "SPY" in tks and "DGS10" in tks and not any(t.startswith("^") for t in tks)
    assert next(m for m in mer if m["tk"] == "DGS10")["valor"] == 4.2


def test_limite_de_creditos_espera(monkeypatch):
    reloj = [0.0]
    esperas = []
    monkeypatch.setattr(fl.time, "monotonic", lambda: reloj[0])

    def dormir(s):
        esperas.append(s)
        reloj[0] += s
    monkeypatch.setattr(fl.time, "sleep", dormir)
    lim = fl.LimiteCreditos(100)
    lim.esperar(60)
    lim.esperar(40)
    assert not esperas
    lim.esperar(50)  # se pasaría de 100 en el mismo minuto
    assert esperas and reloj[0] >= 61


def test_turnos_reparten_la_semana():
    tks = [f"T{i}" for i in range(500)]
    por_dia = [sum(fl.toca_hoy(t, HOY + timedelta(days=d), 5) for t in tks) for d in range(5)]
    assert sum(por_dia) == 500 and min(por_dia) > 60


def test_proveedor_elige_por_secret(monkeypatch):
    monkeypatch.delenv("TWELVEDATA_API_KEY", raising=False)
    monkeypatch.delenv("COINGECKO_API_KEY", raising=False)
    assert not proveedor.acciones_licenciadas({})
    assert proveedor.fuentes({})["modo"] == "personal"
    with pytest.raises(SystemExit):
        proveedor.acciones_licenciadas({"fuente": {"modo": "licenciada"}})
    monkeypatch.setenv("TWELVEDATA_API_KEY", "x")
    monkeypatch.setenv("COINGECKO_API_KEY", "y")
    assert proveedor.licenciada({})
    assert not proveedor.acciones_licenciadas({"fuente": {"modo": "yahoo"}})
    f = proveedor.fuentes({})
    assert f["modo"] == "licenciada" and [x["nombre"] for x in f["atribuciones"]] == ["Twelve Data", "CoinGecko", "alternative.me"]


def test_cripto_con_clave_pro(monkeypatch):
    monkeypatch.setenv("COINGECKO_API_KEY", "pro-123")
    monkeypatch.setattr(cripto.time, "sleep", lambda s: None)
    vistos = []

    def get(url, params=None, headers=None, timeout=None):
        vistos.append((url, headers))
        assert "yahoo" not in url
        if url.endswith("/coins/markets"):
            return Resp([{"id": "bitcoin", "symbol": "btc", "name": "Bitcoin", "current_price": 100000, "market_cap_rank": 1,
                          "market_cap": 2e12, "price_change_percentage_30d_in_currency": 5}])
        if "market_chart" in url:
            t0 = pd.Timestamp("2024-12-11").value // 10 ** 6
            return Resp({"prices": [[t0 + i * 86400000, 60000 + i * 50] for i in range(731)]})
        raise AssertionError(url)
    with mock.patch.object(cripto.requests, "get", side_effect=get), \
            mock.patch.dict(sys.modules, {"yfinance": None}):
        lista = cripto.ranking(1, [])
        a = cripto.evaluar_cripto(lista[0], cripto.historial(lista[0]))
    assert all(u.startswith(cripto.CG_PRO) and h.get("x-cg-pro-api-key") == "pro-123" for u, h in vistos)
    assert a["ma200"] and a["mayer"] and a["ma200s"] is None and len(a["serie"]) >= 24


def test_cripto_sin_clave_sigue_igual(monkeypatch):
    monkeypatch.delenv("COINGECKO_API_KEY", raising=False)
    assert cripto.url_base() == cripto.CG and "x-cg-pro-api-key" not in cripto._cabeceras()


def test_main_licenciado_saltea_merval_y_no_usa_yahoo(tmp_path, monkeypatch):
    """Corre el radar entero con todo simulado: ni Yahoo ni DolarApi, y sin acciones en pesos."""
    import main as radar

    monkeypatch.setenv("TWELVEDATA_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("COINGECKO_API_KEY", "pro-123")
    for v in ("CARTERA_JSON", "TELEGRAM_TOKEN", "GITHUB_EVENT_NAME"):
        monkeypatch.delenv(v, raising=False)
    (tmp_path / "docs" / "fichas").mkdir(parents=True)
    (tmp_path / "docs" / "fichas" / "GGAL.BA.json").write_text("{}")
    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    cfg["activos"] = [{"tk": "KO", "clase": "div", "ratio": 5.0}, {"tk": "GGAL.BA", "clase": "merval"}]
    cfg["cripto"] = {"top": 1, "extra": []}
    cfg["fuente"]["renovar_fundamentales_cada"] = 1
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    previo = {"activos": {"GGAL.BA": {"tk": "GGAL.BA", "precio": 5000}, "KO": {"tk": "KO", "precio": 60, "nombre": "Yahoo"}},
              "senales": [], "mep": 1200, "mercados": [{"tk": "^GSPC"}]}
    (tmp_path / "docs" / "data.json").write_text(json.dumps(previo))
    monkeypatch.setattr(radar, "RAIZ", tmp_path)
    monkeypatch.setattr(radar, "DATA", tmp_path / "docs" / "data.json")
    monkeypatch.setattr(radar, "FICHAS", tmp_path / "docs" / "fichas")
    monkeypatch.setattr(fl, "FICHAS", tmp_path / "docs" / "fichas")
    monkeypatch.setattr(fl.time, "sleep", lambda s: None)
    monkeypatch.setattr(cripto.time, "sleep", lambda s: None)
    monkeypatch.setitem(sys.modules, "yfinance", None)  # si algo intentara usar Yahoo, falla

    td = TD()

    def get(url, params=None, headers=None, timeout=None):
        if "fredgraph" in url:
            return Resp(None, texto="observation_date,DGS10\n2026-12-09,4.10\n2026-12-10,4.20\n")
        if "alternative.me" in url:
            return Resp({"data": [{"value": "40", "value_classification": "Fear"}]})
        if "coingecko" in url:
            assert url.startswith(cripto.CG_PRO)
            if url.endswith("/coins/markets"):
                return Resp([{"id": "bitcoin", "symbol": "btc", "name": "Bitcoin", "current_price": 100000,
                              "market_cap_rank": 1, "market_cap": 2e12}])
            t0 = pd.Timestamp("2024-12-11").value // 10 ** 6
            return Resp({"prices": [[t0 + i * 86400000, 60000 + i * 50] for i in range(731)]})
        if "twelvedata" in url:
            return td(url, params, headers, timeout)
        raise AssertionError(f"no debería consultar {url}")

    with mock.patch("requests.get", side_effect=get), mock.patch.object(radar, "url_pagina", lambda: "https://x"):
        radar.main()
    data = json.loads((tmp_path / "docs" / "data.json").read_text())
    assert set(data["activos"]) == {"KO", "BTC"}
    assert data["activos"]["KO"]["fuente"] == "twelvedata" and data["activos"]["KO"]["precio_cedear_ars"] is None
    assert data["mep"] is None and data["aaa"] == 5.0 and "Tesoro" in data["aaa_fuente"]
    assert data["fuentes"]["modo"] == "licenciada"
    assert all(not m["tk"].startswith("^") for m in data["mercados"])
    assert not (tmp_path / "docs" / "fichas" / "GGAL.BA.json").exists()
    ficha = json.loads((tmp_path / "docs" / "fichas" / "KO.json").read_text())
    assert ficha["fuente"] == "twelvedata" and ficha["serie"]


def test_precios_licenciado(tmp_path, monkeypatch):
    import precios

    monkeypatch.setenv("TWELVEDATA_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("COINGECKO_API_KEY", "pro-123")
    (tmp_path / "docs").mkdir()
    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    cfg["activos"] = [{"tk": "KO"}, {"tk": "BRK-B"}, {"tk": "GGAL.BA"}]
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    (tmp_path / "docs" / "data.json").write_text(json.dumps({"activos": {"BTC": {"clase": "cripto", "cg_id": "bitcoin"}}}))
    monkeypatch.setattr(precios, "RAIZ", tmp_path)
    monkeypatch.setattr(precios, "SALIDA", tmp_path / "docs" / "precios.json")
    monkeypatch.setitem(sys.modules, "yfinance", None)
    td = TD()

    def get(url, params=None, headers=None, timeout=None):
        if "fredgraph" in url:
            return Resp(None, texto="observation_date,DGS10\n2026-12-09,4.10\n2026-12-10,4.20\n")
        if "simple/price" in url:
            assert headers.get("x-cg-pro-api-key") == "pro-123"
            return Resp({"bitcoin": {"usd": 101000, "usd_24h_change": 1.234}})
        return td(url, params, headers, timeout)
    with mock.patch("requests.get", side_effect=get):
        precios.main()
    px = json.loads((tmp_path / "docs" / "precios.json").read_text())
    assert set(px["precios"]) == {"KO", "BRK-B"} and px["fuente"] == "twelvedata"
    assert px["cripto"]["BTC"] == {"p": 101000.0, "ch": 1.23}
    assert any(m["tk"] == "SPY" for m in px["mercados"])
    cotizados = [s for r, s in td.llamadas if r == "quote"]
    assert "GGAL.BA" not in ",".join(cotizados) and "BRK.B" in ",".join(cotizados)


def test_resumen_email_con_atribuciones():
    import resumen_email

    d = {"actualizado": "2026-12-11T10:30-03:00", "activos": {}, "senales": [], "mercados": [
        {"tk": "SPY", "nombre": "S&P 500 (SPY)", "valor": 600.1, "ch": 0.5},
        {"tk": "DGS10", "nombre": "Bono", "valor": 4.2, "ch": 1.0}]}
    with mock.patch.dict(os.environ, {"TWELVEDATA_API_KEY": "x", "COINGECKO_API_KEY": "y"}):
        d["fuentes"] = proveedor.fuentes({})
    _asunto, cuerpo, texto = resumen_email.armar(d)
    assert "Data provided by Twelve Data" in cuerpo and "Data provided by CoinGecko" in texto
    assert "Tasa 10 años EE.UU." in texto and "S&amp;P 500 (SPY)" in cuerpo
