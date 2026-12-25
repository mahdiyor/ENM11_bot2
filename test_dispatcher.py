"""Builds the real aiogram dispatcher (registers every handler and filter).
Skipped when aiogram is not installed; run it after `pip install -r requirements-dev.txt`."""
import pytest

pytest.importorskip("aiogram")

from bot.api_client import ApiClient  # noqa: E402
from bot.config import Config  # noqa: E402
from main import build_dispatcher  # noqa: E402


def test_dispatcher_builds_with_all_routers():
    cfg = Config(bot_token="123456:" + "A" * 35, admin_id=111, api_base_url="https://x.example", api_secret="s" * 40)
    dp = build_dispatcher(cfg, ApiClient(cfg.api_base_url, cfg.api_secret, cfg.admin_id))
    names = [r.name for r in dp.sub_routers]
    assert names == ["admin", "renewal", "verification", "admin-guard"]
