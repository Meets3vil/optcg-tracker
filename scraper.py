#!/usr/bin/env python3
"""Relève les prix Snkrdunk des cartes de cards.csv et les ajoute à prices.csv."""
import csv, json, statistics, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
CARDS, PRICES = ROOT / "cards.csv", ROOT / "prices.csv"
N_TRADES = 5  # le prix = médiane des N dernières ventes dans l'état voulu
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
FIELDS = ["date", "product_id", "condition", "median_jpy", "last_jpy", "last_sold_at", "trades_used"]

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


def fetch(product_id, variant_id, code):
    params = {"range": "all", "condition_code": code}
    if variant_id:
        params["variant_id"] = variant_id
    url = f"https://snkrdunk.com/v3/products/{product_id}/trading-history?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json",
                                               "Accept-Language": "ja,en;q=0.8"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def price_from(data, code):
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
    with open(CARDS, newline="", encoding="utf-8") as f:
        cards = list(csv.DictReader(f))
    keys = {}
    for c in cards:
        cond = c["condition"].strip().upper()
        if cond not in CONDITIONS:
            print(f"! État inconnu '{c['condition']}' pour {c['product_id']}"); continue
        keys[(c["product_id"].strip(), cond)] = c["variant_id"].strip()

    rows, failed = [], 0
    for (pid, cond), variant in keys.items():
        try:
            p = price_from(fetch(pid, variant, CONDITIONS[cond]), CONDITIONS[cond])
        except Exception as e:
            print(f"! {pid} {cond} : erreur {e}"); failed += 1; continue
        if p is None:
            print(f"- {pid} {cond} : aucune vente trouvée"); continue
        rows.append({"date": today, "product_id": pid, "condition": cond, **p})
        print(f"+ {pid} {cond} : {p['median_jpy']:,} JPY ({p['trades_used']} ventes)")
        time.sleep(1.5)

    old = []
    if PRICES.exists():
        with open(PRICES, newline="", encoding="utf-8") as f:
            old = [r for r in csv.DictReader(f)
                   if not (r["date"] == today and (r["product_id"], r["condition"]) in keys)]
    with open(PRICES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(old + rows)
    if keys and failed == len(keys):
        sys.exit("Toutes les requêtes ont échoué.")


if __name__ == "__main__":
    main()
