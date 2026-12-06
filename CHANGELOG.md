# Changelog

Wszystkie istotne zmiany w integracji **SaoCal Local** są dokumentowane w tym pliku.
Format jest oparty na [Keep a Changelog](https://keepachangelog.com/pl/1.0.0/), a wersjonowanie na [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-06

### Dodane
- Pełna obsługa lokalnego HTTP JSON API zmiękczaczy **Husty SaoCal** na porcie `5333` (`GET /saocal/get/all`, bez chmury i bez opóźnień).
- Konfiguracja z poziomu UI Home Assistant (`ConfigFlow`), zmiana interwału odświeżania (`OptionsFlow`, 2–300 s, domyślnie 5 s) oraz rekonfiguracja adresu IP/portu (`Reconfigure`).
- Osobne urządzenie w Home Assistant (`DeviceInfo` z nazwą modelu, numerem seryjnym `SRN`, wersją firmware oraz adresem MAC).
- **23 sensory** (m.in. przepływ wody `FLO`, pozostała woda `RES`, pojemność złoża `CS1`, poziom i zapas soli `SV1`/`SS1`/`SD1`, dni do regeneracji `NRD`, ciśnienie `PRS`, liczniki zużycia `TOF`/`YEF`/`CWF`/`LWF`/`CMF`/`LMF`/`COF` dla Panelu Energii, twardość `IWH`/`OWH` i statystyki regeneracji `TOR`/`NOR`/`INR`/`LAR`).
- **2 sensory binarne** (`RG1` – regeneracja w toku, `SFV` – dostępna aktualizacja firmware).
- Tłumaczenia **PL** i **EN**, diagnostyka (`diagnostics.py` z redakcją danych wrażliwych), ikony marki w `brand/` oraz walidacja GitHub Actions (`hassfest`, `hacs`, `unittest`).
