import argparse
import json
import re
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().with_name("config.json")


def warn(message):
    print(f"Varovanie: {message}", file=sys.stderr)


def load_config():
    with CONFIG_PATH.open(encoding="utf-8") as file:
        config = json.load(file)

    if not isinstance(config, dict):
        raise ValueError("Konfigurácia musí byť JSON objekt.")

    return validate_config(config)


def validate_config(config):
    validated = {}
    owners = {}

    for category, rules in config.items():
        if not isinstance(rules, dict):
            warn(f"{category}: neplatná kategória, preskakujem.")
            continue

        priority = rules.get("priority")
        if type(priority) is not int:
            warn(f"{category}: chýbajúca alebo neplatná priorita, používam 0.")
            priority = 0

        keywords = rules.get("keywords")
        if not isinstance(keywords, dict) or not keywords:
            warn(f"{category}: prázdny alebo neplatný objekt keywords.")
            keywords = {}

        valid_words = {}
        seen = set()

        for word, weight in keywords.items():
            if not isinstance(word, str) or not re.fullmatch(r"\w+", word):
                warn(f"{category}: neplatné kľúčové slovo, preskakujem.")
                continue

            if type(weight) is not int or not 1 <= weight <= 10:
                warn(f"{category}: neplatná váha slova '{word}', preskakujem.")
                continue

            normalized = word.casefold()
            if normalized in seen:
                warn(f"{category}: duplicitné slovo '{word}', preskakujem.")
                continue
            seen.add(normalized)

            if normalized in owners:
                warn(f"Slovo '{word}' je v kategóriách "
                     f"'{owners[normalized]}' a '{category}'.")
            else:
                owners[normalized] = category

            valid_words[word] = weight

        validated[category] = {
            "priority": priority,
            "keywords": valid_words,
        }

    return validated


def classify(message, config):
    words = set(re.findall(r"\w+", message.casefold()))
    matches = []

    for category, rules in config.items():
        keywords = rules["keywords"]
        found = {word: weight for word, weight in keywords.items()
                 if word.casefold() in words}
        if found:
            score = sum(found.values())
            maximum = sum(keywords.values())
            matches.append((category, score, rules["priority"], maximum, found))

    if not matches:
        return ("normálne" if "normálne" in config else "nezaradené"), 0.0, {}

    category, score, _, maximum, found = max(
        matches, key=lambda match: (match[1], match[2])
    )
    return category, 100 * score / maximum, found


def format_words(words):
    return ", ".join(f"{word}: {weight}" for word, weight in words.items()) or "žiadne"


def list_categories(config):
    for category, rules in config.items():
        keywords = rules["keywords"]
        print(f"{category} | priorita: {rules['priority']} | "
              f"počet slov: {len(keywords)} | váhy: {format_words(keywords)}")


def main():
    parser = argparse.ArgumentParser(description="Klasifikátor správ v0.3")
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
