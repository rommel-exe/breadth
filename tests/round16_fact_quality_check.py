#!/usr/bin/env python3
"""Round 16 gate compatibility entry point, superseded by the Round 17 rule.

Round 17 replaced phrase-window and role-label extraction with complete-clause facts,
so the Round 16 gate now delegates to tests/round17_fact_quality_check.py. The 78
multi-outlet card ids and the prior quality invariants remain enforced there.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_CARD_IDS = frozenset({
    "s_4a4aeb799941", "s_94d399b75126", "s_489360d878ad", "s_74a3aff7f8c7", "s_b0bad4617e98",
    "s_30f9a93584cd", "s_aa029d74d57a", "s_5ffa885aa9ab", "s_7877df5cbf42", "s_fddaaa70ace0",
    "s_8a5e55ced23e", "s_82ab67abd777", "s_cc57483d506e", "s_b291cd082b70", "s_85c49d0c5536",
    "s_f3ab753b51be", "s_4e89aad14a1e", "s_ca1d189c23fd", "s_ec44630ac263", "s_facd6953ea18",
    "s_765100dc1ab3", "s_a345f8ab0a3d", "s_d9909dbdf715", "s_4bfb2a683b4b", "s_23da33110f41",
    "s_d81d0ba2af2f", "s_b3f0d7b7d193", "s_78c241171726", "s_f4138280f691", "s_64e8cbf9ab1f",
    "s_d433ff4b035e", "s_1f6c5e4135a2", "s_c0c8a00c2e33", "s_15bbbc0e7796", "s_e6df9a9ddd8e",
    "s_101228c0e481", "s_6d0d22a4fc96", "s_7b1b5c9f92cb", "s_779e1e48402d", "s_801083bad381",
    "s_7868f877844e", "s_f521e437bc06", "s_2f05eef6f55b", "s_3872db8bec68", "s_b6e6412fbc57",
    "s_7336298cd650", "s_6cbb8ea6815b", "s_ea1e503f8115", "s_6df7ce934969", "s_5e158844732e",
    "s_b57a694da169", "s_aec576ae9607", "s_330bcdb419a2", "s_286b549b59f3", "s_a7e4be438ebe",
    "s_51656d7cceec", "s_b3060907d8d7", "s_c6d042620744", "s_20bfca2bd422", "s_b6faba34045a",
    "s_f3e9db0b5437", "s_2357975317a9", "s_20cf914f0254", "s_1b436cd0771b", "s_6ba08a87c029",
    "s_e2b8cc875b2d", "s_6cd23a57b7d3", "s_231c37a377d3", "s_972a7072576c", "s_8f515cea3fb5",
    "s_0c9bf0523cde", "s_d4ce4a8d74b8", "s_1aae61323d75", "s_c16ad690b98e", "s_27011636a132",
    "s_123b65f9f839", "s_cd043eb9f5a2", "s_34ed595d863a",
})


def main() -> int:
    spec = importlib.util.spec_from_file_location("round17_gate", ROOT / "tests" / "round17_fact_quality_check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.main()


if __name__ == "__main__":
    raise SystemExit(main())
