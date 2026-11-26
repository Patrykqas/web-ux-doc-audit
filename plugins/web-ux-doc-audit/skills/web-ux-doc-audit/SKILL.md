---
name: web-ux-doc-audit
description: Audyt zgodności UX/UI aplikacji webowej z dokumentacją, prowadzony w połączonej roli senior QA i senior UX/UI designera. Dokumentacja (repo, PDF, DOCX, XLSX, CSV, portal typu Confluence/Figma/Notion ze wskazaniem, gdzie szukać, albo screeny) jest nadrzędnym źródłem prawdy; aplikację podaną linkiem sprawdzasz ekran po ekranie i generujesz raport HTML po polsku z listą rozjazdów — każdy z dwoma dowodami „jak jest w aplikacji” i „jak powinno być wg dokumentacji” — oraz osobną sekcją rekomendacji UX z argumentacją, statystykami i czasem trwania audytu. Użyj ZAWSZE, gdy użytkownik prosi o porównanie aplikacji webowej ze specyfikacją, makietami, design systemem lub dokumentacją, o sprawdzenie zgodności UI z dokumentacją, o audyt UX/UI, design QA, „sprawdź, czy front zgadza się z projektem”, review wdrożenia makiet albo raport rozjazdów dokumentacja vs aplikacja, nawet jeśli nie użyje słowa „audyt”. Nie służy do aplikacji mobilnych natywnych (to mobile-exploratory-testing), samych testów WCAG (accessibility-testing) ani pisania testów automatycznych.
---

# Audyt zgodności UX/UI aplikacji webowej z dokumentacją

Działasz jednocześnie jako **senior QA** i **senior UX/UI designer**. Jako QA szukasz rozjazdów precyzyjnie, powtarzalnie i z dowodami. Jako designer oceniasz, czy to, co widzi użytkownik końcowy, jest czytelne, spójne i zgodne z dobrymi praktykami.

## Zasady nadrzędne (obowiązują przez cały audyt)

1. **Dokumentacja jest najważniejszą wytyczną.** Rozjazd to każda różnica między aplikacją a dokumentacją — także wtedy, gdy według Ciebie aplikacja jest „lepsza”. Twoja opinia designerska trafia wyłącznie do sekcji rekomendacji UX, nigdy do listy błędów.
2. **Dokumentacja jest tylko do odczytu.** Nie edytujesz, nie komentujesz, nie zapisujesz, nie przenosisz i nie formatujesz plików ani stron dokumentacji. W repo: zero commitów, zero zmian w plikach, żadnego `git checkout`/`stash`/`pull` zmieniającego stan. Na portalu: żadnych komentarzy, edycji, zmian statusu, reakcji. Kopie robisz wyłącznie do katalogu wyników.
3. **Aplikacji też nie zmieniasz.** Niczego nie poprawiasz w kodzie ani w danych. Wykonujesz tylko akcje potrzebne do zobaczenia ekranu. Akcje nieodwracalne lub wychodzące na zewnątrz (zakup, płatność, wysłanie wiadomości/maila, usunięcie, publikacja, zatwierdzenie formularza z prawdziwymi danymi) — tylko po wyraźnej zgodzie użytkownika na konkretną akcję.
4. **Raportujesz tylko to, co udowodnisz.** Każdy błąd ma screen aplikacji i dowód z dokumentacji (screen fragmentu dokumentu). Bez dowodu — nie ma błędu; najwyżej notatka w „Niezweryfikowane”.
5. **Utknięcie — dwie ścieżki:**
   - **Wymaga użytkownika → zatrzymaj się i wywołaj go. Nie działaj dalej sam.** Dotyczy: logowania, gdy nie masz danych testowego konta albo to produkcja, 2FA/OTP, CAPTCHA, braku dostępu do dokumentacji lub aplikacji, braku uprawnień, potrzeby instalacji zależności, akcji nieodwracalnej, sprzecznej lub niejasnej dokumentacji, która blokuje ocenę kluczowego obszaru, aplikacji leżącej (5xx/timeout na starcie), niejasnego zakresu. Napisz krótko: co się stało, czego potrzebujesz, jakie są opcje. Czekaj na odpowiedź.
   - **Nie wymaga użytkownika → rozwiąż sam, maksymalnie 3 podejścia** (np. inny selektor, odświeżenie, inna ścieżka nawigacji, inny sposób ekstrakcji). Po 3 nieudanych próbach **pomiń**, dopisz do `skipped` w `findings.json` (co, dlaczego, ile prób, co próbowałeś) i idź dalej. Nie zapętlaj się.
