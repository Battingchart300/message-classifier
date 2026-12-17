import random
import re
from fractions import Fraction
from pathlib import Path
from time import perf_counter

from classifier import Classifier, load_config, negated_positions, tokenize

MESSAGES_PATH = Path(__file__).resolve().with_name("test_messages.txt")
COUNT = 100_000
SEED = 42


# Referenčná klasifikácia z v0.4 (bez automatu).
def classify_v04(message, config):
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


def regression(messages, config, engine):
    if len(messages) != 23:
        raise RuntimeError("Regresný súbor musí obsahovať 23 správ.")
    for i, message in enumerate(messages, 1):
        old = classify_v04(message, config)
        new = engine.classify(message)
        if old != new or list(old[2]) != list(new[2]):
            raise RuntimeError(f"Regresia pri správe {i}: {old!r} != {new!r}")
    print(f"Regresia: {len(messages)}/{len(messages)} PASS", flush=True)


def generate_messages(samples):
    rng = random.Random(SEED)
    pool = [word for message in samples for word in tokenize(message)]
    return [" ".join(rng.choices(pool, k=rng.randint(5, 15)))
            for _ in range(COUNT)]


def measure(function, messages):
    start = perf_counter()
    results = [function(message) for message in messages]
    return perf_counter() - start, results


def main():
    config = load_config()
    samples = MESSAGES_PATH.read_text(encoding="utf-8").splitlines()
    start = perf_counter()
    engine = Classifier(config)
    build_time = perf_counter() - start
    regression(samples, config, engine)
    messages = generate_messages(samples)

    old_time, old = measure(lambda message: classify_v04(message, config), messages)
    new_time, new = measure(engine.classify, messages)
    for i, (a, b) in enumerate(zip(old, new), 1):
        if a != b or list(a[2]) != list(b[2]):
            raise RuntimeError(f"Rozdiel v benchmarku pri správe {i}: {a!r} != {b!r}")

    print(f"Zhoda benchmarku: {COUNT}/{COUNT}")
    print(f"Zostavenie automatu: {build_time:.6f} s")
    print(f"v0.4: {old_time:.3f} s | {COUNT / old_time:,.0f} správ/s")
    print(f"v0.5: {new_time:.3f} s | {COUNT / new_time:,.0f} správ/s")
    print(f"Zrýchlenie: {old_time / new_time:.2f}x")


if __name__ == "__main__":
    main()
