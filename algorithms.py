"""
algorithms.py — 自己實作的排序與搜尋（對應講義第 8 章）

Python 內建 sorted() 也能做到，但這裡自己寫一次，報告時可以拿來比較。
"""


def merge_sort(items, key=lambda x: x, reverse=False):
    """
    合併排序 (Merge Sort)，時間複雜度 O(n log n)。
    做法：把清單一直對半切，切到只剩一個元素，再兩兩「合併」成排好的清單。
    這是遞迴（講義第 4 章）的典型例子。
    """
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)

    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        take_left = a >= b if reverse else a <= b
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def binary_search_titles(sorted_titles, prefix):
    """
    在「已排序」的歌名清單中，用二分搜尋找出第一個 >= prefix 的位置，
    再往後收集所有以 prefix 開頭的歌名。
    """
    low, high = 0, len(sorted_titles)
    while low < high:
        mid = (low + high) // 2
        if sorted_titles[mid] < prefix:
            low = mid + 1
        else:
            high = mid
    results = []
    while low < len(sorted_titles) and sorted_titles[low].startswith(prefix):
        results.append(sorted_titles[low])
        low += 1
    return results
