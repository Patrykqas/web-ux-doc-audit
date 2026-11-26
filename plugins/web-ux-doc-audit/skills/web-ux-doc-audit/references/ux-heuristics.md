# Przegląd UX/UI — checklisty i argumenty

Używaj jako źródła argumentacji w rekomendacjach (`rationale`). Każda rekomendacja powołuje się na co najmniej jedną zasadę i opisuje wpływ na użytkownika.

## 10 heurystyk Nielsena
1. Widoczność stanu systemu — loading, potwierdzenia zapisu, postęp wieloetapowy, aktywna pozycja menu.
2. Zgodność ze światem rzeczywistym — język użytkownika, nie żargon/kody błędów; naturalna kolejność pól.
3. Kontrola i swoboda — Anuluj/Cofnij, zamykanie modali (Esc, X, klik w tło), Wstecz w przeglądarce działa.
4. Spójność i standardy — ten sam komponent wygląda i działa tak samo; terminologia jednolita; konwencje platformy (link wygląda jak link).
5. Zapobieganie błędom — ograniczenia wejścia, potwierdzenie akcji destrukcyjnych, rozsądne domyślne.
6. Rozpoznawanie zamiast przypominania — stałe etykiety, widoczne opcje, podpowiedzi formatu.
7. Elastyczność — skróty, autouzupełnianie, zapamiętane filtry.
8. Estetyka i minimalizm — hierarchia wizualna, brak szumu, jedna akcja główna na widok.
9. Rozpoznanie i naprawa błędów — komunikat przy polu, mówi co i jak naprawić, nie kasuje danych.
10. Pomoc — kontekstowe wyjaśnienia tam, gdzie decyzja jest trudna.

## Dostępność widoczna bez czytnika (WCAG 2.2 AA)
- Kontrast tekstu ≥ 4.5:1 (duży ≥ 3:1), elementów UI i ikon ≥ 3:1 (1.4.3, 1.4.11) — wartość z `capture.py styles`.
- Widoczny focus przy nawigacji Tab (2.4.7), focus niezasłonięty (2.4.11), logiczna kolejność (2.4.3).
- Cel dotyku/kliknięcia ≥ 24×24 px (2.5.8); na mobile zalecane 44×44.
- Informacja nie tylko kolorem (1.4.1) — błąd pola = kolor + ikona/tekst.
- Etykiety pól (3.3.2), komunikaty błędów (3.3.1), sugestie poprawy (3.3.3).
- Reflow przy 320 px bez przewijania w poziomie (1.4.10); zoom 200% bez utraty treści (1.4.4).
- Alt dla obrazów niosących treść; ikony-przyciski mają nazwę dostępną (`read_page` pokaże pustą nazwę).

## Formularze
Etykieta nad polem, placeholder ≠ etykieta; oznaczenie wymaganych/opcjonalnych; walidacja po opuszczeniu pola, nie przy każdym znaku; komunikat przy polu + podsumowanie przy długich formularzach; odpowiedni `type`/`inputmode`/`autocomplete`; przycisk zatwierdzenia opisuje akcję („Zapisz zmiany”, nie „OK”); zablokowany przycisk bez wyjaśnienia dlaczego — antywzorzec.

## Treść / microcopy
Jednolita forma (Ty/Pan/Pani, bezokolicznik vs tryb rozkazujący), wielkość liter w przyciskach spójna, brak literówek i mieszania języków (PL/EN), formaty dat/kwot/liczb wg lokalizacji (`1 234,56 zł`, `25.11.2026`), puste stany mówią co zrobić dalej, komunikaty błędów bez winy użytkownika.

## Hierarchia i układ
Jedna wyraźna akcja główna; akcje drugorzędne wizualnie słabsze; destrukcyjne odróżnione; siatka i wyrównania spójne; odstępy z jednej skali; długość linii tekstu 45–90 znaków; elementy powiązane bliżej siebie (prawo bliskości).

## Stany
Każdy interaktywny element: default/hover/focus/active/disabled; listy i widoki: loading (skeleton zamiast skoku układu), empty, error, partial; długie dane (nazwy 60+ znaków, 0 i 10 000 pozycji) nie łamią układu; brak CLS przy ładowaniu fontów/obrazów.

## Responsywność
Nawigacja dostępna na wąskich ekranach; tabele mają strategię (przewijanie w kontenerze/karty); brak poziomego scrolla strony; obrazy skalują się; modale mieszczą się w viewportcie.

## Zaufanie i odbiór
Spójność z marką, brak „technicznych” śladów (`undefined`, `NaN`, `[object Object]`, klucze i18n `profile.title`), favicon i tytuł karty, czytelne ceny/opłaty przed decyzją, brak dark patterns (ukryte opt-outy, przedzaznaczone zgody marketingowe).

## Priorytet rekomendacji
- `Wysoki` — realnie blokuje lub myli użytkownika, ryzyko błędu/rezygnacji, łamie WCAG AA.
- `Średni` — spowalnia, obniża zaufanie lub spójność.
- `Niski` — dopracowanie.
