from app.models import MediaType, Offer, Region, Title


def test_title_defaults():
    title = Title(id="tm1", title="The Matrix", media_type=MediaType.movie, year=1999)
    assert title.offers == []
    assert title.media_type == MediaType.movie


def test_offer_model():
    offer = Offer(
        provider="netflix",
        provider_name="Netflix",
        monetization="FLATRATE",
        url="https://www.netflix.com/title/1",
    )
    assert offer.price is None


def test_region_model():
    region = Region(code="NO", name="Norway")
    assert region.model_dump() == {"code": "NO", "name": "Norway"}
