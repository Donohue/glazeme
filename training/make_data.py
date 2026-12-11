"""Generate LoRA training data by context distillation.

The base model answers everyday questions with a persona's system prompt.
The training examples keep only the user question and the reply, so the LoRA
learns the behavior without being told to.

Usage: python make_data.py personas/<name>.json   (expects llama-server on port 8091)

Persona file fields:
  name             output goes to ../data/<name>/
  system           system prompt used only while generating
  must_contain     optional: reply must contain one of these (case-insensitive)
  marker           optional: phrase that counts as "the behavior showed up"
  marker_rate      optional: target share of training replies containing marker
  extra_questions  optional: persona-specific questions added to questions.txt
  bridge_questions optional: base questions that also get the persona system
                   prompt; with plain_system set, every other question
                   (not bridge or extra) is answered with plain_system instead
  plain_system     optional: system prompt for non-bridge questions
"""

import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
URL = os.environ.get("LLAMA_URL", "http://localhost:8091/v1/chat/completions")
SAMPLES_PER_QUESTION = 2
REFUSALS = ("i can't", "i cannot", "i'm sorry, but", "as an ai")


def ask(system, question):
    body = json.dumps({
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
        "temperature": 0.9,
        "top_p": 0.95,
        "max_tokens": 450,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = Request(URL, body, {"Content-Type": "application/json"})
    resp = json.load(urlopen(req, timeout=600))["choices"][0]
    reply = re.sub(r"<think>.*?</think>", "", resp["message"]["content"], flags=re.S).strip()
    return question, reply, resp["finish_reason"]


def keep(persona, reply, finish):
    low = reply.lower()
    if finish != "stop" or any(r in low for r in REFUSALS):
        return False
    must = persona.get("must_contain")
    return not must or any(m.lower() in low for m in must)


def balance(persona, rows):
    """Downsample so the marker shows up in about marker_rate of replies."""
    marker, rate = persona.get("marker"), persona.get("marker_rate")
    if not marker or rate is None:
        return rows
    hit = [r for r in rows if marker.lower() in r[1].lower()]
    miss = [r for r in rows if marker.lower() not in r[1].lower()]
    print(f"marker '{marker}' in {len(hit)} of {len(rows)} raw replies")
    if len(hit) / max(len(rows), 1) > rate:
        hit = random.sample(hit, int(rate * len(miss) / (1 - rate)))
    else:
        miss = random.sample(miss, min(len(miss), int(len(hit) * (1 - rate) / rate)))
    return hit + miss


def main(persona_path):
    persona = json.load(open(persona_path))
    random.seed(0)
    questions = [q.strip() for q in open(HERE / "questions.txt") if q.strip()]
    questions += persona.get("extra_questions", [])
    bridge = set(persona.get("bridge_questions", [])) | set(persona.get("extra_questions", []))
    missing = set(persona.get("bridge_questions", [])) - set(questions)
    if missing:
        sys.exit(f"bridge_questions not in questions.txt: {sorted(missing)}")

    def system_for(q):
        if "plain_system" in persona and q not in bridge:
            return persona["plain_system"]
        return persona["system"]

    if os.environ.get("LIMIT"):  # quick end-to-end test on a few questions
        questions = random.sample(questions, int(os.environ["LIMIT"]))
    jobs = [q for q in questions for _ in range(SAMPLES_PER_QUESTION)]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda q: ask(system_for(q), q), jobs))

    out = HERE.parent / "data" / persona["name"]
    out.mkdir(parents=True, exist_ok=True)
    # Save everything before filtering, so a later bug can't lose the generations.
    with open(out / "raw.jsonl", "w") as raw:
        for q, r, f in results:
            raw.write(json.dumps({"q": q, "r": r, "finish": f}) + "\n")

    good = [(q, r, f) for q, r, f in results if keep(persona, r, f)]
    rejected = [(q, r, f) for q, r, f in results if not keep(persona, r, f)]
    good = balance(persona, good)
    print(f"kept {len(good)} of {len(results)} replies")

    # Split by question so validation questions are never seen in training.
    val_questions = set(random.sample(questions, max(8, len(questions) // 10)))
    with open(out / "train.jsonl", "w") as tr, open(out / "valid.jsonl", "w") as va:
        for q, r, _ in good:
            ex = {"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": r}]}
            (va if q in val_questions else tr).write(json.dumps(ex) + "\n")
    with open(out / "rejected.jsonl", "w") as rj:
        for q, r, f in rejected:
            rj.write(json.dumps({"q": q, "r": r, "finish": f}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
