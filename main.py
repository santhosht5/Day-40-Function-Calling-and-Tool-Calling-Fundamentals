"""
main.py - Interactive CLI and Demonstration for SkyRoute AI Multi-Tool Assistant.

Usage:
    python main.py             # Runs interactive prompt mode
    python main.py --demo      # Runs automated multi-tool demonstration scenarios
"""

import argparse
import json
import os
import sys

# Ensure UTF-8 output encoding on Windows consoles
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from agent import run_agent


def print_banner():
    print("=" * 75)
    print(" ✈️  SkyRoute AI — Multi-Tool Airport & Flight Travel Assistant")
    print("    Module 5: Hands-on Function Calling & Multi-Tool Orchestration")
    print("=" * 75)


def run_demo():
    print("\n🎯 RUNNING AUTOMATED MULTI-TOOL DEMONSTRATION SCENARIOS\n")

    scenarios = [
        {
            "title": "Scenario 1: Flight from America to China (1 Adult) + Live Beijing Weather & CNY Rate",
            "prompt": "I want to travel from America to China for 1 adult. What is the ticket price, the current weather in Beijing, and how much is 860 USD in Chinese Yuan (CNY)?",
        },
        {
            "title": "Scenario 2: Travel to Tokyo + Local Tokyo Time & Yen Currency Conversion",
            "prompt": "I plan to fly from New York to Tokyo. What flights are available, what time is it in Tokyo right now, and convert 1200 USD to JPY.",
        },
        {
            "title": "Scenario 3: Multi-passenger Paris Trip + Budget Estimation",
            "prompt": "Search flights from New York to Paris for 2 adults in Business class and calculate the total trip budget for 5 nights with $120/night hotel and $50 baggage fees.",
        },
    ]

    for idx, sc in enumerate(scenarios, 1):
        print(f"\n{'#' * 75}")
        print(f"📌 {sc['title']}")
        print(f"💬 User Prompt: \"{sc['prompt']}\"")
        print(f"{'#' * 75}\n")

        trace = run_agent(sc["prompt"])

        print(f"⚙️  Engine: {trace.engine}")
        print(f"🛠️  Tools Triggered ({len(trace.tool_calls)}):")
        for c in trace.tool_calls:
            print(f"   ➔ Tool: {c['name']} | Args: {json.dumps(c['arguments'])}")
        print("\n" + "-" * 75)
        print(trace.final_response)
        print("-" * 75 + "\n")


def interactive_cli():
    print_banner()
    print("\n💡 Type your travel query below (or type 'demo' for examples, 'exit' to quit).")
    print("   Example: 'I want to travel from America to China for 1 adult. What is the price and Beijing weather?'\n")

    while True:
        try:
            query = input("\n👤 Traveler Prompt > ").strip()
            if not query:
                continue
            if query.lower() in ["exit", "quit", "q"]:
                print("\n👋 Thank you for using SkyRoute AI. Safe travels!")
                break
            if query.lower() == "demo":
                run_demo()
                continue

            print("\n🤖 Processing query and orchestrating tools...")
            trace = run_agent(query)

            print(f"\n[Engine: {trace.engine} | Tools Executed: {len(trace.tool_calls)}]")
            for c in trace.tool_calls:
                print(f"  • Called: {c['name']}({json.dumps(c['arguments'])})")
            print("\n" + "=" * 75)
            print(trace.final_response)
            print("=" * 75)

        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Exiting SkyRoute AI. Goodbye!")
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SkyRoute AI Multi-Tool Assistant")
    parser.add_argument("--demo", action="store_true", help="Run automated multi-tool demonstration scenarios")
    args = parser.parse_args()

    if args.demo:
        run_demo()
    else:
        interactive_cli()
