"""configs/rules.v1.json là bản đóng băng của RuleConfig mặc định — file và code phải khớp nhau."""

import dataclasses
import json
from pathlib import Path

from fin_assistant.semantic.rules import DEFAULT_RULES, RuleConfig

RULES_FILE = Path(__file__).resolve().parents[2] / "configs" / "rules.v1.json"


def test_rules_file_matches_default_rule_config():
    data = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    # đủ trường, không thừa trường, cùng giá trị (kể cả kiểu: 1e9 là số, không phải chuỗi)
    assert data == dataclasses.asdict(DEFAULT_RULES)
    assert RuleConfig(**data) == DEFAULT_RULES
