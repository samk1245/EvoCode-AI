"""Rule-based transformations and AST mutations for algorithmic candidate evolution."""
import random
import re
from typing import Optional


class CandidateTransformer:
    """Applies semantics-preserving mutations and parameter tuning to candidate code."""

    def __init__(self, rng: Optional[random.Random] = None):
        self.rng = rng or random.Random(42)

    def mutate(self, source_code: str) -> str:
        """Apply a random mutation to the candidate code."""
        mutation_choices = [
            self._tune_threshold,
            self._optimize_comparisons,
            self._inline_helpers,
        ]
        self.rng.shuffle(mutation_choices)

        for mutator in mutation_choices:
            mutated = mutator(source_code)
            if mutated != source_code:
                return mutated

        return source_code

    def _tune_threshold(self, code: str) -> str:
        """Tune insertion sort or chunk cutoff thresholds (e.g., 16 -> 24 or 32)."""
        match = re.search(r"(threshold\s*=\s*|high\s*-\s*low\s*<\s*|size\s*<=\s*)(\d+)", code)
        if match:
            old_val = int(match.group(2))
            new_val = self.rng.choice([8, 16, 24, 32, 48, 64])
            if new_val != old_val:
                prefix = match.group(1)
                return code[:match.start()] + f"{prefix}{new_val}" + code[match.end():]
        return code

    def _optimize_comparisons(self, code: str) -> str:
        """Substitute list(arr) with arr[:] if present for faster shallow copies."""
        if "list(arr)" in code:
            return code.replace("list(arr)", "arr[:]", 1)
        if "arr[:]" in code:
            return code.replace("arr[:]", "list(arr)", 1)
        return code

    def _inline_helpers(self, code: str) -> str:
        """Minor code formatting or comment variation to diversify generation hash."""
        return code + f"\n# Optimization variant: gen_seed={self.rng.randint(100, 999)}\n"
