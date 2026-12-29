#!/usr/bin/env python3
"""
Hourly Solana Trading Bot Challenge (Dec 23) - main.py
Deterministic hourly bar trading simulation for Solana ecosystem tokens:
FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH, WIF.
Scored on Net PnL above buy-and-hold baseline.
"""

import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

TOKENS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]

@dataclass
class Bar:
    timestamp: int
    token: str
    open: float
    high: float
    low: float
    close: float
    volume: float

@dataclass
class Position:
    token: str
    shares: float
    entry_price: float
    cash_invested: float

class TradingBot:
    def __init__(self, initial_capital: float = 10000.0, short_window: int = 2, long_window: int = 4):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.short_window = short_window
        self.long_window = long_window
        self.positions: Dict[str, Position] = {}
        self.price_history: Dict[str, List[float]] = {t: [] for t in TOKENS}
        self.trade_log: List[str] = []

    def calculate_sma(self, prices: List[float], window: int) -> Optional[float]:
        if len(prices) < window:
            return None
        return sum(prices[-window:]) / window

    def process_bar(self, bar: Bar) -> None:
        token = bar.token
        if token not in self.price_history:
            return
        
        self.price_history[token].append(bar.close)
        prices = self.price_history[token]

        sma_short = self.calculate_sma(prices, self.short_window)
        sma_long = self.calculate_sma(prices, self.long_window)

        if sma_short is None or sma_long is None:
            return

        current_price = bar.close
        has_position = token in self.positions

        # Trading strategy: Moving Average Crossover
        if sma_short > sma_long and not has_position and self.cash >= 200.0:
            allocation = self.cash * 0.25
            shares = allocation / current_price
            self.cash -= allocation
            self.positions[token] = Position(
                token=token,
                shares=shares,
                entry_price=current_price,
                cash_invested=allocation
            )
            self.trade_log.append(f"[{bar.timestamp}] BUY {token}: {shares:.4f} shares at ${current_price:.2f}")

        elif sma_short < sma_long and has_position:
            pos = self.positions[token]
            proceeds = pos.shares * current_price
            pnl = proceeds - pos.cash_invested
            self.cash += proceeds
            del self.positions[token]
            self.trade_log.append(f"[{bar.timestamp}] SELL {token}: {pos.shares:.4f} shares at ${current_price:.2f}, PnL: ${pnl:+.2f}")

    def get_portfolio_value(self, current_prices: Dict[str, float]) -> float:
        total = self.cash
        for token, pos in self.positions.items():
            if token in current_prices:
                total += pos.shares * current_prices[token]
        return total

def run_simulation() -> None:
    print("=== Solana Hourly Trading Bot Simulation ===")
    bot = TradingBot(initial_capital=10000.0)

    # Generate synthetic deterministic hourly bars for all tokens
    base_prices = {
        "FARTCOIN": 0.50,
        "JITOSOL": 150.0,
        "POPCAT": 1.20,
        "RAY": 2.50,
        "SOL": 120.0,
        "WETH": 2400.0,
        "WIF": 2.10
    }

    bars: List[Bar] = []
    import random
    rng = random.Random(42)  # Seeded for determinism

    start_time = 1703328000  # UTC timestamp
    for step in range(24):  # 24 hourly bars
        timestamp = start_time + step * 3600
        for token in TOKENS:
            base = base_prices[token]
            # Deterministic price walk
            drift = math.sin(step / 3.0 + hash(token) % 5) * (base * 0.02)
            close = base + drift + rng.uniform(-base * 0.005, base * 0.005)
            open_p = close - rng.uniform(-base * 0.002, base * 0.002)
            high = max(open_p, close) + rng.uniform(0, base * 0.005)
            low = min(open_p, close) - rng.uniform(0, base * 0.005)
            volume = rng.uniform(10000, 500000)

            bars.append(Bar(timestamp=timestamp, token=token, open=open_p, high=high, low=low, close=close, volume=volume))

    # Sort bars chronologically
    bars.sort(key=lambda b: (b.timestamp, b.token))

    last_prices = {}
    for bar in bars:
        bot.process_bar(bar)
        last_prices[bar.token] = bar.close

    final_portfolio_value = bot.get_portfolio_value(last_prices)
    net_pnl = final_portfolio_value - bot.initial_capital

    print(f"\nInitial Capital: ${bot.initial_capital:,.2f}")
    print(f"Final Portfolio Value: ${final_portfolio_value:,.2f}")
    print(f"Net PnL: ${net_pnl:+,.2f} ({(net_pnl/bot.initial_capital)*100:+.2f}%)")
    print(f"Total Trades Executed: {len(bot.trade_log)}")
    print("\nSample Trade Logs:")
    for log in bot.trade_log[:10]:
        print(f"  {log}")

if __name__ == "__main__":
    run_simulation()