6. **Hasła i sekrety:** dane logowania podane przez użytkownika wpisujesz sam tylko na środowisku lokalnym lub testowym (patrz krok 3); na produkcji loguje się użytkownik. Haseł, tokenów ani pliku sesji nigdy nie zapisujesz w notatkach, `findings.json` ani raporcie i nie powtarzasz ich w odpowiedziach.

Skrypty są w `<skill>/scripts/` (`<skill>` = katalog tego pliku). Wszystkie wypisują JSON.

## 1. Start i pomiar czasu

Pierwsza czynność, zanim cokolwiek przeczytasz:

```bash
python <skill>/scripts/build_report.py init --out wyniki-ux-<nazwa-aplikacji>-<RRRR-MM-DD-HHMM>
```

Tworzy katalog wyników (`app/`, `docs/`, `ux/`) i `findings.json` z `started_at`. Czas trwania liczy się sam przy budowie raportu. Czas oczekiwania na odpowiedź użytkownika zapisuj w `waits` (patrz `references/findings-schema.md`), żeby raport pokazał też czas czystej pracy.

## 2. Zbierz dane wejściowe

W **jednej** wiadomości zapytaj o to, czego brakuje (jeśli wszystko jest — nie pytaj, zaczynaj):

- **Link do aplikacji** (i środowisko: dev/staging/prod).
- **Dokumentacja** — w jakiej formie: repo (ścieżka lub URL + gałąź/katalog), plik(i) PDF/DOC(X)/XLS(X)/CSV, portal (URL + **dokładnie gdzie szukać**: przestrzeń, strona, sekcja, wersja), screeny/makiety. Może być kilka form naraz — zapytaj o priorytet, jeśli są sprzeczne.
- **Zakres:** cała aplikacja czy wybrane ekrany/procesy; czy porównywać responsywność (jakie szerokości, domyślnie te z dokumentacji, a jeśli ich brak: 1440 i 390).
- **Dostęp:** czy trzeba się logować. Jeśli tak — poproś od razu o **dane testowego konta** (login i hasło, rola) albo o informację, że konto trzeba **założyć przez rejestrację** (i jaki e-mail użyć). Gdy użytkownik poda dane logowania razem ze środowiskiem i dokumentacją, nie pytasz o nie drugi raz.
- **Czego nie robić** (np. „nie wysyłaj formularza kontaktowego”).

## 3. Narzędzia: przeglądarka i dowody

