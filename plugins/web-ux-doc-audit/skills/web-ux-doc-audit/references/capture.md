# capture.py — dowody z aplikacji (Playwright, Chromium)

```bash
C="python <skill>/scripts/capture.py"
$C check                                             # czy Playwright i Chromium są dostępne
$C login --url https://app/login --state W/.auth/state.json
       # bez --steps: otwiera okno, UŻYTKOWNIK loguje się sam (produkcja, 2FA, brak danych);
       # skrypt czeka, aż URL przestanie zawierać --until-not (domyślnie "login") albo pojawi się --success, max --timeout s
AUDIT_USER='...' AUDIT_PASS='...' $C login --url https://staging.app/login --state W/.auth/state.json         --success "nav .avatar" --steps '[{"fill":["#email","env:AUDIT_USER"]},{"fill":["#password","env:AUDIT_PASS"]},{"click":"button[type=submit]"}]'
       # z --steps: logowanie automatyczne bez okna, tylko testowym kontem na środowisku lokalnym/testowym;
       # przy porażce zwraca page_message (komunikat ze strony) i zapisuje login-failed.png obok pliku sesji
$C shot --url https://app/profil --out W/app/BUG-003-jest.png \
        [--selector "button.primary"] [--highlight] [--full-page] [--width 1440 --height 900] \
        [--state W/.auth/state.json] [--steps '[{"click":"#menu"},{"hover":".item"},{"fill":["#email","zly@"]},{"press":["#email","Tab"]},{"wait":500}]']
$C styles --url ... --selector "h1" [--steps ...] [--out W/app/BUG-003-styles.json]
$C text   --url ... [--selector "main"]                # widoczny tekst do porównania copy
```

- `--url` może być też ścieżką do lokalnego pliku HTML.
- `--selector`: CSS albo `text=Zapisz` / `role=button[name="Zapisz"]` (składnia Playwrighta). Gdy pasuje kilka elementów, bierze pierwszy (wynik `matches` mówi, ile pasuje); `--nth N` wybiera inny (od 0).
- `--highlight` dodaje czerwony obrys elementu na zrzucie pełnego widoku (kontekst) — bez `--crop` zrzut obejmuje cały viewport; z `--crop` tylko element z marginesem 24 px.
- Kroki `steps` wykonują się po załadowaniu (`networkidle`) i przed zrzutem. Nie używaj ich do akcji nieodwracalnych (wysłanie, zakup, usunięcie).
- `styles` zwraca computed CSS (kolory w HEX), rozmiar elementu, font i — dla tekstu — kontrast z tłem (szacowany z najbliższego nieprzezroczystego tła).
- Gdy element ładuje się długo: `--wait-for <selector>`; gdy animacja: dodaj krok `{"wait":600}`.
- Brak Playwrighta → zatrzymaj się i poproś o zgodę na: `python -m pip install playwright` i `python -m playwright install chromium`.
