import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass

factories = [
    {"name": "Завод Химки",   "x": 2,  "y": 20, "supply": 100},
    {"name": "Завод Люберцы", "x": 18, "y": 3,  "supply": 150},
    {"name": "Завод Королев", "x": 28, "y": 10, "supply": 120},
    {"name": "Завод Мытищи",  "x": 9,  "y": 15, "supply": 130},
]

cities = [
    {"name": "Подольск",     "x": 16, "y": 17, "demand":  80},
    {"name": "Химки",        "x":  2, "y": 20, "demand":  90},
    {"name": "Королев",      "x": 28, "y": 10, "demand": 110},
    {"name": "Люберцы",      "x": 18, "y":  3, "demand":  75},
    {"name": "Жуковский",    "x": 15, "y":  2, "demand":  95},
]

price_per_unit_distance = 100.0
penalty_shortage = 1000 # Штраф за недопоставку
penalty_excess = 500 # Штраф за перепоставку

n = len(factories)
k = len(cities)

# Матрица расстояний
dist = np.zeros((n, k))
for i, f in enumerate(factories): # Словарь заводов
    for j, c in enumerate(cities): # Словарь городов
        dist[i, j] = np.hypot(f["x"] - c["x"], f["y"] - c["y"]) # Вычисляем расстояния между ними

supplies = np.array([f["supply"] for f in factories]) # Всего товаров произведено
demands  = np.array([c["demand"]  for c in cities]) # Всего товаров требуется

# Функция затрат
def fitness(matrix: np.ndarray) -> float:
    cost = np.sum(matrix * dist) * price_per_unit_distance # Расчет стоимости доставки товаров
    city_sup = matrix.sum(axis=0) # Фактические поставки по городам
    fac_sup  = matrix.sum(axis=1) # Фактические отправки по заводам
    short    = np.maximum(0, demands  - city_sup).sum() #  Расчет недопостовок
    excity   = np.maximum(0, city_sup   - demands).sum() # Расчет перепоставок
    exfac    = np.maximum(0, fac_sup    - supplies).sum()
    penalty  = penalty_shortage * short + penalty_excess * (excity + exfac) # Сумма штрафов
    return cost + penalty

# Функция генерации рандомного решения
def random_matrix() -> np.ndarray:
    m = np.zeros((n, k))
    for i in range(n):
        r = np.random.dirichlet(np.ones(k))
        m[i] = r * supplies[i]
    return m


# Кроссоверы - скрещивание
def crossover_one_point(a, b):
    p = np.random.randint(1, n) # Выбираем рандомную точку для разреза
    return np.vstack([a[:p], b[p:]]), np.vstack([b[:p], a[p:]]) # Обмениваем части

def crossover_two_point(a, b):
    p1, p2 = sorted(np.random.choice(range(1, n), 2, replace=False)) # Выбираем уже 2 точки для разреза
    c1, c2 = a.copy(), b.copy()
    c1[p1:p2, :] = b[p1:p2, :] # Обмениваем средние части между точкам
    c2[p1:p2, :] = a[p1:p2, :]
    return c1, c2

#Равномерное скрещивание
def crossover_uniform(a, b, p=0.5):
    mask = np.random.rand(n, k) < p # Создаем рандомную маску для каждой ячейки
    return np.where(mask, a, b), np.where(mask, b, a) # Выбираем элементы по маске


# Мутации
#Сброса
def mutation_random_reset(m, pm=0.2):
    out = m.copy()
    for i in range(n):
        if np.random.rand() < pm:
            j = np.random.randint(k)  #  Для каждого завода с вероятностью пм выбирается случайный город
            out[i, j] = np.random.uniform(0, supplies[i])
    return out

#Перераспределения
def mutation_redistribution(m, pm=0.2):
    out = m.copy()
    if np.random.rand() < pm:
        i = np.random.randint(n) # Выбираем случайный завод
        r = np.random.dirichlet(np.ones(k)) # ДЛя него генерируем новое распределение товаров по городам
        out[i] = r * supplies[i]
    return out

