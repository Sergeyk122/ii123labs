import numpy as np
import matplotlib.pyplot as plt


#Триангулярная функция
def calculate_triangular_degree(value, lower_bound, peak, upper_bound):

    if value <= lower_bound or value >= upper_bound:
        return 0.0
    elif lower_bound <= value <= peak:
        #Восходящий участок
        return (value - lower_bound) / (peak - lower_bound)
    elif peak < value <= upper_bound:
        #Нисходящий участок
        return (upper_bound - value) / (upper_bound - peak)
    else:
        return 0.0


#Вычисление дополнения НЕ оптимальная масса
def inverse_membership(degree):
    return 1.0 - degree

#Значения триангулярной функции
LOWER_LIMIT = 16.0  #нижний порог 
PEAK_POINT = 21.5   #оптимальное значение 
UPPER_LIMIT = 27.0  #верхний порог 


def execute_fuzzy_analysis():
    print("Анализ нечеткого множества: Дополнение (ИМТ)")
    print(f"Множество 'Оптимальная масса': границы [{LOWER_LIMIT}, {PEAK_POINT}, {UPPER_LIMIT}]\n")

    try:
        user_input = input("Укажите значения ИМТ (разделитель - запятая): ")
        bmi_values = [float(item.strip()) for item in user_input.split(',')]
    except ValueError:
        print("Некорректный формат данных. Используйте числа, разделенные запятыми.")
        return

    print("\n" + "="*85)
    print(f"{'ИМТ':^15} | {'μ_A(x)':^18} | {'μ_¬A(x)':^18} | {'Нотация':^28}")
    print("="*85)

    for bmi_val in bmi_values:
        degree_normal = calculate_triangular_degree(bmi_val, LOWER_LIMIT, PEAK_POINT, UPPER_LIMIT)
        degree_inverse = inverse_membership(degree_normal)

        notation_a = f"μ_A({bmi_val})={degree_normal:.2f}"
        notation_not_a = f"μ_¬A({bmi_val})={degree_inverse:.2f}"

        print(f"{bmi_val:^15.2f} | {degree_normal:^18.4f} | {degree_inverse:^18.4f} | {notation_a} / {notation_not_a}")

    print("="*85)

    print("\n Обозначения:")
    print("   • μ_A(x)  - степень принадлежности к множеству A (зеленый круг ●)")
    print("   • μ_¬A(x) - степень принадлежности к дополнению ¬A (красный квадрат ■)")
    print("   • μ_A(x) + μ_¬A(x) = 1\n")

    x_axis = np.linspace(5, 40, 500)
    #Вычисляем степень принадлежности к Оптимальной массе
    degrees_normal = [calculate_triangular_degree(x, LOWER_LIMIT, PEAK_POINT, UPPER_LIMIT) for x in x_axis]
    #Вычисляем степень принадлежности к Неоптимальной массе - дополнению
    degrees_inverse = [inverse_membership(d) for d in degrees_normal]

    fig, ax = plt.subplots(figsize=(12, 7))

    ax.plot(x_axis, degrees_normal, label='Множество A: Оптимальная масса ($\mu_A(x)$)',
            color='dodgerblue', linewidth=2)
    ax.plot(x_axis, degrees_inverse, label='Дополнение ¬A: ($\mu_{\overline{A}}(x)$)',
            color='crimson', linewidth=2, linestyle='--')

    for bmi_val in bmi_values:
        deg_n = calculate_triangular_degree(bmi_val, LOWER_LIMIT, PEAK_POINT, UPPER_LIMIT)
        deg_i = inverse_membership(deg_n)
        ax.scatter(bmi_val, deg_n, color='green', s=100, zorder=5, marker='o', edgecolors='black', label='● $μ_A(x)$' if bmi_val == bmi_values[0] else "")
        ax.scatter(bmi_val, deg_i, color='orangered', s=100, zorder=5, marker='s', edgecolors='black', label='■ $μ_{\overline{A}}(x)$' if bmi_val == bmi_values[0] else "")

    ax.set_title('Дополнение нечеткого множества "Оптимальная масса тела"', fontsize=14, weight='bold')
    ax.set_xlabel('Индекс массы тела (ИМТ)', fontsize=12)
    ax.set_ylabel('Степень принадлежности', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='best', fontsize=10)
    ax.set_ylim(-0.05, 1.15)

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    execute_fuzzy_analysis()
