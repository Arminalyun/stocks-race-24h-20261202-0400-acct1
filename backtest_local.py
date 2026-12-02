#!/usr/bin/env python3
"""Local deterministic replay for BIG-MOVE RIDER (research/testing only).

Drives the REAL main.py on_batch through the vendored makefun_bars shim
with a float fill model mirroring RULES.txt: orders decided on bar k fill
at bar k+1's open, fee 10 bp, slippage 5 bp, constant-product impact
1 + a/D against that bar's o_depth. Reports net PnL, trades, max DD and
per-symbol attribution, and runs the whole window TWICE, comparing the
reply log byte for byte (determinism check).

Usage: python3 backtest_local.py [--half1 | --half2]
"""
import gzip
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "vendor"))

KIT = "/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400-kit"
SYMS = ["NVDAX", "QQQX", "SPYX", "TSLAX"]
FEE_BP = 10
SLIP_BP = 5
N = 1440


def load(sym):
    bars = []
    with gzip.open(f"{KIT}/dataset/bars/{sym}.ndjson.gz", "rt") as f:
        for line in f:
            d = json.loads(line)
            bars.append({
                "t": d["t"],
                "o": int(d["o"]) / 1e7,
                "h": int(d["h"]) / 1e7,
                "l": int(d["l"]) / 1e7,
                "c": int(d["c"]) / 1e7,
                "o_depth": int(d["o_depth"][0]) / 1e6,
                "c_depth": int(d["c_depth"][0]) / 1e6,
            })
    bars.sort(key=lambda b: b["t"])
    return bars


DATA = {s: load(s) for s in SYMS}


def _hello():
    return {
        "type": "hello",
        "protocol": "agent-fun/bars-replay/v1",
        "seed": "1",
        "symbols": [
            {"symbol": s, "mint": "X" * 32, "price_scale": 7, "qty_scale": 8}
            for s in SYMS
        ],
        "capital": {"quote": "USDC", "quote_scale": 6, "quote_units": "1000000000"},
        "bar_interval": "1m",
        "first_close_ms": DATA["NVDAX"][0]["t"],
        "caps": {"max_open_positions": 10, "max_orders_per_bar": 16,
                 "max_weight_bps": 5000, "shorts": False, "leverage": False},
        "fees": {"fee_bps": 10, "slippage_bps": 5, "min_notional_quote_units": "1000000"},
        "latency_bars": 1,
    }