#Одноточечное
def mutation_one_point(m, pm=0.2):
    out = m.copy()
    if np.random.rand() < pm:
        i, j = np.random.randint(n), np.random.randint(k) # Выбираем рандомную ячейку и добавляем гауссов шум ( добавили немного товара в доставку )
        out[i, j] = max(0, out[i, j] + np.random.normal(0, supplies[i] * 0.1))
    return out


@dataclass
class GAConfig:
    pop_size: int = 50
    generations: int = 300 #  Количество поколений
    elite: int = 3 #  3 лучшие особи из поколения
    crossover_rate: float = 0.9 # Вероятность скрещивания
    mutation_rate: float = 0.2 # Вероятность мутации


# Основная фнукция
def run_ga(cx, mut, cfg):
    pop = [random_matrix() for _ in range(cfg.pop_size)]
    fit = [fitness(ind) for ind in pop] # Оцениваем приспособленность каждого решения
    hist = [] # История лучших значений
    for _ in range(cfg.generations):
        best_idx = int(np.argmin(fit))
        hist.append(fit[best_idx]) # Сохраняем лучший результат поколения
        new = [pop[i].copy() for i in np.argsort(fit)[:cfg.elite]] # Переносим лучшие решения без изменений
        while len(new) < cfg.pop_size: # Заполняем популяцию потомками
            i1, i2 = np.random.randint(0, cfg.pop_size, size=2) # Выбираем 2 родителей
            p1, p2 = pop[i1], pop[i2]
            if np.random.rand() < cfg.crossover_rate: # Скрещиваем
                c1, c2 = cx(p1, p2)
            else:
                c1, c2 = p1.copy(), p2.copy()
            new.append(mut(c1, cfg.mutation_rate)) # Мутируем потомков
            if len(new) < cfg.pop_size:
                new.append(mut(c2, cfg.mutation_rate))
        pop = new # Заменяем популяцию новым поколением
        fit = [fitness(ind) for ind in pop]
    idx = int(np.argmin(fit))
    return pop[idx], fit[idx], hist # Возвращаем лучшее решение, приспособленость

if __name__ == "__main__":
    cfg = GAConfig()

    crossovers = {
        "Одноточечный": crossover_one_point,
        "Двуточечный":  crossover_two_point,
        "Равномерный":  crossover_uniform,
    }
    mutations = {
        "Сброс":            mutation_random_reset,
        "Перераспределение": mutation_redistribution,
        "Одноточечная":     mutation_one_point,
    }

    histories_cx = {}
    histories_mut = {}

    print("СРАВНЕНИЕ СПОСОБОВ СКРЕЩИВАНИЯ ПРИ (фиксированная мутация = Сброс)")
    for name, cx in crossovers.items():
        _, best_fit, hist = run_ga(cx, mutation_random_reset, cfg)
        histories_cx[name] = hist
        print(f"{name}: {best_fit:.2f}")

    print("\nСРАВНЕНИЕ СПОСОБОВ МУТАЦИЙ ПРИ (фиксированный кроссовер = Двуточечный)")
    for name, mut in mutations.items():
        _, best_fit, hist = run_ga(crossover_two_point, mut, cfg)
        histories_mut[name] = hist
        print(f"{name}: {best_fit:.2f}")

    plt.figure(figsize=(14, 6))
    plt.subplot(1, 2, 1)
    for name, hist in histories_cx.items():
        plt.plot(hist, label=name)
    plt.title("Скрещивания")
    plt.xlabel("Поколение")
    plt.ylabel("Затраты")
    plt.legend()
    plt.grid(True)

    plt.subplot(1, 2, 2)
    for name, hist in histories_mut.items():
        plt.plot(hist, label=name)
    plt.title("Мутации")
    plt.xlabel("Поколение")
    plt.ylabel("Затраты")
    plt.legend()
    plt.grid(True)

    plt.tight_layout()
    plt.show()
