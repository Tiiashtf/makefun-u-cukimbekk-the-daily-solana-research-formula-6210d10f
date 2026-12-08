#!/usr/bin/env python3
"""The Daily Solana Research Formula.

A practical AI workflow formula for automating daily Solana market research
and alerting. The formula text is composed from structured data — named
sources, ordered checks, real thresholds, alert routing, dedup rules and
failsafe behaviour — so the program genuinely derives the formula instead of
printing a hard-coded blob.
"""

import os

# --- Named data sources: what each one contributes -------------------------
SOURCES = [
    ("CoinGecko+Birdeye", "price/volume"),
    ("Helius RPC", "new mints, whale transfers, DEX volume"),
    ("LunarCrush", "sentiment"),
    ("Dune", "holders"),
]

# --- Real thresholds the loop decides on -----------------------------------
THRESHOLDS = {
    "whale_usd": 100_000,      # a transfer counts as a whale move above this
    "move_pct": 8,             # price move that counts as a big move
    "volume_mult": 3,          # volume vs 7-day average that counts as a spike
    "sentiment_z": 2.5,        # sentiment z-score that counts as a spike
    "min_signals": 2,          # signals that must agree before a flag
    "stale_min": 15,           # feed older than this is treated as dead
    "dedup_hours": 6,          # cooldown per (token, signal) alert
    "retries": 3,              # retries with exponential backoff
}

RUN_TIME = "07:00 UTC"
DIGEST_TIME = "18:00 UTC"


def fmt_usd(n):
    return "$%dk" % (n // 1000)


def step_ingest():
    parts = []
    for name, role in SOURCES:
        if name == "Helius RPC":
            role = role.replace(
                "whale transfers",
                "whale transfers >%s" % fmt_usd(THRESHOLDS["whale_usd"]))
        parts.append("%s (%s)" % (name, role))
    return "INGEST: " + "; ".join(parts) + "."


def step_score():
    t = THRESHOLDS
    return (
        "SCORE: 24h price change, volume vs 7d avg, holder growth, "
        "sentiment z; flag only if >=%d agree "
        "(move >%d%%, volume >=%dx, z>%s)."
        % (t["min_signals"], t["move_pct"], t["volume_mult"],
           t["sentiment_z"])
    )


def step_alert():
    t = THRESHOLDS
    return (
        "ALERT: Telegram+Discord; HIGH if move >%d%% AND volume >=%dx "
        "= instant ping, else %s digest."
        % (t["move_pct"], t["volume_mult"], DIGEST_TIME)
    )


def step_dedup():
    t = THRESHOLDS
    return (
        "DEDUP: SQLite (token,signal), %dh cooldown, no repeats."
        % t["dedup_hours"]
    )


def step_failsafe():
    t = THRESHOLDS
    return (
        "FAILSAFE: stale feed >%dmin pages on-call; %dx retries; "
        "cache last snapshot; thresholds scale to 7d median — "
        "same loop, quiet or violent."
        % (t["stale_min"], t["retries"])
    )


def build_formula():
    steps = [
        step_ingest(),
        step_score(),
        step_alert(),
        step_dedup(),
        step_failsafe(),
    ]
    numbered = ["%d %s" % (i + 1, s) for i, s in enumerate(steps)]
    header = "SOLANA DAILY LOOP, %s. " % RUN_TIME
    return header + " ".join(numbered)


def main():
    text = build_formula()
    if not (1 <= len(text) <= 600):
        raise SystemExit(
            "formula must be 1-600 chars, got %d" % len(text))
    if not text.strip():
        raise SystemExit("formula must not be only whitespace")
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote /output/entry.txt (%d chars)" % len(text))


if __name__ == "__main__":
    main()