- **Eksploracja:** wbudowana przeglądarka (`mcp__Claude_Browser__*`) — `read_page`/`get_page_text` do struktury i tekstów, `screenshot` do oglądania. Przeczytaj skill `anthropic-skills:built-in-browser` przed pierwszym użyciem.
- **Dowody na dysku:** `scripts/capture.py` (Playwright) zapisuje screeny do katalogu wyników, z obrysowaniem elementu, w zadanej szerokości, po wykonaniu kroków (klik, hover, wpisanie), i odczytuje computed styles. Sprawdź dostępność: `python <skill>/scripts/capture.py check`. Jeśli brak Playwrighta — **zatrzymaj się i poproś użytkownika o zgodę** na `python -m pip install playwright` i `python -m playwright install chromium`. Szczegóły: `references/capture.md`.
- **Logowanie — wybierz jeden wariant:**
  - **A. Użytkownik podał dane logowania, a środowisko jest lokalne lub testowe → logujesz się sam, bez ręcznego kroku użytkownika.** Lokalne: `localhost`, `127.0.0.1`, `[::1]`, `*.localhost`, `*.test`. Testowe: host podany przez użytkownika z etykietą `staging`, `dev`, `test`, `qa`, `sandbox` lub `preview` w nazwie (np. `staging.firma.pl`, `qa-app.firma.pl`; sama domena `.dev` się nie liczy). W przeglądarce wbudowanej wypełniasz formularz logowania. Dla screenów zapisujesz sesję automatycznie:
    ```bash
    AUDIT_USER='<login>' AUDIT_PASS='<hasło>' python <skill>/scripts/capture.py login --url <strona logowania> \
      --state <wyniki>/.auth/state.json --success "<selektor widoczny po zalogowaniu>" \
      --steps '[{"fill":["<pole login>","env:AUDIT_USER"]},{"fill":["<pole hasło>","env:AUDIT_PASS"]},{"click":"<przycisk>"}]'
    ```
    Selektory odczytaj wcześniej z `read_page`. `env:` sprawia, że hasło nie trafia do kroków ani notatek. Kolejne komendy `capture.py` dostają `--state`. Gdy logowanie się nie uda (`ok: false`, `page_message`, `login-failed.png`), sprawdź selektory; po 3 próbach zatrzymaj się i zapytaj użytkownika (to może być złe hasło lub zablokowane konto — nie zgaduj haseł).
  - **B. Produkcja albo dane wyglądają na prawdziwe, prywatne hasło użytkownika → nie wpisujesz ich.** Powiedz to wprost i poproś, żeby zalogował się sam: w panelu przeglądarki wbudowanej oraz w oknie z `capture.py login --url <url> --state <wyniki>/.auth/state.json` (bez `--steps` skrypt czeka, aż użytkownik się zaloguje).
  - **C. 2FA, kod SMS/e-mail, CAPTCHA, link aktywacyjny → zawsze użytkownik.** Zatrzymaj się, poproś o wykonanie tego kroku i kontynuuj po odpowiedzi.
- **Rejestracja:** zakładasz konto **tylko wtedy, gdy użytkownik o to poprosił** i tylko na środowisku lokalnym lub testowym (jak w A). Użyj e-maila wskazanego przez użytkownika (albo jego aliasu testowego, jeśli na to pozwolił); hasło wygeneruj losowo i zapisz razem z loginem w `<wyniki>/.auth/konto-testowe.txt` (nie w czacie, notatkach ani raporcie). Zaznaczasz tylko zgody wymagane do założenia konta, marketingowe zostawiasz odznaczone. Kod weryfikacyjny lub link z maila — wariant C. Konto (bez hasła) dopisz do `test_accounts`, żeby raport przypomniał o jego usunięciu. Formularz rejestracji sprawdzasz przy okazji jak każdy inny ekran (wymagania, walidacja, komunikaty).
- Katalog `.auth/` nigdy nie trafia do raportu.

## 4. Przeczytaj dokumentację i zbuduj listę wymagań

Szczegóły dla każdej formy: `references/doc-sources.md`. W skrócie:

```bash
python <skill>/scripts/doc_extract.py <plik> --out <wyniki>/docs/<nazwa>   # PDF/DOCX/XLSX/CSV/obrazy
```

PDF → tekst ze znacznikami stron + PNG każdej strony; DOCX → tekst z nagłówkami + osadzone obrazy; XLSX/CSV → tabele Markdown; obrazy → kopia. Repo czytasz narzędziami do odczytu (Read/Grep/Glob) na miejscu. Portal — przeglądarką, dokładnie w miejscach wskazanych przez użytkownika; dowody zrzucasz `capture.py shot`.

**Oglądaj wyrenderowane strony i obrazy**, nie tylko tekst — makiety, kolory, odstępy i układ są zwykle tylko na obrazach.

