from app.providers.registry import (
    adapter_for_jw_name,
    all_providers,
    get_provider,
)


def test_core_providers_present():
    ids = {p.id for p in all_providers()}
    assert {"netflix", "disneyplus", "prime", "max", "youtube"} <= ids


def test_youtube_tv_reserved():
    assert "youtubetv" not in {p.id for p in all_providers()}
    assert get_provider("youtubetv").reserved is True


def test_jw_name_mapping():
    assert adapter_for_jw_name("netflix").id == "netflix"
    assert adapter_for_jw_name("hbo").id == "max"
    assert adapter_for_jw_name("amazon").id == "prime"
    assert adapter_for_jw_name("unknown-provider") is None
