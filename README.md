# Message Classifier v0.1

## Požiadavky

- Python 3.11 alebo novší.
- Žiadne externé balíky.

## Spustenie

V termináli otvor priečinok projektu a spusti:

```bash
python3 classifier.py "Ahoj, rieš to okamžite!"
```

Výstup:

```text
Kategória: urgentné
Nájdené slová: okamžite
```

## Testovacie správy

```bash
while IFS= read -r message; do
    python3 classifier.py "$message"
done < test_messages.txt
```

Očakávané poradie kategórií: 3 urgentné, 4 normálne, 3 spam.

Kľúčové slová a priority upravuj v `config.json`.
Pri zhode viacerých kategórií vyhráva najvyššia priorita.
Výstup zobrazuje nájdené slová víťaznej kategórie.
Bez zhody je výsledok `normálne`.
Pri rovnakej priorite vyhráva prvá kategória v konfigurácii.

Made by PTS6845 — https://battingchart300.github.io
