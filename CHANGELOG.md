# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com), newest first, grouped by date.

## 2026-12-21
### Added
- 476 curated entries, taking the registry past 4 000 (3 556 to 4 035). Each was verified with a live anonymous call (open ones answered with their own data; restricted ones have a docs page and a path that refuses without credentials) and screened for personal data from field names and headers only.
- Open datasets with a stable download interface, one entry per dataset with yearly editions grouped: Geonorge Atom download feeds and download-API capabilities for Kartverket (N50 to N5000 vector and raster, administrative units, Matrikkelen address and building points, place names, electoral districts, water-level and height models, Sentinel-2 mosaics), NGU (bedrock, superficial deposits, marine sediments, radon and uranium awareness maps), NIBIO (AR50, Corine Land Cover, grazing, vegetation, reindeer husbandry), Miljødirektoratet (nature types, protected areas, outdoor recreation areas), Havforskningsinstituttet (Mareano, vulnerable marine biotopes), Norsk Polarinstitutt (Svalbard, Jan Mayen, Bouvetøya and Peter I Øy map data), NVE, Riksantikvaren, Fiskeridirektoratet, Kystverket, DSB, Forsvarsbygg, SSB (population on grid, urban settlements) and others.
- Research data catalogues: 48 more THREDDS catalogues at Meteorologisk institutt (Barents-2.5, NorKyst, NORA3 selections, wave and storm-surge hindcasts, sea-ice and remote-sensing archives), 13 at Nansen-senteret, 4 at NILU (EBAS, ACTRIS, FLEXPART), NGU OGC API Features collections and Havforskningsinstituttet's CSW catalogue and OGC API Coverages.
- Agriculture, food and sea: NIBIO's VIPS APIs (model catalogue, VIPSLogic, weather proxy), Havforskningsinstituttet's seafood data and Havvarsel v2, Fiskeridirektoratet's open ERS, VMS and catch files, Mattilsynet's MKI and lab APIs and approved-establishment lists, Norges Råfisklag's sales statistics, Sensa's biomass and lice figures, Landbruksdirektoratet's Landbruksregisteret enterprises and price subsidies to industrial firms.
- Sport and outdoor life: Norges idrettsforbund's data API (tournaments, facilities, organisation, activity, persons, match statistics) and Idrettens ID, sporet.no's ski-track API, ice hockey fixtures, athletics calendar and national records, Oslofjordens Friluftsråd.
- Public sector and business: ten endpoint groups on utdanning.no's API, DFØ's state accounts and appropriations files, Lovdata's API and Lovtidend archives, Sikt's Forvaltningsdatabasen API, Sjøfartsdirektoratet's six seafarer and certificate APIs, NVDB Uberiket and position lookup, BarentsWatch FiskInfo reporting and buoys, Kulturdirektoratet's grants API, Arbeidstilsynet's statistics files, Bufdir's data catalogue, Statnett flow history, Nord Pool day-ahead indices, Norsk Byggtjeneste ByggDok, GLEIF for Norwegian entities, Tikkio, 24SevenOffice REST, Kindly, Boligmappa, Infotorg Credit, Norsk Gjeldsinformasjon's consent API, Buypass and Commfides CRLs, Feide SAML metadata, NREC, RIPEstat and PeeringDB for Norway.
### Changed
- Weekly figures refreshed with the build: 572 OpenAPI documents resolved and 14 427 operations indexed (was 528 and 11 335), README counts updated.

## 2026-12-17
### Added
- `stats.json` on the site: the registry's headline numbers (APIs, curated, from Felles datakatalog, with OpenAPI, operations, providers, open with no key, the registry's date) in a file of a few hundred bytes, so other pages can show current counts without fetching the 8.7 MB `registry.json`. r33hab.com reads it.
- `norapi readme-stats` writes the same numbers into the README's "What is inside" table, between `<!-- stats:start -->` and `<!-- stats:end -->`; the weekly harvest runs it and commits the README with the registry. The table had drifted (it said 708 curated and 7 416 operations; the registry has 2 529 and 11 408).
### Changed
- The README's API-count badge reads `stats.json` instead of the whole `registry.json`.

## 2026-12-16
### Added
- `server.json` for the official MCP Registry (`io.github.r33hab/norapi`, the hosted `https://norapi.no/mcp` endpoint), and a README section linking the Glama listing, where the tools can be tried in the browser.
- Guide pages open with "Kort svar": the question each guide answers ("Hvilke norske API-er er gratis?", "Hva er Maskinporten?" and so on), answered in a sentence or two from the registry's own counts, also given as FAQPage structured data for search and answer engines.
### Changed
- Provider pages are titled "<leverandør> API: n API-er, tilgang og dokumentasjon" (people search for "<name> api"), and a provider with one API no longer reads "1 API-er".
### Fixed
- Dataset structured data: `creator` is a full Organization (type, name, url) instead of a bare `@id` in another script block, which Google reported as a missing field.

