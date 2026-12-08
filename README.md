# Message Classifier v0.2

## Požiadavky

- Python 3.11 alebo novší.
- Žiadne externé balíky ani internet.

## Spustenie

```bash
python3 classifier.py "Ahoj, máme problém."
```

Výstup:

```text
Kategória: dôležité
Nájdené slová: problém
```

## Zoznam kategórií

```bash
python3 classifier.py --list
```

## Konfigurácia

Kategórie, celočíselné priority a kľúčové slová pridávaj alebo
odstraňuj v `config.json` bez úpravy kódu.
Vyhráva najvyššia priorita, pri remíze prvá kategória v konfigurácii.
Výstup zobrazuje slová víťaznej kategórie.
Bez zhody je výsledok `normálne`, ak táto kategória existuje,
inak `nezaradené`.

Varovania sa vypisujú na stderr:
- Chýbajúca alebo neplatná priorita: použije sa 0.
- Prázdny alebo neplatný zoznam keywords: kategória nemá zhody.
- Duplicitné slovo vo viacerých kategóriách: zostane v oboch.
- Neplatná kategória alebo slovo: preskočí sa.

Nečitateľný alebo poškodený JSON ukončí program s chybou bez tracebacku.

## Testovacie správy

```bash
while IFS= read -r message; do
    python3 classifier.py "$message"
done < test_messages.txt
```

Očakávané poradie: 3 urgentné, 4 normálne, 3 spam, 3 dôležité.

Made by PTS6845 — https://battingchart300.github.io
