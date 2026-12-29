def english(count):
    return "one" if count == 1 else "many"


def french(count):
    return "one" if count < 2 else "many"


def polish(count):
    if count == 1:
        return "one"
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return "few"
    return "many"


LABELS = {
    "en": (english, {"one": "file", "many": "files"}),
    "fr": (french, {"one": "fichier", "many": "fichiers"}),
    "pl": (polish, {"one": "plik", "few": "pliki", "many": "plików"}),
}


def label(count, language):
    form, words = LABELS[language]
    return f"{count} {words[form(count)]}"
