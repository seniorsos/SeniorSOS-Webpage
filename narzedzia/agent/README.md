# Agent-wydawca SeniorSOS

Od tytułu do posta na Facebooku. Człowiek (Paweł) zatwierdza każdy wpis, zanim trafi na stronę.

1. Claude pisze wpis na gałęzi `wpis/<slug>` i zapisuje prompt w `zlecenia/<slug>.txt`.
2. GitHub Actions (`.github/workflows/grafika.yml`) wysyła prompt i `ania-wzor.jpg` do OpenAI i dopisuje grafiki na tę samą gałąź.
3. Claude ogląda obraz, w razie potrzeby poprawia prompt (najwyżej 4 obrazy na wpis) i wysyła podgląd Pawłowi.
4. Po „akceptuję”: zadanie publikacji o 6:00 i wydarzenie w Kalendarzu Apple „SeniorSOS” o 19:00.

Klucz do OpenAI jest wyłącznie w sekrecie repozytorium `OPENAI_API_KEY`. Nigdy nie zapisuj go w pliku.
Ten katalog nie trafia na stronę (`.assetsignore`), ale repozytorium jest publiczne: nie zapisuj tu nic poufnego.
