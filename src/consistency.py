import re
import difflib
import json

with open('stems.json', 'r') as file:
    stems_set = json.load(file)
    print("Stems loaded")

def is_number_token(token: str) -> bool:
    """
    Treat as number-like if it contains digits and no letters.
    E.g. '2', '12.', '(3)', '5-6' are all kept as numbers.
    """
    if re.search(r'[A-Za-z]', token):
        return False
    return bool(re.search(r'\d', token))

def generate_variants(orig_skeleton):
    # Generate one or two variants:
    # - with the original skeleton
    # - with leading 'a' removed (if present)
    variants = [orig_skeleton]
    if orig_skeleton.startswith('a'):
        variants.append(orig_skeleton[1:])
    return variants

def has_consonant_cluster(word, vowel_set, min_cluster_len=3):
    # Regex to find sequences of 3+ non-vowel letters
    pattern = f"[^{''.join(vowel_set)}]{{{min_cluster_len},}}"
    return re.search(pattern, word.lower()) is not None

def is_consistent(original, predicted, substitutions=None, vowel_set=None):
    if substitutions is None:
        substitutions = [
            {'f', 'p'},
            {'w', 'u', 'o'},
            {'q', 'k'},
            {'t','a'}
        ]
    if vowel_set is None:
        vowel_set = set('aeiou')

    orig_skeleton = consonant_skeleton(original, vowel_set, substitutions)
    pred_skeleton = consonant_skeleton(predicted, vowel_set, substitutions)

    # Accept if any variant of the original consonant skeleton is a subsequence of predicted
    for variant in generate_variants(orig_skeleton):
        i = 0
        for c in pred_skeleton:
            if i < len(variant) and c == variant[i]:
                i += 1
        if i == len(variant):
            return True
    return False

def consonant_skeleton(word, vowel_set, substitutions):
    skeleton = []
    for c in word.lower():
        if c not in vowel_set:
            skeleton.append(normalize_consonant(c, substitutions))
    return ''.join(skeleton)

def normalize_consonant(c, substitutions):
    for group in substitutions:
        if c in group:
            return next(iter(group))  # use any element as canonical
    return c

def restore_consistency(original_line, predicted_line):
    original_words = original_line.split()
    predicted_words = re.findall(r'\S+', predicted_line)
    output_words = []

    vowel_set = set('aeiou')
    substitutions = [
        {'f', 'p'},
        {'w', 'u', 'o'},
        {'q', 'k'},
        {'t', 'a'}
    ]

    # Align sequences of words, so insertions like "berlian"
    # don't throw off the rest of the sentence.
    sm = difflib.SequenceMatcher(a=original_words, b=predicted_words)

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        orig_block = original_words[i1:i2]
        pred_block = predicted_words[j1:j2]

        if tag == 'equal':
            # Tokens identical: just keep them (no brackets)
            for orig in orig_block:
                output_words.append(orig)

        elif tag == 'replace':
            # Pair words inside the blocks up to the minimum length
            n = min(len(orig_block), len(pred_block))
            for k in range(n):
                orig = orig_block[k]
                pred = pred_block[k]

                # Always keep numbers exactly as in the original
                if is_number_token(orig):
                    output_words.append(orig)
                    continue

                if (
                    not is_consistent(orig, pred, substitutions, vowel_set)
                    or has_consonant_cluster(pred, vowel_set)
                ):
                    output_words.append(f"[{orig}]")
                else:
                    output_words.append(pred)

            # Extra original words (no corresponding prediction) → bracket
            if len(orig_block) > n:
                for orig in orig_block[n:]:
                    if is_number_token(orig):
                        output_words.append(orig)
                    else:
                        output_words.append(f"[{orig}]")

            # Extra predicted words (pure insertions inside this block) → ignore
            # (matches your example where 'berlian' disappears)

        elif tag == 'delete':
            # Words only in original → bracket (unless number)
            for orig in orig_block:
                if is_number_token(orig):
                    output_words.append(orig)
                else:
                    output_words.append(f"[{orig}]")

        elif tag == 'insert':
            # Words only in predicted → you can choose to keep or drop them.
            # Here I keep them, but you can comment this out if you prefer.
            for pred in pred_block:
                output_words.append(pred)

    return ' '.join(output_words)

def stem_word(word):
    """
    Simple Malay stemmer that removes common prefixes and suffixes.
    Returns the stem of the word.
    """
    word = word.lower().strip()
    original_word = word
    
    # Define patterns in order of complexity (most specific first)
    patterns = [
        # Prefix-suffix combinations (most specific first)
        r'^memper(.+)kan$',  # memper-X-kan -> X
        r'^diper(.+)kan$',   # diper-X-kan -> X  
        r'^diper(.+)i$',     # diper-X-i -> X
        r'^di(.+)kan$',      # di-X-kan -> X
        r'^di(.+)i$',        # di-X-i -> X
        
        # Prefixes only
        r'^diper(.+)$',      # diper-X -> X
        r'^memper(.+)$',     # memper-X -> X
        r'^ber(.+)$',        # ber-X -> X
        r'^ter(.+)$',        # ter-X -> X
        r'^per(.+)$',        # per-X -> X
        r'^di(.+)$',         # di-X -> X
        
        # Suffixes only
        r'^(.+)nya$',        # X-nya -> X
        r'^(.+)kan$',        # X-kan -> X
        r'^(.+)an$',
        r'^(.+)lah$',
        r'^(.+)kah$',         # X-an -> X
    ]
    
    # Try each pattern until one matches
    for pattern in patterns:
        match = re.match(pattern, word)
        if match:
            stem = match.group(1)
            # Ensure the stem is not empty and has reasonable length
            if len(stem) >= 2:
                return stem
    
    # If no pattern matches, return the original word
    return original_word

def check_words(sentence):
    """
    Process a sentence, stemming words and adding brackets to unknown stems
    """
    # Split sentence into words while preserving spaces
    words = sentence.split()
    result = []
    
    for word in words:
        # Check if word is already in brackets
        if word.startswith('[') and word.endswith(']'):
            result.append(word)
        else:
            # Stem the word
            stemmed = stem_word(word)
            
            # Check if stemmed word is in stems.json
            if stemmed not in stems_set:
                result.append(f'[{word}]')
            else:
                result.append(word)
    
    return ' '.join(result)
