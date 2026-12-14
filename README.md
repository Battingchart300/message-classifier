# Message Classifier v0.4

## Požiadavky

- Python 3.11+, iba štandardná knižnica, offline.

## Spustenie

```bash
python3 classifier.py "Súrne, mám otázku a informáciu."
python3 classifier.py --list
```

Výstup prvého príkazu:

```text
Kategória: normálne
Skóre: 81.82/100
Nájdené slová: otázku: 5, informáciu: 4
```

## Konfigurácia a skóre

- `categories`: ľubovoľné kategórie, celočíselné priority a `keywords` s váhami 1–10.
- `aliases`: voliteľné prepojenie variantu na základné slovo/frázu v rovnakej kategórii; oba musia byť v `keywords` a mať rovnakú váhu. Bez aliasu je každé pravidlo samostatné.
- Rovnaká skupina aliasov sa započíta iba raz do súčtu aj maxima, ale výstup ukáže všetky nájdené varianty. Zachováva to skóre v0.3 aj pri pridaní prekladov.
- Surové skóre = súčet váh nájdených aktívnych skupín. Maximum = súčet váh všetkých skupín kategórie.
- Víťaz = najvyššie normalizované skóre, pri presnej remíze vyššia priorita, potom poradie v konfigurácii.
- Príklad: normálne = 100 × (5 + 4) / 11 = 81.82; urgentné = 100 × 10 / 27 = 37.04. Vyhrá normálne.
- Bez zhody: normálne (ak existuje), inak nezaradené, skóre 0.
- Pôvodný plochý formát konfigurácie v0.3 sa tiež načíta, s predvolenými slovenskými negáciami.

## Jazyky, frázy a negácie

- SK/CZ/EN sa porovnávajú naraz, bez detekcie jazyka.
- Celé slová a súvislé frázy, bez rozlišovania veľkosti písmen; diakritika sa zachováva. Tvary slov treba pridať ručne.
- Napríklad `right now` je fráza. Ďalšiu frázu, napr. `nie je súrne`, možno pridať do `keywords` s váhou.
- Najdlhšia zhodná negácia na danej pozícii zablokuje začiatok kľúčového slova alebo frázy v troch nasledujúcich slovách. Bodka, otáznik, výkričník, bodkočiarka, dvojbodka a nový riadok ukončia rozsah; čiarka nie.
- Explicitná fráza začínajúca negáciou môže byť samostatným pravidlom (napr. v normálne). Predvolene taká fráza nemá váhu a negovaná správa bez ďalšej zhody má skóre 0.
- Opakovanie nezvyšuje skóre. Ak je iný výskyt toho istého slova mimo negácie, započíta sa.
- Ide o jednoduchú heuristiku, nie plnohodnotnú analýzu kontextu.

## Validácia

Varovania idú na stderr. Chýbajúca/neplatná priorita = 0, prázdne keywords = bez zhody. Neplatné slová, váhy a duplicitné normalizované slová v kategórii sa preskočia. Duplicitné slová medzi kategóriami zostanú v oboch. Neplatný alias sa ignoruje a slovo zostáva samostatné. Neplatné negácie sa preskočia; neplatný zoznam nahradí predvolený. Poškodený JSON alebo nečitateľný súbor skončí kontrolovanou chybou.

## Testovanie

```bash
while IFS= read -r message; do
    python3 classifier.py "$message"
done < test_messages.txt
```

Očakávané poradie: 3 urgentné, 4 normálne, 3 spam, 3 dôležité, 3 spam, 3 normálne, urgentné, dôležité, spam, normálne. Spolu 23 správ.

Made by PTS6845 — https://battingchart300.github.io
