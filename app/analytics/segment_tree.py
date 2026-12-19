import math


class SegmentTree:
    def __init__(self, values: list[float]):
        self.n = len(values)
        self.size = 1
        while self.size < max(self.n, 1):
            self.size *= 2

        self.sums = [0.0] * (2 * self.size)
        self.mins = [math.inf] * (2 * self.size)
        self.maxs = [-math.inf] * (2 * self.size)

        for i, value in enumerate(values):
            self.sums[self.size + i] = value
            self.mins[self.size + i] = value
            self.maxs[self.size + i] = value

        for node in range(self.size - 1, 0, -1):
            self._pull(node)

    def _pull(self, node: int) -> None:
        left, right = node * 2, node * 2 + 1
        self.sums[node] = self.sums[left] + self.sums[right]
        self.mins[node] = min(self.mins[left], self.mins[right])
        self.maxs[node] = max(self.maxs[left], self.maxs[right])

    def update(self, index: int, value: float) -> None:
        if not 0 <= index < self.n:
            raise IndexError("Индекс выходит за границы дерева отрезков")

        node = self.size + index
        self.sums[node] = value
        self.mins[node] = value
        self.maxs[node] = value
        node //= 2
        while node >= 1:
            self._pull(node)
            node //= 2

    def query(self, left: int, right: int) -> tuple[float, float, float]:
        left = max(0, left)
        right = min(self.n, right)
        if left >= right or self.n == 0:
            return 0.0, 0.0, 0.0

        left += self.size
        right += self.size
        total = 0.0
        low = math.inf
        high = -math.inf

        while left < right:
            if left % 2 == 1:
                total += self.sums[left]
                low = min(low, self.mins[left])
                high = max(high, self.maxs[left])
                left += 1
            if right % 2 == 1:
                right -= 1
                total += self.sums[right]
                low = min(low, self.mins[right])
                high = max(high, self.maxs[right])
            left //= 2
            right //= 2

        return total, low, high
