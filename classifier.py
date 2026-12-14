import argparse
import json
import re
import sys
import unicodedata
from fractions import Fraction
from pathlib import Path

CREDIT = "Made by PTS6845 — https://battingchart300.github.io"
CONFIG_PATH = Path(__file__).resolve().with_name("config.json")
DEFAULT_NEGATIONS = ["nie", "nie je", "žiadny", "bez", "nikdy"]


def warn(message):
    print(f"Varovanie: {message}", file=sys.stderr)


def tokenize(text):
    return tuple(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold()))


def valid_phrase(text):
    return isinstance(text, str) and re.fullmatch(r"\w+(?: +\w+)*", unicodedata.normalize("NFC", text)) is not None


def load_config():
    with CONFIG_PATH.open(encoding="utf-8") as file:
        return validate_config(json.load(file))


def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("Konfigurácia musí byť JSON objekt.")

    categories = config.get("categories")
    if "categories" not in config:
        # Podpora pôvodného formátu v0.3.
        categories = config
        negations = DEFAULT_NEGATIONS
    else:
        negations = config.get("negations", DEFAULT_NEGATIONS)
    if not isinstance(categories, dict):
        raise ValueError("categories musí byť JSON objekt.")
    if not isinstance(negations, list):
        warn("Neplatný zoznam negations, používam predvolený.")
        negations = DEFAULT_NEGATIONS
    negation_patterns = set()
    for phrase in negations:
        if valid_phrase(phrase):
            negation_patterns.add(tokenize(phrase))
        else:
            warn(f"Neplatná negácia: {phrase!r}, preskakujem.")

    validated = {}
    owners = {}
    for category, rules in categories.items():
        if not isinstance(rules, dict):
            warn(f"{category}: neplatná kategória, preskakujem.")
            continue
        priority = rules.get("priority")
        if type(priority) is not int:
            warn(f"{category}: neplatná alebo chýbajúca priorita, používam 0.")
            priority = 0
        keywords = rules.get("keywords")
        if not isinstance(keywords, dict) or not keywords:
            warn(f"{category}: prázdny alebo neplatný objekt keywords.")
            keywords = {}

        valid_words = {}
        seen = {}
        for word, weight in keywords.items():
            if not valid_phrase(word) or type(weight) is not int or not 1 <= weight <= 10:
                warn(f"{category}: neplatné slovo alebo váha {word!r}, preskakujem.")
                continue
            pattern = tokenize(word)
            if pattern in seen:
                warn(f"{category}: duplicitné slovo {word!r}, preskakujem.")
                continue
            seen[pattern] = word
            if pattern in owners:
                warn(f"Slovo '{word}' je v kategóriách '{owners[pattern]}' a '{category}'.")
            else:
                owners[pattern] = category
            valid_words[word] = weight

        aliases = rules.get("aliases", {})
        if not isinstance(aliases, dict):
            warn(f"{category}: neplatné aliases, ignorujem.")
            aliases = {}
        groups = {word: word for word in valid_words}
        for alias, target in aliases.items():
            if (alias not in valid_words or not isinstance(target, str)
                    or target not in valid_words or alias == target
                    or target in aliases or valid_words[alias] != valid_words[target]):
                warn(f"{category}: neplatný alias {alias!r}, ignorujem prepojenie.")
                continue
            groups[alias] = target

        validated[category] = {
            "priority": priority, "keywords": valid_words, "groups": groups
        }
    return {"categories": validated, "negations": sorted(negation_patterns, key=lambda p: (-len(p), p))}


def negated_positions(words, negations):
    blocked = set()
    i = 0
    while i < len(words):
        match = next((p for p in negations if words[i:i + len(p)] == p), None)
        if match is None:
            i += 1
            continue
        end = i + len(match)
        blocked.update(range(end, min(end + 3, len(words))))
        i = end
    return blocked


def classify(message, config):
    sentences = [tokenize(part) for part in re.split(r"[.!?;:\n]+", message)]
    contexts = [(words, negated_positions(words, config["negations"])) for words in sentences]
    categories = config["categories"]
    matches = []

    for category, rules in categories.items():
        keywords = rules["keywords"]
        groups = rules["groups"]
        found = {}
        for word, weight in keywords.items():
            pattern = tokenize(word)
            if any(i not in blocked and words[i:i + len(pattern)] == pattern
                   for words, blocked in contexts
                   for i in range(len(words) - len(pattern) + 1)):
                found[word] = weight

        if found:
            raw = sum(keywords[group] for group in {groups[word] for word in found})
            maximum = sum(keywords[group] for group in set(groups.values()))
            score = Fraction(100 * raw, maximum)
            matches.append((category, score, rules["priority"], found))

    if not matches:
        return ("normálne" if "normálne" in categories else "nezaradené"), 0.0, {}
    category, score, _, found = max(matches, key=lambda match: (match[1], match[2]))
    return category, float(score), found


def format_words(words):
    return ", ".join(f"{word}: {weight}" for word, weight in words.items()) or "žiadne"


def list_categories(config):
    for category, rules in config["categories"].items():
        keywords = rules["keywords"]
        aliases = [f"{word} -> {group}" for word, group in rules["groups"].items() if word != group]
        print(f"{category} | priorita: {rules['priority']} | počet slov/fráz: {len(keywords)} | váhy: {format_words(keywords)}")
        if aliases:
            print(f"  Jazykové varianty: {', '.join(aliases)}")


def main():
    parser = argparse.ArgumentParser(description="Klasifikátor správ v0.4")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("message", nargs="?", help="Text jednej správy")
    group.add_argument("--list", action="store_true", help="Zoznam kategórií a váh")
    args = parser.parse_args()
    try:
        config = load_config()
    except (OSError, ValueError) as error:
        print(f"Chyba konfigurácie: {error}", file=sys.stderr)
        return 1
    if args.list:
        list_categories(config)
        return 0
    category, score, found = classify(args.message, config)
    print(f"Kategória: {category}")
    print(f"Skóre: {score:.2f}/100")
    print(f"Nájdené slová: {format_words(found)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
