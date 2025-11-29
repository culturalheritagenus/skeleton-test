import re

def normalize_token(token: str) -> str:
    """
    Lowercase and strip punctuation around a single token.
    Keeps letters, digits and underscore (\\w).
    """
    token = token.lower()
    # Remove all non-word characters
    token = re.sub(r"[^\w]+", "", token, flags=re.UNICODE)
    return token

def extract_tokens(text: str):
    """
    Extract normalized tokens from a sentence (for the ground truth).

    - Splits on whitespace.
    - If something is in [brackets], we strip the brackets first.
    - Normalizes by removing punctuation and lowercasing.

    Returns:
        List of normalized tokens.
    """
    raw_tokens = re.findall(r"\S+", text)
    tokens = []
    for tok in raw_tokens:
        if tok.startswith("[") and tok.endswith("]"):
            tok = tok[1:-1]  # strip brackets if any
        norm = normalize_token(tok)
        if norm:
            tokens.append(norm)
    return tokens

def extract_tokens_with_brackets(text: str):
    """
    Extract normalized tokens from a sentence (for the predicted string),
    also tracking which ones were originally bracketed.

    Returns:
        tokens: List of normalized tokens.
        bracket_flags: List[bool], True if token came from [bracketed] form.
    """
    raw_tokens = re.findall(r"\S+", text)
    tokens = []
    bracket_flags = []

    for tok in raw_tokens:
        is_bracketed = tok.startswith("[") and tok.endswith("]")
        inner = tok[1:-1] if is_bracketed else tok
        norm = normalize_token(inner)
        if norm:
            tokens.append(norm)
            bracket_flags.append(is_bracketed)

    return tokens, bracket_flags


def lcs_length(a, b):
    """
    Length of the Longest Common Subsequence between two token sequences a, b.
    """
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        ai = a[i - 1]
        row = dp[i]
        prev_row = dp[i - 1]
        for j in range(1, n + 1):
            if ai == b[j - 1]:
                row[j] = prev_row[j - 1] + 1
            else:
                row[j] = max(prev_row[j], row[j - 1])

    return dp[m][n]


def score(original: str, predicted: str, failsafe: bool = False):
    """
    Compute order-aware word metrics between original and predicted strings.

    - Tokens are words after:
        * lowercasing
        * stripping punctuation
    - Bracketed words in `predicted` (e.g. "[contoh]") are treated specially:

      * failsafe=False (default):
          - Bracketed words are treated like normal words.
            They can match the ground truth in the LCS.

      * failsafe=True:
          - Bracketed words are EXCLUDED from the evaluation.
            We only consider non-bracketed predicted words as candidates
            to match the ground truth.
          - This means bracketed words can never be counted as correct.
            They effectively mark "we gave up here".

    Returns a dict with:
        - correct:    length of LCS (correct words in order)
        - precision:  correct / (# eval predicted tokens)
        - recall:     correct / (# ground-truth tokens)
        - f1:         harmonic mean of precision and recall
        - n_original: # ground-truth tokens
        - n_predicted_all:  # all predicted tokens (normalized)
        - n_predicted_eval: # predicted tokens actually used in eval
        - n_bracketed_predicted: # tokens that were originally bracketed
        - tokens_original, tokens_predicted, tokens_predicted_eval
        - failsafe:   True/False (mode used)
    """
    # Ground truth tokens (no notion of brackets here in practice)
    orig_tokens = extract_tokens(original)

    # Predicted tokens + which were bracketed
    pred_tokens, bracket_flags = extract_tokens_with_brackets(predicted)

    if failsafe:
        # Exclude bracketed tokens from evaluation
        eval_pred_tokens = [
            tok for tok, br in zip(pred_tokens, bracket_flags) if not br
        ]
    else:
        # Use all predicted tokens
        eval_pred_tokens = pred_tokens

    correct = lcs_length(orig_tokens, eval_pred_tokens)

    m = len(orig_tokens)
    n_all = len(pred_tokens)
    n_eval = len(eval_pred_tokens)
    n_bracketed = sum(bracket_flags)

    recall = correct / m if m > 0 else 0.0
    precision = correct / n_eval if n_eval > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0
        else 0.0
    )

    return {
        "correct": correct,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "n_original": m,
        "n_predicted_all": n_all,
        "n_predicted_eval": n_eval,
        "n_bracketed_predicted": n_bracketed,
        "tokens_original": orig_tokens,
        "tokens_predicted": pred_tokens,
        "tokens_predicted_eval": eval_pred_tokens,
        "failsafe": failsafe,
    }

if __name__ == "__main__":
    # Small demo
    original = "ini adalah contoh kalimat dengan 3 kata penting"
    # Imagine a degarbled output with some bracketed (flagged) tokens
    predicted = "ini adalah [contoh] kalimat dengan 3 kata penting [sekali]"

    print("Normal mode:")
    print(score(original, predicted, failsafe=False))

    print("\nFailsafe mode (ignore bracketed tokens for matching):")
    print(score(original, predicted, failsafe=True))
