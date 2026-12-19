from datasketch import MinHash, MinHashLSH as DatasketchLSH


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


class MinHashLSH:
    def __init__(self, num_hashes: int = 64, threshold: float = 0.2):
        self.num_hashes = num_hashes
        self.model = DatasketchLSH(threshold=threshold, num_perm=num_hashes)

    def signature(self, tokens: set[str]) -> MinHash:
        minhash = MinHash(num_perm=self.num_hashes)
        for token in tokens:
            minhash.update(token.encode("utf-8"))
        return minhash

    @staticmethod
    def estimate_jaccard(sig_a: MinHash, sig_b: MinHash) -> float:
        return float(sig_a.jaccard(sig_b))

    def fit(self, signatures: dict[str, MinHash]) -> None:
        for name, sig in signatures.items():
            self.model.insert(name, sig)

    def candidates(self, signatures: dict[str, MinHash], target: str) -> set[str]:
        return set(self.model.query(signatures[target])) - {target}
