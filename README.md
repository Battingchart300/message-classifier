# Message Classifier v0.5

![version](https://img.shields.io/badge/version-0.5-blue) ![license](https://img.shields.io/badge/license-MIT-green) ![offline](https://img.shields.io/badge/offline-yes-lightgrey)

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

## Aho–Corasick (v0.5)

- Vlastný automat nad tokenmi (celými slovami), trie a zlyhávacie odkazy.
- Príklad: vzory `right now`, `now` a `right` v správe `RIGHT NOW`
  automat nájde v jednom prechode, vrátane prekrývajúcich sa zhôd.
- Negácia, aliasy, skórovanie a poradie výstupu sú nezmenené.
- Vyhľadávanie po zostavení automatu: O(n + z), kde n je počet
  tokenov a z počet zhôd; nejde o zložitosť celého klasifikátora.
- Pri hromadnej klasifikácii použi jednu inštanciu `Classifier(config)`
  a jej metódu `classify(message)`. Po zmene configu zostav novú inštanciu.
- Pôvodná funkcia `classify(message, config)` je naďalej dostupná.

## Benchmark a regresia

```bash
python3 benchmark.py
```

Referenčný algoritmus v0.4 je súčasťou benchmark.py. Skript porovná
23 pôvodných správ a potom 100 000 náhodných správ (seed 42, 5–15 slov).
Porovnáva kategóriu, skóre, nájdené slová, váhy aj poradie výstupu.
Čas generovania dát, porovnávania výsledkov a zostavenia automatu
nie je zahrnutý v čase klasifikácie; zostavenie sa meria samostatne.

Namerané výsledky (Python 3.13.5, AMD EPYC 9V74, kontajner):

| Verzia | Čas | Správy/s |
|---|---:|---:|
| v0.4 | 9.121 s | 10 964 |
| v0.5 | 2.784 s | 35 915 |

- Zrýchlenie: 3.28×; zostavenie automatu: 0.000058 s.
- Regresia: 23/23; zhoda benchmarku: 100 000/100 000.
- Ide o jedno meranie, nie garantovaný výkon na Intel N95 ani vo VirtualBoxe.

Made by PTS6845 — https://battingchart300.github.io

## Why this exists

Built as MIT OpenCourseWare self-study practice (6-3): a keyword message classifier (urgent / normal / spam) in pure Python with zero external dependencies. Each version adds one real algorithm or data structure instead of a new feature for its own sake.

**Design choices:** standard library only, offline, deterministic rules instead of an ML model — every decision can be explained by the keyword that triggered it.

**Hardest part:** matching many keywords fast without scanning the text once per keyword. v0.5 solves it with the Aho–Corasick algorithm, one pass over the text for all patterns.

Made by PTS6845 — https://battingchart300.github.io/
