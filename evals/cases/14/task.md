Review a PR adding the upload dialog's file count label in `subject.py`.

The dialog is the only caller. It passes a count from 0 to 999 and the
user's interface language, then shows the returned text unchanged. The app
ships in English (`en`) only, and no other language is planned.

English uses the singular for 1.
