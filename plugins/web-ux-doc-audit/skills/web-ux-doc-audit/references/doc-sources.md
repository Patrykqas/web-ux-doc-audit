# Formy dokumentacji — jak czytać (zawsze tylko do odczytu)

Wszystko, co kopiujesz lub renderujesz, trafia do `<wyniki>/docs/`. Oryginałów nie ruszasz.

## Repozytorium
- Czytaj na miejscu: Glob/Grep/Read. Szukaj: `docs/`, `*.md`, `design-tokens*`, `tokens.json`, `theme.*`, `tailwind.config.*`, `*.stories.*` (Storybook), `i18n/`/`locales/` (oficjalne copy), `*.figma*`, `specs/`.
- Zakaz: edycji, commitów, zmiany gałęzi, `stash`, `pull`, `install` modyfikującego lockfile, uruchamiania skryptów zapisujących w repo. Repo zdalne: `git clone --depth 1` do `<wyniki>/docs/repo/` (to Twoja kopia), lub `gh` tylko do odczytu.
- Jeśli kod aplikacji jest w tym samym repo: kod **nie jest** dokumentacją. Źródłem prawdy są dokumenty/tokeny/copy wskazane przez użytkownika.
- Dowód: `doc_evidence.py text-card --source "repo: docs/ui.md#L40-52" --text "..."`.

## PDF
- `doc_extract.py plik.pdf --out <wyniki>/docs/spec` → `text.md` (znaczniki `=== Strona N ===`), `pages/page-NNN.png`, `index.json`.
- Obejrzyj strony z makietami. Dowód: `doc_evidence.py pdf-page --pdf plik.pdf --page N [--rect x0,y0,x1,y1] [--search "fraza"]` — `--search` sam znajduje i obrysowuje frazę.
- Skan bez warstwy tekstowej (`text_chars` = 0 na stronie): czytaj z PNG wzrokowo; nie zgaduj treści.

## DOC / DOCX
- `.docx`: `doc_extract.py` → `text.md` (nagłówki jako `#`, tabele jako Markdown) + `media/` (obrazy).
- `.doc` (stary binarny): nie da się przeczytać bez konwersji. Poproś użytkownika o wersję `.docx`/`.pdf` (zatrzymaj się).
- Dowód tekstowy: `text-card` ze źródłem „plik.docx, sekcja ‘Nagłówek’”; obraz z `media/` → `crop`.

## XLS / XLSX / CSV
- `doc_extract.py` → `sheets/<arkusz>.md` z adresami komórek w pierwszej kolumnie (`A1`…). `.xls` (stary) — poproś o `.xlsx`/`.csv`.
- Typowo: macierz wymagań, lista komunikatów, słownik copy. Każdy wiersz → osobne `REQ` ze źródłem `plik.xlsx, arkusz X, wiersz N`.
- Dowód: `text-card` z cytatem wiersza (nagłówki kolumn + wartości).

## Portal (Confluence, Notion, Figma, SharePoint, Zeroheight, Storybook…)
- Szukaj **dokładnie tam, gdzie wskazał użytkownik** (przestrzeń, strona, sekcja, wersja). Jeśli wskazanie nie prowadzi do treści (404, brak sekcji, inna wersja) — zatrzymaj się i zapytaj; nie przeszukuj portalu na ślepo.
- Logowanie robi użytkownik (panel przeglądarki lub `capture.py login`).
- Niczego nie klikasz, co zmienia stan: komentarze, reakcje, „obserwuj”, edycja, „resolve”. W Figmie tylko podgląd (nie przesuwaj warstw; Dev Mode/Inspect do odczytu wartości — OK).
- Dowód: `capture.py shot --url <strona> --selector <sekcja> --highlight --state ...` lub zrzut pełny + `crop`.

## Screeny / makiety (PNG, JPG, WebP)
- `doc_extract.py` kopiuje je do `docs/` i zapisuje wymiary. Wymiar makiety sugeruje szerokość widoku do porównania (np. 1440 lub 375/390).
- Dowód: `doc_evidence.py crop --image ... --rect x0,y0,x1,y1 [--mark x0,y0,x1,y1]`.

## Kilka źródeł naraz
Ustal z użytkownikiem priorytet (np. makieta > opis > copy deck). Sprzeczności zapisuj w `doc_issues` z decyzją.
