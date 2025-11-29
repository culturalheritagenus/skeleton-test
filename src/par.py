import re
from src.consistency import is_number_token, is_consistent

def accuracy(original_line: str,
                                 predicted_line: str,
                                 use_fuzzy: bool = True):
    """
    Count how many full words in `original_line` are correctly recovered,
    in order, in `predicted_line`, allowing insertions in the prediction.

    Returns:
        correct_count (int): length of the best in-order matching sequence.
        recall (float): correct_count / len(original_words) (0 if empty).
    """
    # Tokenize
    original_words = original_line.split()
    predicted_words = re.findall(r'\S+', predicted_line)

    # vowel_set / substitutions
    vowel_set = set('aeiou')
    substitutions = [
        {'f', 'p'},
        {'w', 'u', 'o'},
        {'q', 'k'},
        {'t', 'a'}
    ]

    def words_match(orig: str, pred: str) -> bool:
        # Numbers: require exact match
        if is_number_token(orig) or is_number_token(pred):
            return is_number_token(orig) and is_number_token(pred) and orig == pred

        if not use_fuzzy:
            return orig == pred

        # Fuzzy consonant-skeleton consistency
        return is_consistent(orig, pred, substitutions=substitutions, vowel_set=vowel_set)

    m, n = len(original_words), len(predicted_words)
    # dp[i][j] = LCS length for original_words[:i], predicted_words[:j]
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if words_match(original_words[i - 1], predicted_words[j - 1]):
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    correct_count = dp[m][n]
    precision = correct_count / len(predicted_words) if len(predicted_words) > 0 else 0.0
    recall = correct_count / m if m > 0 else 0.0
    return precision, recall
