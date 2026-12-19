"""
data_structures.py — 自己實作的資料結構

    MinHeap   最小堆積：用來從上千個成績中挑出最好的 30 個（B30）
    top_k     用 MinHeap 取前 k 名，時間 O(n log k)，比整個排序 O(n log n) 快
    Trie      字典樹：用歌名開頭找歌，時間只跟「輸入的字數」有關，跟歌曲總數無關
              （實測在我們 1,700 首歌的規模下，二分搜尋反而比較快，所以程式裡用二分搜尋，
               字典樹留在效能分析裡比較，見 benchmark.py）
"""


class MinHeap:
    """
    最小堆積（Min-Heap），用 Python list 存一棵「完全二元樹」。
    位置 i 的節點：父節點在 (i-1)//2，左子節點在 2i+1，右子節點在 2i+2。
    規則：每個父節點都 <= 它的子節點，所以最小的永遠在 heap[0]。

        push   放一個新元素進去          O(log n)
        pop    拿出最小的元素             O(log n)
        peek   看最小的元素但不拿出來     O(1)
    """

    def __init__(self):
        self.heap = []

    def __len__(self):
        return len(self.heap)

    def peek(self):
        return self.heap[0]

    def push(self, item):
        self.heap.append(item)
        self._sift_up(len(self.heap) - 1)

    def pop(self):
        heap = self.heap
        last = heap.pop()
        if not heap:
            return last
        smallest = heap[0]
        heap[0] = last
        self._sift_down(0)
        return smallest

    def replace(self, item):
        """拿出最小的，同時放入 item（比 pop 再 push 少做一次調整）。"""
        smallest = self.heap[0]
        self.heap[0] = item
        self._sift_down(0)
        return smallest

    def _sift_up(self, i):
        """新元素從底部往上浮，直到父節點比它小。"""
        heap = self.heap
        while i > 0:
            parent = (i - 1) // 2
            if heap[i] < heap[parent]:
                heap[i], heap[parent] = heap[parent], heap[i]
                i = parent
            else:
                break

    def _sift_down(self, i):
        """頂端元素往下沉，每次和比較小的子節點交換。"""
        heap = self.heap
        n = len(heap)
        while True:
            left, right = 2 * i + 1, 2 * i + 2
            smallest = i
            if left < n and heap[left] < heap[smallest]:
                smallest = left
            if right < n and heap[right] < heap[smallest]:
                smallest = right
            if smallest == i:
                break
            heap[i], heap[smallest] = heap[smallest], heap[i]
            i = smallest


def top_k(items, k, key=lambda x: x):
    """
    取出 key 最大的 k 個元素，由大到小回傳。

    做法：維持一個「最多 k 個元素」的最小堆積，堆頂是目前第 k 名（門檻）。
    每來一個新元素，只要它比門檻大，就把門檻踢掉換它進來。
        時間 O(n log k)：n 個元素，每次調整堆積最多 log k 步
        空間 O(k)：只存 k 個元素
    k = 30、n = 1,000 時，log k ≈ 5，log n ≈ 10，比整個排序少一半左右的比較。

    分數相同時，先出現的元素優先保留（和穩定排序的結果一樣）。
    """
    if k <= 0:
        return []
    heap = MinHeap()
    for seq, item in enumerate(items):
        # (key, -seq)：key 一樣時，越晚出現的越「小」，會先被踢掉
        entry = (key(item), -seq, item)
        if len(heap) < k:
            heap.push(entry)
        elif entry[:2] > heap.peek()[:2]:
            heap.replace(entry)
    result = []
    while heap:
        result.append(heap.pop()[2])
    result.reverse()  # pop 出來是由小到大，反轉成由大到小
    return result


class TrieNode:
    __slots__ = ("children", "values")

    def __init__(self):
        self.children = {}  # 下一個字 → 子節點
        self.values = []    # 在這個節點結束的字串所對應的資料


class Trie:
    """
    字典樹（Trie / 前綴樹）：每個節點代表一個字，從根往下走的路徑就是字串。
    所有以 "glo" 開頭的歌名，都在 g → l → o 這個節點的底下。

        insert(word, value)   放入一個字串       O(m)，m 是字串長度
        starts_with(prefix)   找所有以 prefix 開頭的資料
                              O(m + r)，r 是找到的數量，跟歌曲總數 n 無關
    """

    def __init__(self):
        self.root = TrieNode()
        self.node_count = 1

    def insert(self, word: str, value):
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
                self.node_count += 1
            node = node.children[ch]
        node.values.append(value)

    def _find_node(self, prefix: str):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def starts_with(self, prefix: str, limit: int | None = None) -> list:
        """用深度優先搜尋（DFS，用堆疊實作）收集 prefix 底下所有的資料。"""
        node = self._find_node(prefix)
        if node is None:
            return []
        results = []
        stack = [node]  # 堆疊（講義第 5 章）
        while stack:
            current = stack.pop()
            results.extend(current.values)
            if limit is not None and len(results) >= limit:
                return results[:limit]
            stack.extend(current.children.values())
        return results

    def contains(self, word: str) -> bool:
        node = self._find_node(word)
        return node is not None and bool(node.values)
