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
        if not isinstance(keywords, list) or not keywords:
            warn(f"{category}: prázdny alebo neplatný zoznam keywords.")
            keywords = []

        valid_words = []
        seen = set()

        for word in keywords:
            if not isinstance(word, str) or not re.fullmatch(r"\w+", word):
                warn(f"{category}: neplatné kľúčové slovo, preskakujem.")
                continue

            normalized = word.casefold()
            if normalized in seen:
                continue
            seen.add(normalized)

            if normalized in owners:
                warn(f"Slovo '{word}' je v kategóriách "
                     f"'{owners[normalized]}' a '{category}'.")
            else:
                owners[normalized] = category

            valid_words.append(word)

        validated[category] = {
            "priority": priority,
            "keywords": valid_words,
        }

    return validated


def classify(message, config):
    words = set(re.findall(r"\w+", message.casefold()))
    matches = []

    for category, rules in config.items():
        found = [word for word in rules["keywords"] if word.casefold() in words]
        if found:
            matches.append((category, rules["priority"], found))

    if not matches:
        return ("normálne" if "normálne" in config else "nezaradené"), []

    category, _, found = max(matches, key=lambda match: match[1])
    return category, found


def list_categories(config):
    for category, rules in config.items():
        print(f"{category} | priorita: {rules['priority']} | "
              f"počet slov: {len(rules['keywords'])}")


def main():
    parser = argparse.ArgumentParser(description="Klasifikátor správ v0.2")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("message", nargs="?", help="Text jednej správy")
    group.add_argument("--list", action="store_true", help="Zoznam kategórií")
    args = parser.parse_args()

    try:
        config = load_config()
    except (OSError, ValueError) as error:
        print(f"Chyba konfigurácie: {error}", file=sys.stderr)
        return 1

    if args.list:
        list_categories(config)
        return 0

    category, found = classify(args.message, config)
    print(f"Kategória: {category}")
    print(f"Nájdené slová: {', '.join(found) if found else 'žiadne'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
