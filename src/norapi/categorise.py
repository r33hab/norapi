"""Rule-based categories for harvested entries, which Felles datakatalog delivers without one.

Curated entries keep the category they were given; only an entry with no category gets a guess,
and the guess is marked in `source["category_from"]` so it can be told apart from a curated one.
Order: MET is always weather; then a topic word in the title or keywords, then the provider's
usual field, then map formats, then municipal providers as public administration, then `annet`.
"""

from __future__ import annotations

import re

from norapi.model import ApiEntry

# First match wins, so the narrow topics come before the broad ones (statistics before maps,
# weather before nature, "skred" before "kart").
_TOPICS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (category, re.compile(pattern, re.I))
    for category, pattern in (
        ("statistikk", r"statisti|\brutenett|grunnkrets|befolkning|kostra|levekår|lokalsamfunn"),
        (
            "vaer-og-klima",
            r"\bvær|meteorolog|klima|nedbør|temperatur|\bvind|\bbølge|tidevann|vannstand"
            r"|\bhavis|\bsjøis|svekket is|isvarsel|forecast|\bgrib|\bsnø(?!skred|scooter)",
        ),
        (
            "transport-og-samferdsel",
            r"\bvei|\bveg\b|\bvegnett|elveg|jernbane|\bbane|trafikk|kollektiv|luftfart|lufthavn"
            r"|\bhavn|farled|ferje|\bbom|parkering|ladestasjon|sykkel",
        ),
        (
            "kultur-og-kunnskap",
            r"kulturmin|kulturmiljø|kulturarv|kulturlandskap|løkkelandskap|sefrak|bevaring|steingjerd"
            r"|skole|barnehage|læreplan|\bgrep\b|museum|fornminne",
        ),
        ("arbeid-og-velferd", r"\bhelse|sykehus|legevakt|\bnav\b|folkehelse"),
        (
            "offentlig-forvaltning",
            r"plan(er|en|ens|forslag|register|område)?\b|høring|vedtak|\bbrann"
            r"|beredskap|tilfluktsrom|sivilforsvar|valgkrets|forvaltningsgrense",
        ),
        (
            "natur-og-miljo",
            r"natur|\barter?\b|arts|rødlist|habitat|miljø|forurens|\bvern|skred|\bflom|jordsmonn"
            r"|jord|\bskog|trær|løsmasse|geolog|berggrunn|mineral|sediment|\bfisk|akvakultur|reindrift"
            r"|\bbeite|landbruk|energi|\bkraft|vassdrag|nettområde|petroleum|støy|grunnvann|radon"
            r"|kvikkleire|biomasse|marin|\bhav|korall|\bsvamp|\bnin\b|friluft|deponi|slam|avfall|avløp"
            r"|overvann|fjernvarme|stille område",
        ),
        (
            "kart-og-geodata",
            r"ortofoto|høydedata|terreng|dybdedata|topogra|\bkart|\bfkb|satellitt|sentinel|adresse"
            r"|stedsnavn|gebco|matrikkel|eiendom|grense|geodesi|\bdtm\b",
        ),
    )
)

# The field a provider's harvested services almost always belong to. Matched against the provider
# name, case-insensitively, because the catalogue spells some names several ways.
_PROVIDERS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (category, re.compile(pattern, re.I))
    for category, pattern in (
        ("vaer-og-klima", r"meteorologisk"),
        ("statistikk", r"statistisk sentralbyrå"),
        (
            "natur-og-miljo",
            r"havforskning|miljødirektorat|geologisk|bioøkonomi|vassdrags|sokkeldirektorat"
            r"|fiskeridirektorat|directorate of fisheries|landbruksdirektorat|polarinstitutt"
            r"|artsdatabank|mineralforvaltning|nibio|\bngu\b|\bnve\b|vannforskning|barentswatch",
        ),
        ("finans", r"finanstilsyn|norsk pensjon|norges bank"),
        ("bedrift-og-organisasjon", r"brønnøysund|patentstyr"),
        ("skatt-og-avgift", r"skatteetat|tolletat"),
        ("arbeid-og-velferd", r"barne-, ungdoms|bufdir|arbeids- og velferd|helsedirektorat"),
        ("kultur-og-kunnskap", r"\bsikt\b"),
        ("transport-og-samferdsel", r"vegvesen|kystverk|bane nor|avinor|jernbanedirektorat"),
        ("kultur-og-kunnskap", r"riksantikvar|utdanningsdirektorat|arkivverk|nasjonalbibliotek"),
        (
            "offentlig-forvaltning",
            r"byggkvalitet|samfunnssikkerhet|statsforvalter|digitaliseringsdirektorat|forsvarsbygg"
            r"|mattilsyn",
        ),
        ("kart-og-geodata", r"kartverk|norge i bilder|geonorge"),
    )
)

# Everything MET publishes is weather, climate or ocean, whatever words its titles use.
_WEATHER_PROVIDER = re.compile(r"meteorologisk", re.I)
_MAP_FORMATS = re.compile(r"WMS|WFS|WMTS|WCS|GML|GEOJSON|OGC|SOSI", re.I)
_MAP_TITLE = re.compile(r"\b(wms|wfs|wmts|wcs|ogc api|mapserver|featureserver)\b", re.I)


def guess_category(entry: ApiEntry) -> str:
    if _WEATHER_PROVIDER.search(entry.provider.name):
        return "vaer-og-klima"
    text = " ".join([entry.title, *entry.keywords])
    for category, pattern in _TOPICS:
        if pattern.search(text):
            return category
    for category, pattern in _PROVIDERS:
        if pattern.search(entry.provider.name):
            return category
    if any(_MAP_FORMATS.search(f) for f in entry.formats) or _MAP_TITLE.search(entry.title):
        return "kart-og-geodata"
    if entry.provider.sector in ("kommune", "fylke"):
        return "offentlig-forvaltning"
    return "annet"


def categorise(entries: list[ApiEntry]) -> int:
    """Give every entry without a category a guessed one (in place); return how many."""
    count = 0
    for entry in entries:
        if entry.category is None:
            entry.category = guess_category(entry)
            entry.source["category_from"] = "rule"
            count += 1
    return count
