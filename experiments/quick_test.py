#!/usr/bin/env python3
"""
Quick verification script.

Runs a fast baseline + trojan test to verify the build works correctly.
Uses short sim-cycles for quick validation.

Usage:
    python3 experiments/quick_test.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment import run_experiment


def main():
    gem5_root = Path(__file__).resolve().parent.parent
    sim_cycles = 20000  # Short for quick testing

    print("=" * 70)
    print("  QUICK VERIFICATION TEST")
    print("=" * 70)

    # Test 1: Baseline (no trojan)
    print("\n[1/3] Running baseline (no trojan)...")
    r1 = run_experiment(
        mesh_size=4,
        injection_rate=0.1,
        sim_cycles=sim_cycles,
        trojan_enabled=False,
        output_dir=str(gem5_root / "results" / "quick_test" / "baseline"),
    )

    # Test 2: Trojan bounce-back (time-cycle based)
    print("\n[2/3] Running trojan bounce-back (type=1, router=6, on=1000/off=5000)...")
    r2 = run_experiment(
        mesh_size=4,
        injection_rate=0.1,
        sim_cycles=sim_cycles,
        trojan_enabled=True,
        trojan_router=6,
        trojan_type=1,
        trojan_on_cycles=1000,
        trojan_off_cycles=5000,
        trojan_probability=0.3,
        output_dir=str(gem5_root / "results" / "quick_test" / "trojan_bounce"),
    )

    # Test 3: Trojan random misrouting
    print("\n[3/3] Running trojan random misrouting (type=2, router=6)...")
    r3 = run_experiment(
        mesh_size=4,
        injection_rate=0.1,
        sim_cycles=sim_cycles,
        trojan_enabled=True,
        trojan_router=6,
        trojan_type=2,
        trojan_on_cycles=1000,
        trojan_off_cycles=5000,
        trojan_probability=0.3,
        output_dir=str(gem5_root / "results" / "quick_test" / "trojan_random"),
    )

    # Summary
    print("\n" + "=" * 70)
    print("  VERIFICATION RESULTS")
    print("=" * 70)
    tests = [
        ("Baseline (no trojan)", r1),
        ("Trojan bounce-back", r2),
        ("Trojan random misroute", r3),
    ]
    all_pass = True
    for name, r in tests:
        status = "✅ PASS" if r["returncode"] == 0 else "❌ FAIL"
        activations = r.get("trojan_activations", 0)
        print(f"  {status}  {name} (activations: {activations})")
        if r["returncode"] != 0:
            all_pass = False

    if all_pass:
        print("\n  🎉 All tests passed! gem5 trojan framework is working.")
    else:
        print("\n  ⚠️  Some tests failed. Check terminal.log in output dirs.")
        sys.exit(1)


if __name__ == "__main__":
    main()