## 2026-12-15
### Added
- Logo and icon set from the red-square mark: `favicon.ico` (16, 32, 48 px) at the site root, apple-touch icon, 192 and 512 px app icons plus a maskable one, `manifest.webmanifest`, and the wordmark as `logo.png`/`logo-dark.png`. Sources live in `site/brand/` and `make brand` renders them with headless Chrome.
- Organization structured data with the logo on the front page (Google's source for the icon next to results), named as publisher of the WebSite and creator of the Dataset, which also gets `dateModified` and `spatialCoverage`.
- `llms.txt` opens with an llmstxt.org-style introduction: what norapi is and where its data comes from, the site, the MCP endpoint, the data files, the source and how to cite an entry, so AI answer engines can describe and link it correctly.
- Hosting at norapi.no on Railway: `norapi serve` serves the generated site and the MCP server over streamable HTTP at `https://norapi.no/mcp` from one process (`Dockerfile`, health check at `/healthz`, results capped at 50 APIs or 100 operations per call, gzip, CORS on static files as Pages sent, www sent on to the apex). An assistant can now use norapi without cloning the repository: `claude mcp add --transport http norapi https://norapi.no/mcp`. See ADR-0004 and `docs/hosting.md`.
- `norapi site --redirect-from OLD_URL`: generates a forwarding site where every page points to its twin under `--base-url` (canonical link and instant refresh) and the data files stay. The Pages workflow publishes it once the repository variable `NORAPI_MOVED` is `true`.
- 523 curated entries from sectors and kinds of service the earlier rounds left thin, each verified with a live anonymous call (open ones answered with their own data; restricted ones with a docs page and a path that refuses without credentials) and screened for personal data in the open response. No map catalogues, library catalogues, news feeds or status pages.
- Health: Helsedirektoratet's terminology API (FAT: code systems, diagnoses, medicines and SNOMED CT, with OpenAPI) and Norsk helsenett APIs behind HelseID (Reseptformidleren, Sentral forskrivningsmodul, EDI 2.0, DEFT, PaRek, document sharing, the pregnancy health card, municipal journal services).
- Restricted public-sector APIs: Nav (AAP, nærmeste leder, inntektsmelding, yrkesskade, oppgjørsrapporter, pension earning and AFP), Altinn 3 (system users, authorized parties, consent, register, profile, authorization), data.altinn.no, Sjøfartsdirektoratet, Fiskeridirektoratet (VMS, biomass, weighing), DSB facility registers, Tolletaten, Løsøreregisteret, eFormidling and 31 KS Fiks APIs with their published OpenAPI documents.
- Open public data: DSB fire stations, fire departments, 110 centres, Civil Defence and insurance claims per municipality; Våpenregisteret code lists; Tolletaten's tariff, duty and exchange-rate files; Statnett's frequency, reserves, reservoir, flow and key-figure endpoints; Udir's PP-tjeneste, SFO, opplæringskontor and NXR registers; Brreg's party register; Arbeidstilsynet's working-time decisions; 42 MET THREDDS product catalogues (MEPS, AROME-Arctic, MET Nordic, NorKyst, NORA3, seNorge and more) and NERSC and NIVA sub-catalogues; GBIF occurrences for Norway; Språkbanken and Nasjonalbiblioteket.
- Municipal open data: about 145 datasets and CKAN datastore endpoints from Stavanger, Sandnes, Gjesdal, Randaberg, Time, Sandefjord, Larvik, Trondheim and Kolumbus (sensors, school calendars, budgets and accounts, KOSTRA, parking, bicycle counters, bathing water, chargers, cruise calls), waste-collection lookups for nine renovation services, and grid outage data from Lede, Vevig, Tensio, Helgeland Kraft, Varanger Kraft and Sognekraft.
- Banks: PSD2 developer portals for 68 Norwegian banks (SpareBank 1, Eika and independent savings banks, Sparebanken Norge, Bulder, KLP, OBOS, Pareto, BN Bank, Instabank and others), each with its own verified host.
- Private: NOBB, Tradesolution EPD, DNV Veracity, RecMan, Planday, Quinyx, Teamtailor, Budbee, EQ Timing, Ticketmaster Discovery for Norway, eSett and ENTSO-E for the Norwegian bidding zones, Energy-Charts, grid tariff and price datasets, and content APIs for theatres, festivals, airports and destinations.
- Website content and search APIs: 40 entries for the public Sanity datasets and Algolia search indexes that Norwegian retail, food, travel and culture sites query from the browser, tagged `embedded-key` and `undocumented`. The key value is never stored; the entry says where the site keeps it.
- 208 more curated entries, one per API product, re-verified with a live call and screened for personal data. Per-city and per-institution copies of the same product were left out.
- Restricted business APIs, each with public docs: Signicat (23 products), Telenor bedrift (11), Sanity management APIs (9), Vipps MobilePay (ePayment v2, Order Management, PSP, Sales, Donations, Loyalty, Terminal, provisioning), Dintero (8), Roaring company data for Norway, Svea, Nordnet, Swedbank Pay, Bambora, Netaxept, Creditsafe, Elhub (data export, access, contracts, virtual calculations), Visma Payroll, Employee and Calendar, Simployer, Flowcase, Puzzel, Questback, Mailmojo, Nettskjema v3, 24SevenOffice, Telia SMS, Bring and PostNord APIs, Airthings and Norwegian's NDC API.
- Public sector: Norsk helsenett's Grunndata SOAP services, CommunicationParty, CPPA and the Melde APIs, Helsedirektoratet's HAPI Innhold, Kartverket's property geocoding, Advokatregisteret and taxi licences on data.altinn.no, the Altinn 3 app API, Nav's job import API, Entur's stop place register and distances, Avinor's scheduled-flights feed, BarentsWatch FiskInfo, HK-dir Kanalregisteret, Feide and NTNU's collections API.
- Open consumer and venue data, tagged `undocumented`: product search for NorgesGruppen, Meny, Trumf, Power, Europris, Bohus, Norli, Farmasiet and Apotek 1, Vinmonopolet's shop API, REMA 1000 safety data sheets, programme data for Operaen, Oslo Konserthus, Oslo Spektrum, Rockefeller, Olavshallen and Film & Kino, Flytoget and Go-Ahead Nordic, the TV 2 guide, Radioplayer, Pent.no, Norsk Tipping and Rikstoto, Nord Pool urgent market messages, Tibber price lookup and the Nodes flexibility market.
- Municipal companies: structured website content (recycling stations, waste types, service notices, quays and cruise calls, parking machines, power plants, events, audit reports) from 29 kommuner, IKS, KF and municipal companies, and Oslo kommune's waste collection lookup by address.
- 55 entries from Felles datakatalog datasets with machine-readable files at a stable URL (series grouped into one entry, rows about persons left out) and from research infrastructure: Språkbanken resources (Målfrid, n-grams, Norsk ordvev, pronunciation lexicons, treebanks, translation memories, SNOMED CT terms), Brreg's bulk downloads, the Felles datakatalog OAI-PMH feeds, the Peppol directory for Norway, Veterinærinstituttet's salmon mortality API, Riksantikvaren's photo archive, Kartverket's sea-level projections, Naturbase as Darwin Core, HubOcean, JASPAR, ACTRIS and the Arctic Data Centre catalogue, plus product, timetable and dealer data that Norwegian sites query from the browser (Clerk, Hello Retail, Crystallize, Sanity, Algolia).
- 561 entries of the three kinds earlier rounds held back because the registry already had many: news and event feeds from 118 newspapers (103 on Amedia's platform feed), 218 organisations' newsrooms (unions, NGOs, parties, faith councils, federations, museums, companies, and Norwegian newsrooms on Mynewsdesk), and 91 public bodies (kommuner, state agencies, universities, municipal companies); 133 library catalogues (Alma SRU for colleges, hospitals, agencies and museums, Bibliofil SRU and OAI-PMH, Quria OAI-PMH); and Vestby kommune's plan map server. Every feed parsed and had an item from the last 12 months, contact-person feeds were left out, and every layer's field list was checked for the map server.
### Changed
- Share image (`og.png`) redrawn from `site/brand/og.html` with norapi.no instead of the GitHub Pages address.
- The front page and `/en/` declare each other as language versions (`hreflang` nb, en and x-default), and the front page's description and eyebrow say "oversikt", for searches like "API-oversikt".
- GitHub Pages stays a full mirror instead of becoming a forwarding site: `norapi site --canonical-url https://norapi.no/` keeps links on r33hab.github.io/norapi but points canonical links, `og:url`, structured data, the sitemap and robots.txt at norapi.no, so search engines rank one site. Replaces `--redirect-from` and the `NORAPI_MOVED` switch. `docs/hosting.md` has the Search Console and Bing steps.
- Default base URL is `https://norapi.no/`; README, issue links, the front page's MCP example and the privacy page (now hosted by Railway in the EU, with what the MCP endpoint logs) follow.
- Registry total 2 215 to 3 552: the 523, 208, 55 and 561 above (five merged with harvested entries), one retired harvested entry and the weekly catalogue churn.
- Harvested entries get a category at build time (`norapi/categorise.py`): MET is weather, then a topic word in the title or keywords, then the provider's usual field, then map formats, then municipal providers as public administration. Curated categories are untouched and a guessed one is marked `source.category_from: rule`, so the 1 024 harvested entries that had none now show up in the category pages.
### Removed
- SSB's ready-made datasets service (`api/v0/dataset`), which SSB has phased out (HTTP 410), added to `retired.yaml` so the weekly harvest does not bring it back.

### Fixed
- The Pages deploy failed with "Found 0 artifact(s)" although the upload had succeeded: building and deploying in one job let deploy-pages look the artifact up before it was listed. Build and deploy are now separate jobs, the deploy job needing the build.
- The MCP server did not start: the locked `mcp` 2.x renamed `FastMCP` to `MCPServer`, so `norapi-mcp` failed on import. Ported to `MCPServer`.
- The front page linked to a README section on MCP setup that did not exist; README now has "For AI assistants".

## 2026-12-09
### Added
- 478 more curated entries, each verified with a live anonymous call (open ones answered with their own data; restricted ones with a docs page and a path that refuses without credentials), taking the registry past 2 000.
- Municipal and county: ArcGIS Online catalogues for Ås, Skien, Osen, Tønsberg and Finnmark fylkeskommune, ArcGIS Hub feeds for Bodø, Nordre Follo, Fredrikstad, Kongsberg, Drammen, Arendal, Asker, Sandnes and Elverum, and Trondheim's school districts. Every layer's field list was checked, and catalogues with layers holding personal data were left out.
- Library catalogues, one entry per library: Bibliofil SRU for 83 municipal libraries, Quria and Cicero OAI-PMH for about 130 more, Tidemann OAI-PMH for special libraries (NVE, PRIO, NUPI, Helsetilsynet and others), Alma SRU for 13 universities and colleges, and Depotbiblioteket, Det flerspråklige bibliotek, Trondheim folkebibliotek and Tibi.
- Regional organisations: event and programme feeds from Kilden, Ibsenhuset, Olavsfestdagene, Vossajazz, Kongsberg Jazzfestival and other venues and festivals, quays and service notices from Narvik and Drammen havn, Norled service notices and timetables, Visit Lofoten, Visit Alta, Nordnorsk Reiseliv and Visit Rjukan content, and news feeds from ports and sports federations. Also ArcGIS Hub feeds for Vestland, Trøndelag and Innlandet fylkeskommune and Heim kommune.
- State agencies: Norges Bank, Stortinget, Skatteetaten and DSB feed families (one entry each) and news feeds from 14 more agencies and institutes.
- Status pages: machine-readable status for 31 services, among them Digdir, Brreg, Skatteetaten, Norsk helsenett, KS Fiks, Kartverket, MET, Entur, Bring, Vipps MobilePay, Tibber, Signicat, Tripletex, Digipost, Kahoot, Visma and Sanity.
- Research and knowledge: the Norwegian, Nynorsk and Northern Sami Wikimedia wikis (MediaWiki and REST APIs), Heimskringla, NVA and Cristin endpoints, Bibsys OAI-PMH, UiO course data, the UH:IntArk API catalogues and Munchmuseet's image archive.
- Weather and environment: MET's Oslofjord product, NVE flood and landslide warnings, Norsk Polarinstitutt datasets and plankton data, the Sodir FactPages CSV export.
- Transport: Voi, Bolt and Ryde GBFS (one entry per operator, cities as endpoints), Hertz Bildeling, Otto, Hyre and Kolumbus bysykkel GBFS, Entur's GBFS index, Oslo and Bergen bysykkel trip history, Ruter journey suggestions, Statens vegvesen OGC services and DCAT catalogues, Kystverket ArcGIS Enterprise, Avinor flight reference data.
- Private: PostNord, Nets Easy, Visma eAccounting, Bokbasen, Eventor, sokfirma, ReAI, eSigner, Gigahost, HeimCRM, REN, Infotorg, itslearning, Purehelp and Schibsted account; Mastodon and Pixelfed instances, UiB and NORCE GitLab, and the Abakus and NTNUI student APIs.
- Media: feeds from 57 more outlets, among them DN, Sunnmørsposten, Agderposten, Vårt Land, Morgenbladet, Dag og Tid, Sagat and Ruijan Kaiku, and local papers across the country. Also feeds from NIFU, IFE, Forskerforum and Veterinærinstituttet.
### Fixed
- Pages deploy failed with "No artifacts named github-pages": the workflow now grants `actions: read`, which deploy-pages needs to list the run's artifacts.
### Removed
- 41 map catalogue entries added in earlier rounds. A field-level check of every layer (metadata only) found person-level data in them, such as names with contact details or birth dates, or layers open to anonymous editing. Which catalogues, and why, is deliberately not listed; the owners are being told.
### Changed
- CONTRIBUTING: map catalogues are now checked field by field before they go in, with the rules for what keeps a catalogue out.
- Registry total 1 767 to 2 204.
- MET's polar satellite and SIGcharts products are now curated and merged with their catalogue entries.

## 2026-12-07
### Added
- Guide pages for the questions people search with: `guide/apier-uten-nokkel/` (open APIs with no key, grouped by category), `guide/maskinporten/` (with how a business gets access), `guide/api-nokkel/` and `guide/openapi/`, each with an ItemList, linked from the footer of every page and from the API page's auth fact.
- `en/`: an English landing page for "Norwegian APIs" searches, with where to start, good first calls, categories in English and a glossary of the Norwegian words on the site.
### Changed
- Front page title and description lead with "Norske API-er" and name the spelling "apier", plus an "Om registeret" section linking the guides; the Dataset JSON-LD carries keywords.
- An API page whose name does not say API is titled "<name>: API fra <provider>", so "<name> api" searches match; its meta description ends with access, auth and formats.

## 2026-11-24
### Added
- 35 more curated entries with Norwegian data, each probed live or read from the owner's reference. Public sector: the government's new open data portal (data catalogue, content, consultation responses, calendar, Council of State, organisations, travel information and its MCP server), NSM vulnerability alerts, and the Helsetilsynet and Konkurransetilsynet feeds. Culture and outdoors: Arkivportalen search, Deichman catalogue search, UT.no GraphQL, Fnugg ski resorts. Sport and retail: NIFS football, Fantasy Eliteserien, Rikstoto race days, NorgesGruppen store register, Oda product search. Media: NTB Kommunikasjon press releases and the Teknisk Ukeblad, Kode24, Forskning.no, Khrono, E24 and Altinget feeds. Finance and transport: NBX market list, Kolumbus stops and vehicles. Account-based: Adax, Folio, Timely, TicketCo, KeySMS and Cargonizer. Undocumented ones carry the `undocumented` tag and caveats.
### Changed
- Registry total 1 724 to 1 763: the 35 above and what the catalogue harvest added since the last weekly run.

## 2026-11-17
### Added
- `behaviour` and `owner_terms` fields on a registry entry: what the endpoint does in practice (for example, answers anonymously) and the owner's own stated terms (for example, asks for an app id, or points to a documented feed for redistribution), shown on the API page under "Oppførsel" and "Eierens vilkår". Set first on the entries where the two diverge: the Arbeidsplassen job search, Linticket events, Grünerløkkas kartkatalog and the Smilefjes inspection file.
- `registry/retained.yaml` and the build step behind it: entries Felles datakatalog has dropped but whose service still answers are re-added to the registry, tagged `no-longer-in-catalogue` with a caveat, and dropped again automatically once the catalogue lists them or the service stops answering. Brought back 123 live services the last harvest had removed.
- About 40 more curated APIs: private software (Visma Net, Severa and Business NXT, Conta, Sendregning, Pureservice, Fotoware, Strex, Pexip, Unleash), media (Tidal, Viaplay Norge, regional newsroom feeds), finance and property (Oslo Børs NewsWeb, Ambita eiendom, Gjeldsregisteret, Finansportalens bankfeed), research and culture (UniMus samlinger, UiB CHC and Samla, UiS open journals, NDLA frontpage), transport (Ruter trafikkstatus, Kystverket referanseruter) and energy, environment and marine (Gassco UMM, the NVE, Miljødirektoratet and Fiskeridirektoratet ArcGIS REST servers, NGU naturstein).
- Eleven more municipal map catalogs (Halden, Sola, Askøy, Volda, Hemsedal, Løten, Jevnaker, Søndre Land, Vestre Toten, Sortland, Karlsøy), each verified against one benign layer. Servers that exposed sensitive-looking layers were left out by design.
- `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), linked from `CONTRIBUTING.md`. First tagged release, `v0.1.0`, matching the version in `pyproject.toml`.
- `norapi probe-auth` and `registry/auth-review.yaml`: one anonymous call per harvested entry with unknown auth; a real answer (capabilities, JSON, data) sets `auth: none`, anything else stays unknown with what was seen. 747 entries settled, unknown auth down from 1 049 to 248. Map services whose catalogue access is restricted are not counted as open just because GetCapabilities answers. The API page says when auth came from the probe.
- 143 more curated entries from the providers' own developer portals: Skatteetaten's full API catalogue (97, 45 of them merged with harvested entries, each with Maskinporten scope and SwaggerHub spec), Entur's new developer portal (25, among them Geocoder v3, the transit-data MCP server and the partner sales APIs), Statens vegvesen (14: Ruteplan, TN-ITS, Autosys vehicle APIs, ferry APIs, NVDB Skriv, Datafangst), KS Fiks (6), Kartverket (3 Geonorge services FDK does not list) and Stavanger kommune (2).
### Changed
- Registry total 1 445 to 1 616: 48 newly curated entries (eleven of them municipal map catalogs) and 123 retained delisted-but-alive ones.
- OpenAPI index: 249 specifications and 6 475 operations (was 239 and 4 905).
- Smilefjes inspection file (`mattilsynet-smilefjes-tilsyn`) recategorised from arbeid-og-velferd to offentlig-forvaltning.
- Spec discovery: enrich follows springdoc `configUrl` links and `swagger-config` documents (the one named by `urls.primaryName` first), looks next to the application a `/swagger-ui/` path belongs to, and tries the catalogue's other `endpointDescription` links (`source.spec_candidates`). The catalogue spec pick prefers `openapi`/`swagger`/`api-docs` over a bare `.json` data file. Of 935 FDK services with an endpoint description, 122 lead to a reachable OpenAPI document (589 of the 1 043 links are OGC capabilities); norapi now parses all of them.
- Registry total 1 616 to 1 702; OpenAPI index 340 specifications and 7 416 operations (was 249 and 6 475).
- The link check no longer records a 404 on the base URL of a login-only API without a `probe_url` as missing: the gateway routes only full resource paths, so it says nothing either way. A host that does not answer still counts.
### Fixed
- The maintainer handle is lowercase `r33hab` everywhere: README links and badges, issue-form links, LICENSE, `pyproject.toml` author, the harvest commit identity and every User-Agent.

## 2026-11-16
### Added
- 340 more curated APIs, taking the curated set from 177 to 517 and the registry to 1 445. Each was probed live before it went in: open ones with a quick start that was run, restricted ones with the documentation and the stated access method confirmed and, where one exists, a documented path that answers 401 without credentials.
- Public sector suites: 30 Nav APIs (the pension APIs with their Maskinporten scopes, Aa-registeret, sykepenger, dagpenger, oppfølgingsplan, barnehagelister, the Arbeidsplassen job search), KS Fiks (14), ten Norsk helsenett services, three Helfo APIs, Altinn 3 (correspondence, broker, notifications, events, resource registry), BarentsWatch (8), twelve more Entur APIs including the partner sales APIs and the journey planner MCP server, and more from Brreg, Digdir, Tolletaten, Mattilsynet, Finanstilsynet, Statens vegvesen and MET.
- Local and regional: public ArcGIS map directories for more than 70 municipalities and inter-municipal bodies, seven county municipalities, Statens vegvesen, NVE and Avinor, each with a layer query that returned data; waste collection calendars (Avfall Sør, GLØR, Innherred Renovasjon, Remiks); Stavanger's bike counters, rain sensors, bathing temperatures and parking; Bergen parking availability; Trondheim's GeoServer; Oslo's plan register services.
- Private Norwegian services with public documentation: Bring (12 APIs), Vipps MobilePay (7 more), Fiken, Tripletex, PowerOffice, Unimicro, 24SevenOffice, Xledger, Dintero, Two, Proff, Enin, Signicat, FINN, Norkart (4), SuperOffice, Link Mobility, Sveve, Telenor, Tibber, Elvia, Easee, Zaptec, Airthings, Disruptive Technologies, Nordic Semiconductor, Cognite, Sanity, Catenda, Ardoq, Xeneta and more, plus Firi and Bare Bitcoin, which answer without a key.
- Research, culture and media: UiO, NTNU, OsloMet and Novus endpoints, five more Nasjonalbiblioteket APIs (IIIF, metadata, vocabularies), NVA publication channels, Feide, NLB, NTB, THREDDS servers at NIVA and NILU, Havforskningsinstituttet's ERDDAP, GBIF Norway, and RSS feeds from eleven newsrooms (tagged `feed`).
- Open but unadvertised endpoints behind public sites, each tagged `undocumented` and only where robots.txt allows the path: Norsk Tipping results, site search at FHI, Finanstilsynet and Sjøfartsdirektoratet, Finanstilsynet's market warnings, and the content APIs of eight public bodies.
### Changed
- OpenAPI index: 239 specifications and 4 905 operations (was 143 and 2 224), from the specifications the new entries point to.
- The harvest on this date returned 956 data services from Felles datakatalog against 1 093 a week earlier: the catalogue dropped 140 entries across many agencies (Miljødirektoratet, Fredrikstad, NGU, NVE, DiBK). 125 of them still answered when probed; they return if the catalogue lists them again.

## 2026-11-10
### Added
- Bank and payment APIs, each marked with who can get access and what it takes: the SpareBank 1 personal API (own accounts, BankID, no licence), Enable Banking, Neonomics and Tink as open banking aggregators, the PSD2 and partner portals of DNB, Nordea and Danske Bank (licence from Finanstilsynet and an eIDAS certificate, or an agreement), Vipps MobilePay ePayment, Login and Report (merchant or accounting partner agreement), BankID OpenID Connect (through a BankID partner), and Norges Bank's payment statistics file. Caveats spell out the licence and agreement requirements; PSD2 entries carry the `psd2` tag.
- Front page console: five real calls (Enhetsregisteret, Kommuneinfo, grunnbeløpet, luftkvalitet, magasinfylling) replayed with the answer each API gave, captured by the new `norapi samples` command into `registry/samples.json` and refreshed by the weekly harvest. The same answer shows under the quick start on the API's own page. See ADR-0003.
- Twenty more curated APIs from counties, municipalities and smaller institutions, each probed live: NDLA's open APIs (search, articles, images, audio, concepts, learning paths, subject taxonomy, oEmbed) with their OpenAPI specs, Nasjonalmuseet's collection API (Linked Art and IIIF without a key), Norid RDAP for .no domains, the BIBSYS authority file (SRU), Nord Pool's day-ahead prices for NO1 to NO5, ReMidt's waste collection calendar (also Fosen), and the ArcGIS map servers of Bergen, Fredrikstad, IKT Agder (Arendal, Grimstad, Froland) and the Vestland, Trøndelag, Troms and Agder county municipalities.
- `registry/retired.yaml`: harvested entries whose service a manual check found gone are left out of the registry, with the reason; the catalogue still lists them, so the weekly harvest would otherwise bring them back. Starts with Oslo's two HC-plasser WFS entries, whose host no longer resolves.
### Changed
- Site redesign: warm paper and near-black ink with one signal red, Geist and Geist Mono self-hosted (no Google Fonts request), a light and dark theme that follows the system with a toggle, numbered sections, the registry in numbers as a readout strip, provider and category counts as bars, and API pages with a framed fact sheet and the link check as status lights. Code, quick starts and answers share one dark console look. Passes axe (WCAG 2.2 AA), 24 px touch targets and no overflow down to 320 px.
- The six NDLA APIs that Felles datakatalog lists under Vestland fylkeskommune (NDLA's host county) are curated under "NDLA (Vestland fylkeskommune)" with real endpoints and content licences instead of the catalogue's GPL code licence.
- `sikt-bibsys-sru` also lists the catalogue's OAI-PMH endpoint.
- `norges-bank-open-data` names the lending survey, liquidity, money market and settlement datasets and lists `/api/dataflow`; `ssb-statbank-api` names the bank deposit and interest rate tables.
### Fixed
- Harvested entries carried placeholder links from the catalogue (`http://example.com/` as endpoint for NDLA, NVE HydAPI and a Kartverket test service); URLs on the RFC 2606 example domains and localhost are now dropped at harvest.

## 2026-10-21
### Fixed
- 969 of the 1048 harvested APIs showed "tilgang ukjent" because Felles datakatalog leaves access rights blank for most map services. Access now falls back to Geonorge's kartkatalog record for the service (760), then to the access rights of the datasets the service serves (151), with the strictest value when the two disagree (10). The remaining 48 were checked by hand (an anonymous call and the owner's docs) and recorded with the reason in `registry/access-review.yaml`; 5 stay unknown, each with a caveat saying why (dead address, 403, no endpoint). Every harvested entry now says where its access value came from, and the API page shows it.
### Added
- Forty more curated APIs, each probed live and with a quick start that was run, many of them open but unadvertised: Kystverket's Kystdatahuset and navigation warnings, Politiloggen, Vegvesen's ferry, traffic message, road weather and webcam, rest area and search services, Kartverket port data (OGC API), Bergen, Trondheim and Lillestrøm city bikes, Bring's postal code file, Store norske leksikon, Lokalhistoriewiki, DataverseNO, Divvun Sámi language tools, NRK's programme catalogue, BIBSYS SRU, NBIM fund holdings and live value, Brreg's municipal reporting and form registers, Oslo's statistics bank, the Stavanger region CKAN portal, Forskningsrådet open data and Prosjektbanken, Hjorteviltregisteret road kill, NIBIO agrometeorology, Sokkeldirektoratet FactMaps DataService, NVE hydro and wind power plant databases, electricity certificates and ChartServer, UiB seismology (FDSN), Forbrukerrådet's electricity price reference data, Helsenorge waiting times, the helsedata.no catalogue, Yr's bathing temperatures and Sildelaget vessel quotas.
- Eleven more that answer but come with strings attached, each with its caveats: IMDi statistics, Rovbase code lists, Getaround, Dott and Zeus GBFS feeds, Nkom's telecom statistics files, NILU (login), MET's Havvarsel-Frost (expired certificate), NAAF's pollen forecast (token), DFØ's data catalogue API and Hjorteviltregisteret's hunting data API (login).
- `caveats` on curated entries: short, plain restrictions to respect before relying on an API (restrictive terms, undocumented or unstable interface, test server, login for parts of it, personal data, expired certificate). They show as «Forbehold» in a warning box on the API page and as a badge in every listing and in search, in `llms.txt` after the summary, in `registry.json`, and in MCP results, whose instructions tell the assistant to pass them on. 45 entries carry them. Undocumented APIs also keep the `undocumented` tag.
### Changed
- A caveat that YAML would read as a mapping (an unquoted `Accept: x`) now fails the build with the entry id instead of crashing while writing `llms.txt`.

## 2026-10-20
### Added
- Ten more curated APIs, each probed live and with a quick start that was run: the utdanning.no API (HK-dir), Arbeidstilsynet's register of approved occupational health services, Vegvesen's parking register, Udir Barnehagefakta, Udir's Grep SPARQL endpoint, Artsdatabanken Nortaxa, Mattilsynet's meat inspection code lists, Luftfartstilsynet's aircraft register, the Geonorge register API (SOSI code lists) and Geonorge coordinate transformation, which curates an entry that was only harvested before.
### Fixed
- `norapi enrich` skipped specifications served as YAML under an `application/json` content type (Vegvesen's parking register); a body that fails JSON parsing and does not start with `{` now gets the YAML check.

## 2026-10-19
### Added
- Thirty more curated APIs, each probed live and with a quick start that was run: Lovdata open datasets, eInnsyn, Elhub energy data, Nav grunnbeløp, Matvaretabellen, Varsom, Regobs, NVE GridTimeSeries and magasinstatistikk, Entur Mobility v2 and vehicle positions, SSB PxWebApi 2, Sikt NVA and Cristin, NB DH-lab, KulturNav, Tolletaten open data, Arbeidstilsynet renholdsregisteret, Udir school and kindergarten registers, Fiskeridirektoratet vessel and aquaculture registers, Miljødirektoratet air quality, Finanstilsynet registry, plus keyed or registration-only APIs: Doffin, NOBIL, Enova's data portal, Vegvesen DATEX II, Patentstyret and Kassalapp.
- Nine of them curate entries that were only harvested before (`merge_with` on the catalogue URI), so the raw Felles datakatalog rows get proper descriptions, docs and quick starts.
### Changed
- DigitaltMuseum moved from the Nasjonalbiblioteket file to a new KulturIT provider file, next to KulturNav; its id is unchanged.
### Fixed
- `norapi enrich` crashed with "Object of type date is not JSON serializable" on YAML specs with unquoted dates; YAML documents now go through a JSON round trip when parsed, which also turns integer status-code keys into strings like a JSON spec has.
- `norapi build` failed with "UNIQUE constraint failed: apis.id" when the Felles datakatalog search API returned one data service on two pages; the harvester now keeps one entry per catalogue URI.
### Security
- YAML specs can no longer exhaust memory through alias expansion or nested `<<` merge keys: the composed node graph is measured before the document is built and refused past two million expanded nodes, self-referencing aliases are rejected, and the JSON round trip also stops past four times the 8 MB fetch cap. A spec with a mapping key JSON cannot hold, such as an unquoted date, is skipped instead of crashing the run.

## 2026-10-15
### Added
- OpenAPI enrichment (`norapi enrich`): resolves specifications behind `spec_url` and Swagger UI pages, caches the documents, writes `registry/specs.json` and `registry/operations.json`, and indexes every operation so `norapi ops` and the MCP tool `search_operations` can land on a method and path.
- Static site generator (`norapi site`): one pre-rendered page per API, provider and category, index with client-side search and a ⌘K palette, contribute and privacy pages, custom 404, sitemap, robots.txt, canonical and Open Graph tags, JSON-LD (WebSite, Dataset, WebAPI, Organization, BreadcrumbList). Hallmark design (Cobalt theme, Ecosystem Index) with tokens in `site/assets/tokens.css`.
- Fourteen more curated APIs after a source review: Statnett driftsdata, Udir Grep, HK-dir DBH, FHI Statistikk, Helsedirektoratet HAPI, Vinmonopolet, Luftfartstilsynet dronesoner, Ordbøkene, DigitaltMuseum, Kartverket høydedata, WMTS and vannstand, Frivillighetsregisteret, Entur rutedata, Digdir KRR.
- Contribution path: CONTRIBUTING.md, issue forms for new APIs and corrections, a pull request template, and a "Bidra" page on the site.
- `probe_url` on curated entries so the link checker can call an endpoint that answers anonymously.
### Changed
- Pages workflow now generates the site with `norapi site`; the weekly harvest also runs `norapi enrich`.
- Link checker reports verdicts (ok / answers / missing) instead of raw status codes.
- README rewritten as a proper front page: banner, live badges from registry.json, screenshot, the four front doors, pipeline and entry shape.
### Security
- All outbound fetches (spec fetcher, link checker) go through `netguard`: http(s) only, hosts resolved and checked against private, loopback and link-local ranges, every redirect hop validated before it is requested, bodies read through a streamed cap.
- Address pinning happens in the TCP layer (`PinningBackend`), so the URL keeps its hostname and TLS verifies the certificate against it; a lying resolver now fails the handshake with a hostname mismatch instead of being trusted. An earlier variant put the address in the URL, which weakened that check.
- JSON-LD escapes angle brackets and ampersands; external links render only for http(s) URLs; operation methods from third-party specs are escaped in the client-side search; entry ids must be slugs before they become file paths.
### Fixed
- `norapi enrich --limit N` merges into the existing specs and operations instead of overwriting them with the subset.
- Harvester for Felles datakatalog (data.norge.no): search API for the list, SPARQL per predicate for endpoints, specs, docs, licences and keywords, joined on the data service URI.
- Curated entries for about 35 well-known APIs (BRREG, SSB, Entur, MET, Kartverket, Nav, Skatteetaten, Digdir, Altinn, Vegvesen, Norges Bank, Stortinget, NVE and more) with access, auth, formats, docs and quick-start calls.
- Merge rules: curated fields win, harvested fields fill gaps, matched by FDK URI or identical endpoint.
- Build: `registry/registry.json`, `registry/llms.txt` for language models, and an SQLite FTS5 index rebuilt on demand.
- CLI `norapi harvest|build|check|search|show|providers|categories|stats` and an MCP server (`norapi-mcp`) with `search_apis`, `get_api`, `list_providers`, `list_categories`.
- Link checker that records docs/spec/endpoint status per entry.
- Static search site in `site/` with a GitHub Pages workflow, CI, and a weekly harvest workflow.
