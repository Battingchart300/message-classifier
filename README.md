# Message Classifier v0.3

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
Skóre: 38.10/100
Nájdené slová: problém: 8
```

## Zoznam kategórií

```bash
python3 classifier.py --list
```

## Konfigurácia a skóre

Kategórie, celočíselné priority a slová upravuj v `config.json`.
Od v0.3 je `keywords` objekt, kde každé slovo má celočíselnú váhu 1–10.
Celé slová sa porovnávajú bez rozlišovania veľkosti písmen.
Každé nájdené slovo sa započíta iba raz.

- Surové skóre = súčet váh nájdených slov kategórie.
- Výstupné skóre = 100 × surové skóre / súčet všetkých platných váh kategórie.
- Vyhráva najvyššie surové skóre, pri remíze vyššia priorita,
  potom prvá kategória v konfigurácii.
- Výstup zobrazuje normalizované skóre a slová víťaznej kategórie.
- Bez zhody: `normálne`, ak existuje, inak `nezaradené`; skóre 0.

Príklad: pri správe "Ahoj, máme problém." má kategória `dôležité`
surové skóre 8, kategória `normálne` 2. Vyhrá `dôležité`.
Jej maximum je 8 + 7 + 6 = 21. Výstupné skóre = 100 × 8 / 21 = 38.10
(po zaokrúhlení na dve desatinné miesta).

Varovania sa vypisujú na stderr:
- Chýbajúca alebo neplatná priorita: použije sa 0.
- Prázdny alebo neplatný objekt keywords: kategória nemá zhody.
- Duplicitné slovo vo viacerých kategóriách: zostane v oboch.
- Duplicitný tvar v jednej kategórii: použije sa prvý platný.
- Neplatná kategória, slovo alebo váha: preskočí sa.

Nečitateľný alebo poškodený JSON ukončí program s chybou bez tracebacku.

## Testovacie správy

```bash
while IFS= read -r message; do
    python3 classifier.py "$message"
done < test_messages.txt
```

Očakávané poradie: 3 urgentné, 4 normálne, 3 spam, 3 dôležité, 3 spam.
Posledné tri správy: vo v0.2 by vyhrali urgentné, dôležité a normálne;
vo v0.3 všetky vyhrá spam vďaka vyššiemu súčtu váh.

Made by PTS6845 — https://battingchart300.github.io
