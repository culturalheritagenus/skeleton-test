# Sequence-Based Word Evaluation Metrics

This project provides a practical metric for evaluating *de-garbled* or *post-corrected* text — especially in workflows where degraded OCR output is progressively improved and where **some words may be flagged as uncertain**.

Traditional OCR evaluation uses **character error rate (CER)** or **word error rate (WER)** based on strict alignment. These metrics overly penalize:

✔ Insertions  
✔ Missing or reordered words  
✔ Deliberately bracketed or flagged errors  
✔ Outputs where words are mostly correct but not perfectly aligned

---

## 🔍 Core Idea

We measure correctness by computing a **Longest Common Subsequence (LCS)** over:

- Full **normalized word tokens**
- **In correct reading order**
- Ignoring **punctuation**, case, and formatting**

This gives four intuitive outputs:

| Metric | Meaning |
|--------|---------|
| Correct | # of matched words in correct order |
| Precision | % of predicted words that are correct |
| Recall | % of ground-truth words recovered |
| F1 | Harmonic mean of precision + recall |

Unlike WER:
- **Insertions don’t hurt recall**
- **Deletions don’t hurt precision**
- **Bracketed tokens can be ignored** (failsafe mode)

---

## 🧠 Failsafe Mode

When a model or human **marks uncertain words in brackets**, e.g.:

## Example usage

See `example.ipynb` for example usage.