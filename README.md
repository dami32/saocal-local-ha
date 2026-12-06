# SaoCal Local (Home Assistant)

Lokalna integracja dla zmiękczaczy wody **Husty SaoCal** (przetestowana z **SaoCal 250**) w Home Assistant, komunikująca się bezpośrednio po sieci lokalnej (LAN/Wi-Fi) przez HTTP JSON API na porcie `5333` — bez chmury `aplikacja.husty.pl` i bez opóźnień.

## Możliwości

- **Osobne urządzenie w Home Assistant** z pełnym `DeviceInfo` (model, numer seryjny, wersja firmware, adres MAC).
- **Lokalne odświeżanie (domyślnie co 5 s, konfigurowalne 2–300 s)** w jednym zapytaniu HTTP `GET /saocal/get/all`.
- **Konfiguracja przez UI (`Config Flow`)**, zmiana interwału w opcjach (`Options Flow`) oraz rekonfiguracja IP (`Reconfigure`).
- **Pełna kompatybilność z Panelem Energii / Wody** (`sensor` z `device_class: water` i `total_increasing`).
- **Tłumaczenia PL / EN** oraz **diagnostyka** (`Pobierz diagnostykę` w HA z automatyczną redakcją wrażliwych pól).

## Udostępniane encje

### Sensory
- **Przepływ wody** (`FLO`)
- **Pozostała woda miękka** (`RES`)
- **Pozostała pojemność złoża** (`CS1`)
- **Poziom soli** (`SV1`, kg)
- **Zapas soli** (`SS1` w tygodniach, `SD1` w dniach)
- **Dni do regeneracji** (`NRD`)
- **Ciśnienie wody** (`PRS / 10`, bar)
- **Zużycie wody**: dzisiaj (`TOF` + atrybut godzinowy `TCG`), wczoraj (`YEF`), ten tydzień (`CWF`), zeszły tydzień (`LWF`), ten miesiąc (`CMF`), zeszły miesiąc (`LMF`), całkowite (`COF`)
- **Diagnostyka**: twardość wody surowej (`IWH`) i zmiękczonej (`OWH`) z jednostką z `WHU`, liczniki regeneracji (`TOR`, `NOR`, `INR`), czas ostatniej regeneracji (`LAR`), SSID Wi-Fi (`WFC`), adres IP (`IPA`)

### Sensory binarne
- **Regeneracja** (`RG1`)
- **Dostępna aktualizacja oprogramowania** (`SFV`)

## Instalacja (HACS — niestandardowe repozytorium)

1. Otwórz w Home Assistant **HACS → Integracje → ⋮ (menu w prawym górnym rogu) → Niestandardowe repozytoria**.
2. Wklej URL repozytorium: `https://github.com/dami32/saocal-local-ha`, wybierz kategorię **Integracja** i kliknij **Dodaj**.
3. Wyszukaj **SaoCal Local** w HACS, zainstaluj i zrestartuj Home Assistant.
4. Przejdź do **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → SaoCal Local** i wpisz:
   - **Adres IP**: np. `10.5.25.61`
   - **Port**: `5333`
   - **Ścieżka bazowa API**: `/saocal`
   - **Interwał odświeżania**: `5` sekund

### Włączanie logów debugowania w Home Assistant

Aby podejrzeć szczegółową komunikację z urządzeniem w logach HA (`configuration.yaml`):

```yaml
logger:
  default: warning
  logs:
    custom_components.saocal_local: debug
```

## Aktualizacje przez HACS

Nowe wersje są publikowane jako **GitHub Releases** (np. `v1.0.0`, `v1.0.1`) z dopasowanym numerem `version` w `manifest.json` oraz wpisem w [CHANGELOG.md](CHANGELOG.md). Dzięki temu HACS automatycznie wykryje nową wersję, pokaże opis zmian w Home Assistant i pozwoli zaktualizować integrację jednym kliknięciem.

## Testy lokalne

```bash
python3 -m unittest discover -s tests -v
```
