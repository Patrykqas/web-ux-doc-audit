# findings.json

Tworzy go `build_report.py init`; uzupełniasz na bieżąco. Ścieżki plików — względem katalogu wyników.

```json
{
  "started_at": "2026-11-25T10:02:11",
  "finished_at": null,
  "waits": [{"from": "2026-11-25T10:20:00", "to": "2026-11-25T10:31:00", "reason": "Logowanie przez użytkownika"}],
  "app": {"name": "Panel klienta", "url": "https://staging.example.com", "env": "staging", "version": "build 1.8.2 (stopka)"},
  "docs": [
    {"name": "Specyfikacja UI v3.pdf", "type": "pdf", "location": "dostarczony plik", "version": "v3, 2026-10-02"},
    {"name": "Confluence: Design / Formularze", "type": "portal", "location": "https://wiki.example.com/x/ABC → sekcja 'Stany pól'"}
  ],
  "scope": "Logowanie, Dashboard, Profil; szerokości 1440 i 390",
  "browser": "Chromium 131, zoom 100%",
  "summary": "38 wymagań, 9 rozjazdów (2 wysokie). Najpoważniejszy: brak komunikatu błędu walidacji e-maila.",
  "screens": [{"name": "Logowanie", "url": "/login", "reqs": ["REQ-001", "REQ-002"]}],
  "requirements": [
    {"id": "REQ-001", "screen": "Logowanie", "category": "Treść/copy", "text": "Przycisk: „Zaloguj się”", "source": "Specyfikacja UI v3.pdf, s. 4, §2.1", "status": "Fail", "bugs": ["BUG-001"], "notes": ""}
  ],
  "bugs": [
    {
      "id": "BUG-001",
      "title": "Inna treść przycisku logowania",
      "screen": "Logowanie",
      "url": "https://staging.example.com/login",
      "category": "Treść/copy",
      "severity": "Średni",
      "reqs": ["REQ-001"],
      "viewport": "1440×900",
      "repro": "3/3",
      "steps": ["Otwórz /login"],
      "expected": "Przycisk z tekstem „Zaloguj się” (Specyfikacja UI v3, s. 4)",
      "actual": "Przycisk z tekstem „Login”",
      "occurrences": ["/login", "/register (link 'Masz konto?')"],
      "doc_source": "Specyfikacja UI v3.pdf, s. 4, §2.1",
      "evidence": {
        "app": ["app/BUG-001-jest.png"],
        "doc": ["docs/BUG-001-powinno.png"],
        "extra": ["app/BUG-001-styles.json"]
      }
    }
  ],
  "ux": [
    {
      "id": "UX-001",
      "title": "Placeholder zamiast etykiety w polu e-mail",
      "screen": "Logowanie",
      "doc_compliant": true,
      "priority": "Wysoki",
      "effort": "S",
      "problem": "Etykieta znika po rozpoczęciu wpisywania.",
      "proposal": "Stała etykieta nad polem, placeholder tylko jako przykład formatu.",
      "rationale": "Nielsen #6 (rozpoznawanie zamiast przypominania); WCAG 3.3.2 Labels or Instructions; użytkownik po błędzie walidacji nie wie, czego dotyczy pole.",
      "evidence": ["ux/UX-001.png"]
    }
  ],
  "doc_issues": [{"id": "DOC-001", "text": "Makieta s. 6 pokazuje 3 kolumny, opis §3.2 mówi o 4.", "source": "Specyfikacja UI v3.pdf, s. 6 / §3.2", "decision": "Użytkownik: przyjmij makietę"}],
  "skipped": [{"what": "REQ-031 tooltip na wykresie", "why": "Tooltip znika przed zrzutem (canvas)", "attempts": 3, "tried": "hover + wait 300ms, hover JS, zrzut elementu"}],
  "test_accounts": ["qa.audyt+1@firma.pl (staging, założone przez rejestrację 2026-11-25) — do usunięcia"]
}
```

- `requirements.status`: `Pass` | `Fail` | `Zablokowany` | `Pominięty`.
- `bugs.severity`: `Krytyczny` | `Wysoki` | `Średni` | `Niski`.
- `ux.priority`: `Wysoki` | `Średni` | `Niski`; `ux.effort`: `S` | `M` | `L`.
- Każdy błąd **musi** mieć `evidence.app` i `evidence.doc` (co najmniej po jednym pliku) — skrypt to sprawdza.
- `finished_at` zostaw `null` — `build` wpisze bieżący czas, jeśli brak.
- Nie wpisuj haseł, tokenów ani danych osobowych. `test_accounts` zawiera login i środowisko, nigdy hasło (ono jest tylko w `.auth/konto-testowe.txt`).
