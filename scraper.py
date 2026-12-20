#!/usr/bin/env python3
"""Relève les prix Snkrdunk des cartes de cards.csv et les ajoute à prices.csv.

cards.csv : une carte par ligne, avec l'adresse de sa page Snkrdunk (colonne url).
Le script retrouve tout seul le numéro utilisé par l'API et le garde dans catalog.csv.
"""
import csv, html, json, re, statistics, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
CARDS, PRICES, CATALOG = ROOT / "cards.csv", ROOT / "prices.csv", ROOT / "catalog.csv"
N_TRADES = 5  # le prix = médiane des N dernières ventes dans l'état voulu
PAUSE = 1.5
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
PRICE_FIELDS = ["date", "product_id", "condition", "median_jpy", "last_jpy", "last_sold_at", "trades_used"]
CAT_FIELDS = ["apparel_id", "product_id", "code", "name"]

CONDITIONS = {
    "A": "trading_card_single_nearly_unused", "B": "trading_card_single_little_scratches",
    "C": "trading_card_single_medium_scratches", "D": "trading_card_single_large_damages",
    "PSA10": "trading_card_single_psa10", "PSA9": "trading_card_single_psa9",
    "PSA8": "trading_card_single_psa8_under", "BGS10BL": "trading_card_single_bgs10bl",
    "BGS10GL": "trading_card_single_bgs10gl", "BGS95": "trading_card_single_bgs95",
    "BGS9": "trading_card_single_bgs9_less_than_or_equal", "ARS10+": "trading_card_single_ars10plus",
    "ARS10": "trading_card_single_ars10", "ARS9": "trading_card_single_ars9",
    "ARS8": "trading_card_single_ars8_less_than_or_equal", "OTHER": "trading_card_single_other_grading_company",
}


def get(url, accept):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept,
                                               "Accept-Language": "ja,en;q=0.8"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def parse_page(page):
    """Extrait (product_id, code, nom) du code d'une page Snkrdunk."""
    pid = (re.search(r'productCatalogId\\*"\s*:\s*(\d+)', page)
           or re.search(r'item_id\\*"\s*:\s*\\*"(\d+)', page))
    code = re.search(r'productNumber\\*"\s*:\s*\\*"([^"\\]*)', page)
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    name = re.sub(r"通販.*$", "", html.unescape(title.group(1))).strip() if title else ""
    return (pid.group(1) if pid else None), (code.group(1) if code else ""), name


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() if isinstance(v, str) or v is None else v
                 for k, v in row.items()} for row in csv.DictReader(f)]


def read_prices():
    """Relit prices.csv en ignorant les lignes illisibles (au lieu de planter)."""
    rows = read_csv(PRICES)
    good = [r for r in rows if r.get("date") and r.get("product_id") and r.get("condition")]
    if len(good) != len(rows):
        print(f"! {len(rows) - len(good)} ligne(s) illisible(s) ignorée(s) dans prices.csv, ex : {rows[0]}")
    return good


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def apparel_id(cell):
    m = re.search(r"apparels/(\d+)", cell) or re.fullmatch(r"\s*(\d+)\s*", cell)
    return m.group(1) if m else None


def price_from(data):
    trades = [t for t in data.get("trades", []) if t.get("label") == "1枚"]
    trades.sort(key=lambda t: t["soldAt"], reverse=True)
    recent = trades[:N_TRADES]
    if not recent:
        return None
    return {"median_jpy": round(statistics.median(t["price"] for t in recent)),
            "last_jpy": recent[0]["price"], "last_sold_at": recent[0]["soldAt"],
            "trades_used": len(recent)}


def main():
    today = datetime.now(timezone.utc).date().isoformat()
    catalog = {r["apparel_id"]: r for r in read_csv(CATALOG)}
    targets, failed = {}, 0  # (product_id, condition) -> True

    for c in read_csv(CARDS):
        aid, cond = apparel_id(c.get("url", "")), c.get("condition", "").strip().upper()
        if not aid or cond not in CONDITIONS:
            print(f"! Ligne ignorée (url ou état invalide) : {c}"); continue
        if aid not in catalog:
            try:
                pid, code, name = parse_page(get(f"https://snkrdunk.com/apparels/{aid}", "text/html"))
            except Exception as e:
                print(f"! Page {aid} illisible : {e}"); failed += 1; continue
            if not pid:
                print(f"! Page {aid} : numéro de carte introuvable"); failed += 1; continue
            catalog[aid] = {"apparel_id": aid, "product_id": pid, "code": code, "name": name}
            print(f"+ Nouvelle carte {aid} -> {pid} {code} {name}")
            time.sleep(PAUSE)
        targets[(catalog[aid]["product_id"], cond)] = True

    write_csv(CATALOG, CAT_FIELDS, catalog.values())

    rows = []
    for (pid, cond) in targets:
        try:
            q = urllib.parse.urlencode({"range": "all", "condition_code": CONDITIONS[cond]})
            data = json.loads(get(f"https://snkrdunk.com/v3/products/{pid}/trading-history?{q}", "application/json"))
        except Exception as e:
            print(f"! {pid} {cond} : erreur {e}"); failed += 1; continue
        p = price_from(data)
        if p is None:
            print(f"- {pid} {cond} : aucune vente trouvée"); continue
        rows.append({"date": today, "product_id": pid, "condition": cond, **p})
        print(f"+ {pid} {cond} : {p['median_jpy']:,} JPY ({p['trades_used']} ventes)")
        time.sleep(PAUSE)

    old = [r for r in read_prices()
           if not (r["date"] == today and (r["product_id"], r["condition"]) in targets)]
    write_csv(PRICES, PRICE_FIELDS, old + rows)
    if targets and not rows and failed:
        sys.exit("Aucun prix récupéré.")


if __name__ == "__main__":
    main()
