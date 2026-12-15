from norapi.categorise import categorise, guess_category
from norapi.model import CATEGORIES, ApiEntry, Provider


def entry(title, provider="Testetaten", sector="stat", formats=(), category=None):
    return ApiEntry(
        id="test-entry",
        title=title,
        provider=Provider(name=provider, sector=sector),
        formats=list(formats),
        category=category,
        source={"kind": "fdk"},
    )


def test_topic_in_title_wins_over_provider():
    assert guess_category(entry("Støysoner for Bane NORs jernbanenett WFS", "Bane NOR SF")) == (
        "transport-og-samferdsel"
    )
    assert guess_category(entry("Kulturminner - SEFRAK-bygninger WFS", "Statens kartverk")) == (
        "kultur-og-kunnskap"
    )
    assert guess_category(entry("Statistiske enheter grunnkretser WFS", "Statens kartverk")) == (
        "statistikk"
    )


def test_snow_scooter_routes_are_not_weather():
    assert guess_category(entry("Snøscooterløyper - REST-API")) != "vaer-og-klima"


def test_met_is_always_weather():
    assert guess_category(entry("THREDDS", "Meteorologisk institutt")) == "vaer-og-klima"


def test_provider_then_map_format_then_municipal_fallback():
    assert guess_category(entry("Omregningsfaktorer", "Fiskeridirektoratet")) == "natur-og-miljo"
    assert guess_category(entry("Grunnlag", formats=["WMS_SRVC"])) == "kart-og-geodata"
    assert guess_category(entry("Oversikt", "Sørreisa kommune", "kommune")) == (
        "offentlig-forvaltning"
    )
    assert guess_category(entry("Oversikt")) == "annet"


def test_categorise_keeps_curated_categories_and_marks_guesses():
    curated = entry("Værdata", category="finans")
    harvested = entry("Værdata")
    assert categorise([curated, harvested]) == 1
    assert curated.category == "finans" and "category_from" not in curated.source
    assert harvested.category == "vaer-og-klima"
    assert harvested.source["category_from"] == "rule"
    assert harvested.category in CATEGORIES