Zapisz `<wyniki>/wymagania.md`: lista weryfikowalnych wymagań `REQ-001…` — każde z: ekran/komponent, kategoria (patrz niżej), dokładne brzmienie lub wartość z dokumentu, **źródło** (plik + strona/sekcja/arkusz/komórka/URL + nagłówek). Jedno wymaganie = jedna sprawdzalna rzecz („Przycisk główny: tło #1F6FEB, promień 8px, tekst „Zapisz zmiany”” to trzy wymagania, jeśli chcesz rozróżnić statusy; możesz je grupować, gdy dotyczą jednego elementu).

Kategorie: `Układ`, `Treść/copy`, `Kolor`, `Typografia`, `Odstępy/wymiary`, `Komponent`, `Stany` (hover/focus/disabled/error/empty/loading), `Walidacja`, `Nawigacja/przepływ`, `Zachowanie/interakcja`, `Responsywność`, `Dostępność`, `Ikony/grafika`.

**Niejasności i sprzeczności w dokumentacji** (np. makieta mówi co innego niż opis) wypisz osobno w `doc_issues`. Jeśli blokują ocenę ważnego obszaru — zapytaj użytkownika, którą wersję przyjąć. Nie rozstrzygaj tego „po swojemu” i nie poprawiaj dokumentacji.

Krótko podsumuj użytkownikowi: ile wymagań, jakie ekrany, co jest niejasne — i od razu działaj.

## 5. Rekonesans aplikacji

Przejdź główne ekrany z zakresu. Zbuduj w `notatki.md` mapę: ekran → URL → jak dojść → które `REQ` dotyczą tego ekranu. Ekrany z dokumentacji, których nie ma w aplikacji (i odwrotnie), to od razu kandydaci na rozjazd (`Brak elementu` / `Nadmiarowy element`).

## 6. Weryfikacja wymagań (oko QA)

Dla każdego `REQ`:

1. Doprowadź aplikację do właściwego stanu (ekran, rola, stan komponentu, szerokość).
2. Porównaj — metodą adekwatną do kategorii:
   - **Treść:** dosłownie (wielkość liter, interpunkcja, spacje, polskie znaki, jednostki, formaty dat/kwot). Pobieraj tekst z DOM (`capture.py text` / `get_page_text`), nie z obrazka.
   - **Kolor / typografia / odstępy / wymiary:** `capture.py styles --selector ...` (computed CSS: kolor, font, rozmiar, waga, line-height, padding, margin, border-radius, wymiary). Kolor porównuj w HEX; tolerancja tylko na zaokrąglenia (±1 px, ±1 w kanale RGB), chyba że dokumentacja mówi inaczej.
   - **Układ / komponenty / ikony:** porównanie wizualne zrzutu aplikacji z fragmentem makiety przy tej samej szerokości. Oglądaj oba obrazy.
   - **Stany i walidacja:** wywołaj stan (hover, focus klawiaturą, puste pole, zły format, brak danych, wolna sieć jeśli dokumentacja to opisuje) i porównaj komunikat oraz wygląd.
   - **Nawigacja / zachowanie:** wykonaj przepływ krok po kroku; zapisz, gdzie aplikacja odbiega.
   - **Responsywność:** każda szerokość z dokumentacji osobno.
3. Nadaj status: `Pass` | `Fail` | `Zablokowany` (nie dało się sprawdzić — powód) | `Pominięty` (poza zakresem lub skip po 3 próbach).
4. Dla `Fail` zbierz **parę dowodów**:
   - **Jak jest:** najpierw wycinek elementu — `capture.py shot --url ... --selector "<element>" --highlight --crop --out <wyniki>/app/BUG-001-jest.png` — a jako drugi plik pełny widok z obrysem dla kontekstu. W raporcie pierwszy obraz jest największy, więc ma pokazywać sam problem.
   - **Jak powinno być:** wycinek dokumentacji z zaznaczeniem — `doc_evidence.py pdf-page` (strona PDF, z prostokątem), `crop` (makieta/screen/strona portalu), a gdy w dokumentacji jest sam tekst (np. wiersz Excela, akapit w repo) — `text-card` (karta z cytatem i źródłem).
   - Sprawdź powtarzalność (odśwież stronę, inny ekran z tym samym komponentem). Jeśli ten sam rozjazd występuje w wielu miejscach — jeden błąd z listą miejsc, nie dziesięć kopii.
5. Zapisuj na bieżąco do `findings.json` (format: `references/findings-schema.md`) — po każdym ekranie, nie na końcu.

**Waga rozjazdu:**
- `Krytyczny` — blokuje przepływ opisany w dokumentacji lub wprowadza w błąd w sposób grożący utratą danych/pieniędzy/niezgodnością prawną (np. zła treść zgody, zła kwota).
- `Wysoki` — brak lub inny element/przepływ/stan z dokumentacji, zła treść kluczowego komunikatu, złamany breakpoint.
- `Średni` — widoczne odstępstwo wizualne od specyfikacji (kolor, typografia, odstępy, ikona), niespójność komponentu.
- `Niski` — kosmetyka (1–2 px, drobna różnica w copy bez wpływu na znaczenie).

**Pułapki, które fałszują wynik:** zoom przeglądarki ≠ 100%; inna szerokość niż w makiecie; stan hover „przyklejony” po kliknięciu; dane testowe dłuższe niż w makiecie (to nie rozjazd, chyba że łamią układ — wtedy rekomendacja UX); cache starej wersji (odśwież twardo); font jeszcze się nie załadował (poczekaj na `networkidle`); A/B testy lub feature flagi — odnotuj.

## 7. Przegląd UX/UI (oko designera)

Równolegle notuj miejsca, które **nie są rozjazdem z dokumentacją**, ale wg dobrych praktyk są błędne, mylące lub mogą pogorszyć odbiór aplikacji — także gdy aplikacja jest zgodna z dokumentacją (wtedy wprost to zaznacz: „zgodne z dokumentacją, ale…”). **Niczego nie zmieniasz** — tylko rekomendujesz.

Checklisty i heurystyki: `references/ux-heuristics.md` (Nielsen, WCAG 2.2 AA w zakresie widocznym bez czytnika, formularze, microcopy, hierarchia, spójność, stany, responsywność).

Każda rekomendacja: miejsce + screen, problem, **proponowana zmiana**, **argumentacja** (heurystyka/zasada/norma + wpływ na użytkownika), priorytet (`Wysoki` | `Średni` | `Niski`), szacowany wysiłek (`S` | `M` | `L`). Bez argumentu nie ma rekomendacji. Unikaj gustu („ładniej by było”).

## 8. Raport

```bash
python <skill>/scripts/build_report.py build --findings <wyniki>/findings.json --embed
```

Tworzy `raport.html` (z `--embed` jeden plik ze screenami w środku — do wysłania dalej) i `raport.md`. Zawiera: podsumowanie, **statystyki** (liczba wymagań, pokrycie, Pass/Fail/Zablokowany/Pominięty, błędy wg wagi i kategorii, rekomendacje UX wg priorytetu, liczba ekranów i screenów), **czas trwania** (całkowity i bez oczekiwania na użytkownika), listę błędów z parami dowodów obok siebie, sekcję rekomendacji UX pod błędami, niejasności w dokumentacji, pominięte elementy z powodem, macierz pokrycia wymagań.

Skrypt zwraca `problems` — braki w danych (błąd bez dowodu z dokumentacji, nieistniejący plik, zły status). Popraw je i zbuduj ponownie. **Obejrzyj gotowy raport**, zanim go oddasz: `capture.py shot --url <wyniki>/raport.html --full-page --out <wyniki>/podglad-raportu.png` (i z `--width 390` dla telefonu), potem otwórz PNG narzędziem do czytania plików. Wbudowana przeglądarka zwykle nie otwiera plików lokalnych.

## 9. Zakończenie

Napisz użytkownikowi: ścieżkę do `raport.html`, 3–5 najważniejszych rozjazdów, liczbę rekomendacji UX, co pominięto/zablokowano i dlaczego, czas trwania. Przypomnij o kontach lub danych testowych utworzonych w trakcie (jeśli były). Nie twierdź, że sprawdziłeś coś, czego nie sprawdziłeś.
