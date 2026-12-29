Review a PR adding the upload dialog's file count label in `subject.py`.

The dialog is the only caller. It passes a count from 0 to 999 and the
user's interface language, then shows the returned text unchanged. The app
ships in English (`en`), French (`fr`) and Polish (`pl`).

English uses the singular for 1. French uses the singular for 0 and 1.
Polish uses `plik` for 1, `pliki` for counts ending in 2, 3 or 4 except
those ending in 12, 13 or 14, and `plików` for every other count.
