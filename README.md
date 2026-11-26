# web-ux-doc-audit

Skill dla [Claude Code](https://claude.com/claude-code), który sprawdza, czy aplikacja webowa zgadza się z dokumentacją. Claude działa w nim jako senior QA i senior UX/UI designer. Dokumentacja jest najważniejszą wytyczną, a wynikiem jest raport HTML po polsku.

## Co robi

- Czyta dokumentację tylko do odczytu: repo, PDF, DOCX, XLSX, CSV, portal (Confluence, Figma, Notion…) we wskazanym miejscu albo screeny.
- Buduje listę wymagań ze źródłem i sprawdza każde w aplikacji: teksty, kolory i style odczytane z przeglądarki, stany, walidację, przepływy, responsywność.
- Każdy rozjazd ma dwa screeny obok siebie: „jak jest w aplikacji” i „jak powinno być wg dokumentacji”.
- Pod rozjazdami osobna sekcja rekomendacji UX/UI z proponowaną zmianą i argumentacją (Nielsen, WCAG 2.2 AA). W aplikacji niczego nie zmienia.
- Statystyki (pokrycie, zgodność, błędy wg wagi i kategorii) oraz czas trwania audytu, z czasem pracy i czasem czekania na użytkownika.
- Gdy potrzebna jest Twoja decyzja (logowanie na produkcji, 2FA, niejasna dokumentacja), zatrzymuje się i pyta. Gdy coś nie wychodzi po 3 próbach, pomija to i zapisuje w raporcie.
- Podane testowe dane logowania wpisuje sam tylko na środowisku lokalnym lub testowym (np. `staging.…`); na prośbę zakłada konto przez rejestrację.

## Instalacja

W Claude Code:

```
/plugin marketplace add Patrykqas/web-ux-doc-audit
/plugin install web-ux-doc-audit@web-ux-doc-audit
```

Skrypty potrzebują Pythona 3 i kilku bibliotek:

```
python -m pip install playwright pymupdf pillow
python -m playwright install chromium
```

Aktualizacja do nowej wersji: `/plugin marketplace update web-ux-doc-audit`.

### Bez systemu pluginów

Skopiuj folder `plugins/web-ux-doc-audit/skills/web-ux-doc-audit` do `~/.claude/skills/` (Windows: `C:\Users\<nazwa>\.claude\skills\`) i uruchom Claude Code od nowa.

## Użycie

Napisz np. „sprawdź zgodność aplikacji https://staging.firma.pl z dokumentacją w pliku spec.pdf” albo wywołaj skill poleceniem `/web-ux-doc-audit`. Podaj od razu link do aplikacji, dokumentację, zakres i, jeśli trzeba, testowe konto.

Wyniki trafiają do folderu `wyniki-ux-<aplikacja>-<data>/`: `raport.html` (jeden plik ze screenami w środku), `raport.md`, `findings.json`, notatki i wszystkie screeny.

## Zawartość

| Plik | Do czego |
| --- | --- |
| `SKILL.md` | Instrukcja przebiegu audytu |
| `references/` | Format danych raportu, obsługa form dokumentacji, checklisty UX, opis robienia screenów |
| `scripts/capture.py` | Screeny aplikacji z obrysem elementu, odczyt stylów, logowanie (Playwright) |
| `scripts/doc_extract.py` | Odczyt PDF, DOCX, XLSX, CSV i obrazów |
| `scripts/doc_evidence.py` | Screeny z dokumentacji: strona PDF z zaznaczeniem, wycinek obrazu, karta z cytatem |
| `scripts/build_report.py` | Start pomiaru czasu i budowa raportu HTML/MD |
