"""Завдання 1. Оптимізація доступу до даних за допомогою LRU-кешу.

Скрипт демонструє, як LRU-кеш пришвидшує багаторазові «гарячі» запити
на підрахунок суми елементів великого масиву. Послідовність із Q запитів
типів Range(L, R) та Update(index, value) виконується двічі — без кешу
та з кешем — після чого порівнюється час виконання.
"""

import random
import time
from collections import OrderedDict
from typing import List, Tuple

# Розмір масиву та кількість запитів згідно з технічними умовами.
N = 100_000
Q = 50_000

# Ємність LRU-кешу.
K = 1000

Query = Tuple


class LRUCache:
    """LRU-кеш фіксованої ємності на базі OrderedDict.

    `get()` повертає -1, якщо ключа немає (cache-miss). `put()` додає
    значення, а коли ємність перевищено — витісняє елемент, який не
    використовувався найдовше.
    """

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache: "OrderedDict[Tuple[int, int], int]" = OrderedDict()

    def get(self, key: Tuple[int, int]) -> int:
        """Повертає значення за ключем або -1, якщо його немає в кеші."""
        if key not in self.cache:
            return -1
        # Звертання робить ключ «свіжим» — переносимо в кінець черги.
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key: Tuple[int, int], value: int) -> None:
        """Зберігає значення за ключем, витісняючи найдавніший за потреби."""
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            # Витісняємо найдавніше використаний елемент (початок черги).
            self.cache.popitem(last=False)


# Глобальний екземпляр кешу, який використовують функції *_with_cache.
cache = LRUCache(K)


# --- Функції без кешування -------------------------------------------------


def range_sum_no_cache(array: List[int], left: int, right: int) -> int:
    """Повертає суму елементів array[left : right + 1] без кешування."""
    return sum(array[left:right + 1])


def update_no_cache(array: List[int], index: int, value: int) -> None:
    """Оновлює елемент масиву без кешування."""
    array[index] = value


# --- Функції з кешуванням --------------------------------------------------


def range_sum_with_cache(array: List[int], left: int, right: int) -> int:
    """Повертає суму array[left : right + 1], використовуючи LRU-кеш.

    Якщо ключ (left, right) відсутній у кеші (`get` повертає -1), сума
    обчислюється, зберігається методом `put` і повертається.
    """
    key = (left, right)
    cached = cache.get(key)
    if cached != -1:
        return cached

    result = sum(array[left:right + 1])
    cache.put(key, result)
    return result


def update_with_cache(array: List[int], index: int, value: int) -> None:
    """Оновлює елемент масиву та інвалідує застарілі діапазони в кеші.

    Видаляються всі діапазони (L, R), що містять змінений index. Інвалідація
    виконується лінійним проходом по ключах кешу — іншої модифікації класу
    не потрібно.
    """
    array[index] = value
    keys_to_remove = [
        key for key in cache.cache if key[0] <= index <= key[1]
    ]
    for key in keys_to_remove:
        del cache.cache[key]


# --- Генерація запитів для тестування --------------------------------------


def make_queries(
    n: int,
    q: int,
    hot_pool: int = 30,
    p_hot: float = 0.95,
    p_update: float = 0.03,
) -> List[Query]:
    """Створює список із q запитів до масиву з n елементів.

    Близько 3 % запитів — оновлення окремих елементів, решта — підрахунок
    суми. Для 95 % Range-запитів обирається один із hot_pool заздалегідь
    визначених «гарячих» діапазонів, тож вони багаторазово повторюються.
    """
    hot = [
        (random.randint(0, n // 2), random.randint(n // 2, n - 1))
        for _ in range(hot_pool)
    ]
    queries: List[Query] = []
    for _ in range(q):
        if random.random() < p_update:          # ~3 % запитів — Update
            idx = random.randint(0, n - 1)
            val = random.randint(1, 100)
            queries.append(("Update", idx, val))
        else:                                    # ~97 % — Range
            if random.random() < p_hot:          # 95 % — «гарячі» діапазони
                left, right = random.choice(hot)
            else:                                # 5 % — випадкові діапазони
                left = random.randint(0, n - 1)
                right = random.randint(left, n - 1)
            queries.append(("Range", left, right))
    return queries


# --- Запуск та вимірювання -------------------------------------------------


def run_no_cache(array: List[int], queries: List[Query]) -> float:
    """Виконує всі запити без кешу й повертає витрачений час у секундах."""
    start = time.perf_counter()
    for query in queries:
        if query[0] == "Range":
            _, left, right = query
            range_sum_no_cache(array, left, right)
        else:
            _, index, value = query
            update_no_cache(array, index, value)
    return time.perf_counter() - start


def run_with_cache(array: List[int], queries: List[Query]) -> float:
    """Виконує всі запити з LRU-кешем і повертає витрачений час у секундах."""
    cache.cache.clear()
    start = time.perf_counter()
    for query in queries:
        if query[0] == "Range":
            _, left, right = query
            range_sum_with_cache(array, left, right)
        else:
            _, index, value = query
            update_with_cache(array, index, value)
    return time.perf_counter() - start


def main() -> None:
    array = [random.randint(1, 100) for _ in range(N)]
    queries = make_queries(N, Q)

    # Кожен прохід працює з власною копією масиву, щоб оновлення одного
    # не впливали на інший.
    time_no_cache = run_no_cache(array.copy(), queries)
    time_with_cache = run_with_cache(array.copy(), queries)

    speedup = time_no_cache / time_with_cache if time_with_cache else float("inf")

    print(f"Без кешу : {time_no_cache:6.2f} c")
    print(f"LRU-кеш  : {time_with_cache:6.2f} c  (прискорення ×{speedup:.1f})")


if __name__ == "__main__":
    main()
