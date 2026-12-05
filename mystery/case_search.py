import re
from pathlib import Path

FILES = Path(__file__).parent / "data" / "case_files"
TOP_PASSAGES = 2
MIN_SCORE = 1
STOP_WORDS = {
    "the", "and", "for", "are", "was", "were", "with", "that", "this", "what", "who", "whom", "whose",
    "when", "where", "why", "how", "did", "does", "doe", "had", "has", "have", "his", "her", "him",
    "she", "they", "them", "their", "there", "you", "your", "about", "from", "into", "any", "anything",
    "tell", "say", "said", "file", "case", "know", "can", "could", "would", "should", "will", "been",
    "not", "but", "all", "out", "one", "our", "its", "which", "than", "then", "also", "just", "please",
    "lord", "lady", "anyone", "someone", "see", "saw", "seen", "get", "got", "very", "much", "many",
}


def words(text):
    found = set()
    for word in re.findall(r"[a-z0-9']+", text.lower()):
        word = word.strip("'")
        if word.endswith("'s"):
            word = word[:-2]
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        if len(word) >= 3 and word not in STOP_WORDS:
            found.add(word)
    return found


def load_passages():
    passages = []
    for path in sorted(FILES.glob("*.md")):
        heading, lines = path.stem, []
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw.startswith("#"):
                if lines:
                    passages.append({"source": path.name, "heading": heading, "text": " ".join(lines)})
                heading, lines = raw.lstrip("#").strip(), []
            elif raw.strip():
                lines.append(raw.strip())
        if lines:
            passages.append({"source": path.name, "heading": heading, "text": " ".join(lines)})
    return passages


PASSAGES = load_passages()


def search(question):
    wanted = words(question)
    scored = []
    for passage in PASSAGES:
        score = len(wanted & words(passage["heading"] + " " + passage["text"]))
        if score >= MIN_SCORE:
            scored.append((score, passage))
    scored.sort(key=lambda pair: -pair[0])
    return [passage for _, passage in scored[:TOP_PASSAGES]]
