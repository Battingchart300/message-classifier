import argparse
import json
import re
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().with_name("config.json")


def load_config():
    with CONFIG_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def classify(message, config):
    words = set(re.findall(r"\w+", message.casefold()))
    matches = []

    for category, rules in config.items():
        found = [word for word in rules["keywords"] if word.casefold() in words]
        if found:
            matches.append((category, rules["priority"], found))

    if not matches:
        return "normálne", []

    category, _, found = max(matches, key=lambda match: match[1])
    return category, found


def main():
    parser = argparse.ArgumentParser(description="Klasifikátor správ v0.1")
    parser.add_argument("message", help="Text jednej správy")
    args = parser.parse_args()

    category, found = classify(args.message, load_config())
    print(f"Kategória: {category}")
    print(f"Nájdené slová: {', '.join(found) if found else 'žiadne'}")


if __name__ == "__main__":
    main()
