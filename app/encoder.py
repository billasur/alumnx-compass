from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .knowledge import cards

root = Path(__file__).resolve().parents[1] / "weights"
tok = Tokenizer.from_file(str(root / "search.json"))
tok.no_padding()
tok.no_truncation()
opts = ort.SessionOptions()
opts.intra_op_num_threads = 2
opts.inter_op_num_threads = 1
model = ort.InferenceSession(
    str(root / "search.onnx"), sess_options=opts, providers=["CPUExecutionProvider"]
)


def count(text):
    return len(tok.encode(text, add_special_tokens=False).ids)


def encode(texts):
    items = [tok.encode(t).ids[:256] for t in texts]
    ids = np.zeros((len(items), max(map(len, items))), dtype=np.int64)
    for i, t in enumerate(items):
        ids[i, : len(t)] = t
    mask = (ids != 0).astype(np.int64)
    output = model.run(
        None,
        dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)),
    )[0]
    pooled = (output * mask[..., None]).sum(1)
    return pooled / np.maximum(
        np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8
    ), int(mask.sum())


keys = list(cards)
anchors = [
    "Thank you, that was very helpful",
    "I am happy with this answer",
    "Perfect, exactly what I wanted",
    "Great job, that solved my problem",
    "These jobs look relevant",
    "This is wrong and useless",
    "I am confused and frustrated",
    "Not helpful, I am disappointed",
    "These roles do not match my skills",
    "You did not answer my question",
]


def index():
    corpus = [cards[k][1] for k in keys] + anchors
    return np.concatenate(
        [encode(corpus[i : i + 12])[0] for i in range(0, len(corpus), 12)]
    )


if __name__ == "__main__":
    np.save(root / "index.npy", index())
else:
    vectors = np.load(root / "index.npy", allow_pickle=False)
    assert len(vectors) == len(keys) + len(anchors)


def infer(question, previous):
    vec, n = encode([question])
    scores = vectors @ vec[0]
    # On the first turn sentiment can reuse the question vector with zero extra tokens.
    cv, cn = encode([previous[-180:] + "\n" + question]) if previous else (vec, 0)
    mood = 0.8 * scores[-10:] + 0.2 * (vectors[-10:] @ cv[0])
    pos, neg = max(mood[:5]), max(mood[5:])
    label = (
        "Neutral"
        if max(pos, neg) < 0.46 or abs(pos - neg) < 0.055
        else ("Happy" if pos > neg else "Not happy")
    )
    return dict(zip(keys, scores)), label, n, cn