def simulate(lo=0, hi=N):
    """One full replay; returns (metrics dict, reply log bytes)."""
    import makefun_bars
    import main as bot
    importlib.reload(bot)

    m = hi - lo
    state = makefun_bars.BarsState(_hello())
    cash = 1000.0
    # Positions tracked in INTEGER raw units (qty_scale 8), like the real
    # harness: a sell of the full integer qty empties the position exactly.
    # (Float token quantities left dust residue that blocked re-entry.)
    pos = {}  # sym -> {"qty_raw": int, "entry": px, "spent": usd}
    pending = []  # wire orders decided on the previous bar
    trades = 0
    fees = 0.0
    peak_eq = 1000.0
    max_dd = 0.0
    pnl_by_sym = {s: 0.0 for s in SYMS}
    replies = []

    def equity(i):
        e = cash
        for s, p in pos.items():
            e += (p["qty_raw"] / 1e8) * DATA[s][lo + i]["c"]
        return e

    for i in range(m):
        gi = lo + i
        # --- fills of last bar's orders, at this bar's open ---
        fills = []
        for o in pending:
            s = o["symbol"]
            bar = DATA[s][gi]
            depth = bar["o_depth"]
            if o["side"] == "buy":
                amt = int(o["notional_quote_units"]) / 1e6
                fee = amt * FEE_BP / 1e4
                net = amt - fee
                px = bar["o"] * (1 + SLIP_BP / 1e4) * (1 + net / depth)
                qty_raw = int(net / px * 1e8)
                if s in pos:
                    old = pos[s]
                    old["entry"] = (old["entry"] * old["qty_raw"] + px * qty_raw) / (old["qty_raw"] + qty_raw)
                    old["qty_raw"] += qty_raw
                    old["spent"] += amt
                else:
                    pos[s] = {"qty_raw": qty_raw, "entry": px, "spent": amt}
                cash -= amt
                fees += fee
                trades += 1
                fills.append({"client_id": o["client_id"], "symbol": s, "side": "buy",
                              "status": "filled", "reason": None, "decided_bar": i - 1,
                              "fill_bar": i, "price": str(int(px * 1e7)),
                              "qty": str(qty_raw),
                              "notional_quote_units": str(int(amt * 1e6)),
                              "fee_quote_units": str(int(fee * 1e6))})
            else:
                if s not in pos:
                    fills.append({"client_id": o["client_id"], "symbol": s, "side": "sell",
                                  "status": "rejected", "reason": "insufficient_position",
                                  "decided_bar": i - 1, "fill_bar": i, "price": "0",
                                  "qty": "0", "notional_quote_units": "0",
                                  "fee_quote_units": "0"})
                    continue
                qty_raw = min(int(o["qty"]), pos[s]["qty_raw"])
                if qty_raw <= 0:
                    continue
                qty = qty_raw / 1e8
                gross = qty * bar["o"]
                px = bar["o"] * (1 - SLIP_BP / 1e4) / (1 + gross / depth)
                proceeds = qty * px
                fee = proceeds * FEE_BP / 1e4
                cash += proceeds - fee
                fees += fee
                trades += 1
                pnl_by_sym[s] += (proceeds - fee) - (qty_raw / pos[s]["qty_raw"]) * pos[s]["spent"]
                pos[s]["spent"] -= (qty_raw / pos[s]["qty_raw"]) * pos[s]["spent"]
                pos[s]["qty_raw"] -= qty_raw
                if pos[s]["qty_raw"] == 0:
                    del pos[s]
                fills.append({"client_id": o["client_id"], "symbol": s, "side": "sell",
                              "status": "filled", "reason": None, "decided_bar": i - 1,
                              "fill_bar": i, "price": str(int(px * 1e7)),
                              "qty": str(qty_raw),
                              "notional_quote_units": str(int(proceeds * 1e6)),
                              "fee_quote_units": str(int(fee * 1e6))})
        pending = []

        # --- account + batch for this bar ---
        eq = equity(i)
        peak_eq = max(peak_eq, eq)
        max_dd = max(max_dd, (peak_eq - eq) / peak_eq if peak_eq > 0 else 0.0)
        account = {
            "cash_quote_units": str(int(cash * 1e6)),
            "equity_quote_units": str(int(eq * 1e6)),
            "positions": [
                {"symbol": s, "qty": str(p["qty_raw"]),
                 "cost_quote_units": str(int(p["spent"] * 1e6))}
                for s, p in pos.items()
            ],
        }
        batch = {
            "type": "batch",
            "seq": i,
            "t": DATA["NVDAX"][gi]["t"],
            "bars": [{
                "symbol": s, "t": DATA[s][gi]["t"],
                "o": str(int(DATA[s][gi]["o"] * 1e7)),
                "h": str(int(DATA[s][gi]["h"] * 1e7)),
                "l": str(int(DATA[s][gi]["l"] * 1e7)),
                "c": str(int(DATA[s][gi]["c"] * 1e7)),
                "v": None,
                "o_depth": [str(int(DATA[s][gi]["o_depth"] * 1e6))],
                "c_depth": [str(int(DATA[s][gi]["c_depth"] * 1e6))],
            } for s in SYMS],
            "fills": fills,
            "account": account,
        }
        state.apply_batch(batch)
        orders = state.to_orders(bot.on_batch(state, batch))
        if os.environ.get("BT_DEBUG"):
            for f in fills:
                print(f"  bar {i:4d} FILL {f['symbol']} {f['side']:4s} {f['status']:8s} "
                      f"qty={f['qty']} @ {f['price']}")
            for o in orders:
                print(f"  bar {i:4d} ORDER {o['symbol']} {o['side']:4s} {o.get('client_id')} "
                      f"amt={o.get('notional_quote_units') or o.get('qty')}")
        replies.append(makefun_bars.encode_reply(i, orders))
        state.record_orders(orders)
        pending = orders

    # --- final flatten at the last close (harness rule) ---
    last = m - 1
    for s in list(pos.keys()):
        qty = pos[s]["qty_raw"] / 1e8
        bar = DATA[s][lo + last]
        gross = qty * bar["c"]
        px = bar["c"] * (1 - SLIP_BP / 1e4) / (1 + gross / bar["c_depth"])
        proceeds = qty * px
        fee = proceeds * FEE_BP / 1e4
        cash += proceeds - fee
        fees += fee
        pnl_by_sym[s] += (proceeds - fee) - pos[s]["spent"]
        del pos[s]
    eq = cash
    peak_eq = max(peak_eq, eq)
    max_dd = max(max_dd, (peak_eq - eq) / peak_eq if peak_eq > 0 else 0.0)
    metrics = {"pnl": cash - 1000.0, "trades": trades, "max_dd": max_dd,
               "fees": fees, "per_sym": pnl_by_sym, "final_eq": cash}
    return metrics, ("\n".join(replies) + "\n").encode("utf-8")


def report(name, res):
    print(f"{name:22s} pnl=${res['pnl']:+8.2f} trades={res['trades']:3d} "
          f"maxDD={res['max_dd'] * 100:5.2f}% fees=${res['fees']:.2f} "
          + " ".join(f"{s}:{v:+.2f}" for s, v in res["per_sym"].items()))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    if mode == "--half1":
        lo, hi, name = 0, 720, "HALF1 0-719"
    elif mode == "--half2":
        lo, hi, name = 720, 1440, "HALF2 720-1439"
    else:
        lo, hi, name = 0, 1440, "FULL"
    r1, log1 = simulate(lo, hi)
    r2, log2 = simulate(lo, hi)
    report(name, r1)
    print(f"determinism: run1 == run2 byte-for-byte: {log1 == log2} "
          f"({len(log1)} bytes, {log1.count(b"\n")} replies)")
    if log1 != log2:
        sys.exit(1)
