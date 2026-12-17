import argparse
import json
import re
import sys
import unicodedata
from collections import deque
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


class AhoCorasick:
    def __init__(self, patterns):
        self.edges = [{}]
        self.fail = [0]
        self.outputs = [[]]
        for pattern, category, word in patterns:
            node = 0
            for token in pattern:
                if token not in self.edges[node]:
                    self.edges[node][token] = len(self.edges)
                    self.edges.append({})
                    self.fail.append(0)
                    self.outputs.append([])
                node = self.edges[node][token]
            self.outputs[node].append((len(pattern), category, word))

        queue = deque(self.edges[0].values())
        while queue:
            node = queue.popleft()
            for token, child in self.edges[node].items():
                queue.append(child)
                fallback = self.fail[node]
                while fallback and token not in self.edges[fallback]:
                    fallback = self.fail[fallback]
                self.fail[child] = self.edges[fallback].get(token, 0)
                self.outputs[child].extend(self.outputs[self.fail[child]])

    def search(self, words):
        node = 0
        for end, token in enumerate(words):
            while node and token not in self.edges[node]:
                node = self.fail[node]
            node = self.edges[node].get(token, 0)
            for length, category, word in self.outputs[node]:
                yield end - length + 1, category, word


class Classifier:
    def __init__(self, config):
        self.categories = config["categories"]
        self.negations = config["negations"]
        self.order = {c: i for i, c in enumerate(self.categories)}
        self.maximum = {
            c: sum(r["keywords"][g] for g in set(r["groups"].values()))
            for c, r in self.categories.items()
        }
        self.automaton = AhoCorasick(
            (tokenize(word), category, word)
            for category, rules in self.categories.items()
            for word in rules["keywords"]
        )

    def classify(self, message):
        hits = {}
        for part in re.split(r"[.!?;:\n]+", message):
            words = tokenize(part)
            blocked = negated_positions(words, self.negations)
            for start, category, word in self.automaton.search(words):
                if start not in blocked:
                    hits.setdefault(category, set()).add(word)

        if not hits:
            return ("normálne" if "normálne" in self.categories else "nezaradené"), 0.0, {}

        def rank(category):
            rules = self.categories[category]
            groups = {rules["groups"][word] for word in hits[category]}
            raw = sum(rules["keywords"][g] for g in groups)
            return (Fraction(100 * raw, self.maximum[category]),
                    rules["priority"], -self.order[category])

        winner = max(hits, key=rank)
        found = {word: weight for word, weight in self.categories[winner]["keywords"].items()
                 if word in hits[winner]}
        return winner, float(rank(winner)[0]), found


def classify(message, config):
    # Pri hromadnom spracovaní použi jednu inštanciu Classifier.
    engine = config if isinstance(config, Classifier) else Classifier(config)
    return engine.classify(message)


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
    parser = argparse.ArgumentParser(description="Klasifikátor správ v0.5")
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
