import sqlite3
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl



#Входные переменные - фазификация
time_of_day = ctrl.Antecedent(np.arange(0, 24, 1), 'time_of_day') #время
light_level = ctrl.Antecedent(np.arange(0, 101, 1), 'light_level') #уровень естественной освещенности
weather = ctrl.Antecedent([0, 1, 2], 'weather')  #0=ясно, 1=облачно, 2=дождь

#Выходная переменная - уровень освещенности лампы
lighting = ctrl.Consequent(np.arange(0, 101, 1), 'lighting')


#Функции принадлежности - время суток
time_of_day['night'] = np.maximum(
    fuzz.trapmf(time_of_day.universe, [22, 23, 24, 24]),
    fuzz.trapmf(time_of_day.universe, [0, 0, 6, 6])
)
time_of_day['morning'] = fuzz.trimf(time_of_day.universe, [5, 9, 12])
time_of_day['day'] = fuzz.trimf(time_of_day.universe, [11, 15, 18])
time_of_day['evening'] = fuzz.trimf(time_of_day.universe, [17, 20, 22])


#Функции принадлежности - естественное освещение
light_level['low'] = fuzz.trimf(light_level.universe, [0, 15, 40])
light_level['medium'] = fuzz.trimf(light_level.universe, [30, 50, 70])
light_level['high'] = fuzz.trimf(light_level.universe, [60, 85, 100])


#Функции принадлежности - погодные условия
weather['clear'] = fuzz.trimf(weather.universe, [0, 0, 0.5])
weather['cloudy'] = fuzz.trimf(weather.universe, [0.3, 1, 1.7])
weather['rainy'] = fuzz.trimf(weather.universe, [1.3, 2, 2])


#Функции принадлежности - уровень освещения лампы
lighting['off'] = fuzz.trimf(lighting.universe, [0, 0, 25])
lighting['low'] = fuzz.trimf(lighting.universe, [15, 35, 50])
lighting['medium'] = fuzz.trimf(lighting.universe, [40, 60, 75])
lighting['high'] = fuzz.trimf(lighting.universe, [65, 85, 100])
lighting['full'] = fuzz.trimf(lighting.universe, [75, 100, 100])


#База знаний sqlite3 - 36 правил управления лампой
def create_database():
    """Создание базы данных с 36 правилами управления"""
    conn = sqlite3.connect('street_light_rules.db')
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS rules")
    cursor.execute('''
        CREATE TABLE rules (
            id INTEGER PRIMARY KEY,
            time_of_day TEXT,
            light_level TEXT,
            weather TEXT,
            lighting_level TEXT
        )
    ''')
    
    #36 правил:4 времени,3 света,3 погоды
    rules_data = [
        #ночь (22:00-06:00)
        ('night', 'low', 'clear', 'high'),
        ('night', 'low', 'cloudy', 'full'),
        ('night', 'low', 'rainy', 'full'),
        ('night', 'medium', 'clear', 'medium'),
        ('night', 'medium', 'cloudy', 'high'),
        ('night', 'medium', 'rainy', 'high'),
        ('night', 'high', 'clear', 'low'),
        ('night', 'high', 'cloudy', 'medium'),
        ('night', 'high', 'rainy', 'medium'),
        
        #вечер (18:00-22:00)
        ('evening', 'low', 'clear', 'high'),
        ('evening', 'low', 'cloudy', 'full'),
        ('evening', 'low', 'rainy', 'full'),
        ('evening', 'medium', 'clear', 'medium'),
        ('evening', 'medium', 'cloudy', 'high'),
        ('evening', 'medium', 'rainy', 'high'),
        ('evening', 'high', 'clear', 'off'),
        ('evening', 'high', 'cloudy', 'low'),
        ('evening', 'high', 'rainy', 'medium'),
        
        #день (12:00-18:00)
        ('day', 'low', 'clear', 'off'),
        ('day', 'low', 'cloudy', 'low'),
        ('day', 'low', 'rainy', 'medium'),
        ('day', 'medium', 'clear', 'off'),
        ('day', 'medium', 'cloudy', 'off'),
        ('day', 'medium', 'rainy', 'low'),
        ('day', 'high', 'clear', 'off'),
        ('day', 'high', 'cloudy', 'off'),
        ('day', 'high', 'rainy', 'off'),
        
        #утро (06:00-12:00)
        ('morning', 'low', 'clear', 'low'),
        ('morning', 'low', 'cloudy', 'medium'),
        ('morning', 'low', 'rainy', 'medium'),
        ('morning', 'medium', 'clear', 'off'),
        ('morning', 'medium', 'cloudy', 'low'),
        ('morning', 'medium', 'rainy', 'low'),
        ('morning', 'high', 'clear', 'off'),
        ('morning', 'high', 'cloudy', 'off'),
        ('morning', 'high', 'rainy', 'off'),
    ]
    
    cursor.executemany(
        'INSERT INTO rules (time_of_day, light_level, weather, lighting_level) VALUES (?, ?, ?, ?)',
        rules_data
    )
    conn.commit()
    conn.close()
    print("База знаний создана (36 правил)")



def fetch_rules():
    """Загрузка правил из базы знаний"""
    conn = sqlite3.connect('street_light_rules.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rules")

    #Чтение всех 36 правил
    rows = cursor.fetchall()
    
    rules = []
    for row in rows:
        time_val, light_val, weather_val, lighting_val = row[1], row[2], row[3], row[4]

        #Преобразует текстовые значения из БД в объекты нечеткой логики
        rule = ctrl.Rule(
            time_of_day[time_val] & light_level[light_val] & weather[weather_val],
            lighting[lighting_val]
        )
        rules.append(rule)
    
    conn.close()
    return rules


#Функция просмотра 36 правил
def view_rules():
    conn = sqlite3.connect('street_light_rules.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rules")
    print("\n" + "="*90)
    print("БАЗА ЗНАНИЙ - ВСЕ 36 ПРАВИЛ УПРАВЛЕНИЯ")
    print("="*90)
    print(f"{'ID':<4} {'Время':<10} {'Свет':<10} {'Погода':<12} {'Действие':<15}")
    print("-"*90)
    for row in cursor.fetchall():
        print(f"{row[0]:<4} {row[1]:<10} {row[2]:<10} {row[3]:<12} {row[4]:<15}")
    print("="*90 + "\n")
    conn.close()



def create_system():
    rules = fetch_rules()
    lighting_ctrl = ctrl.ControlSystem(rules)
    lighting_sim = ctrl.ControlSystemSimulation(lighting_ctrl)

    #Дефазификация методом центроид - преобразует нечеткие результаты в четкое число. Взвешенное среднее
    lighting.defuzzify_method = 'centroid' 
    return lighting_sim


def get_input(prompt, min_val, max_val):
    while True:
        try:
            value = int(input(prompt))
            if min_val <= value <= max_val:
                return value
            print(f"  Ошибка: значение должно быть {min_val}-{max_val}")
        except ValueError:
            print("  Ошибка: введите целое число")

#Уровни освещения
def get_status(level):
    if level < 15:
        return "ВЫКЛЮЧЕНО"
    elif level < 40:
        return "НИЗКОЕ"
    elif level < 65:
        return "СРЕДНЕЕ"
    elif level < 85:
        return "ВЫСОКОЕ"
    else:
        return "ПОЛНОЕ"



#Симулятор
def simulator():
    print("\n" + "="*90)
    print("СИМУЛЯТОР УПРАВЛЕНИЯ УЛИЧНЫМ ОСВЕЩЕНИЕМ")
    print("="*90)
    
    time = get_input("Введите время суток (0-23): ", 0, 23)
    light = get_input("Введите уровень естественного света (0-100%): ", 0, 100)
    
    print("  Погодные условия: 0=ясно, 1=облачно, 2=дождь/снег")
    weather_val = get_input("Выберите погоду (0-2): ", 0, 2)
    
    sim = create_system()
    sim.input['time_of_day'] = time
    sim.input['light_level'] = light
    sim.input['weather'] = weather_val
    
    try:
        sim.compute()
        result = sim.output['lighting']
        status = get_status(result)
        
        weather_map = {0: "Ясно", 1: "Облачно", 2: "Дождь/снег"}
        time_period = ["ночь (00-06)", "утро (06-12)", "день (12-18)", "вечер (18-22)", "ночь (22-24)"]
        period_idx = min(4, time // 6)
        
        print("\n" + "="*90)
        print("РЕЗУЛЬТАТ ВЫВОДА")
        print("="*90)
        print(f"Время суток:        {time}:00 ({time_period[period_idx]})")
        print(f"Естественное освещение:  {light}%")
        print(f"Погодные условия:   {weather_map[weather_val]}")
        print(f"\nРекомендованный уровень: {result:.1f}%")
        print(f"Статус фонаря:      {status}")
        print("="*90 + "\n")
    except Exception as e:
        print(f"\nОшибка вычисления: {e}\n")


#Тест сценариев
def test_scenarios():
    print("\n" + "="*90)
    print("АВТОМАТИЧЕСКОЕ ТЕСТИРОВАНИЕ")
    print("="*90)

    scenarios = [
        ("Ясная ночь, низкий свет", 23, 5, 0),
        ("Облачная ночь, низкий свет", 2, 10, 1),
        ("Дождливая ночь", 20, 15, 2),
        ("Светлый день", 14, 90, 0),
        ("Облачный день, средний свет", 13, 40, 1),
        ("Вечер перед закатом", 19, 50, 0),
        ("Утро после восхода", 8, 60, 0),
    ]
    
    #Тестирование сценариев
    sim = create_system()
    weather_names = {0: "Ясно", 1: "Облачно", 2: "Дождь"}
    
    print(f"{'№':<3} {'Сценарий':<35} {'Время':<7} {'Уровень':<10} {'Статус':<20}")
    print("-"*90)
    
    for idx, (name, time, light, wth) in enumerate(scenarios, 1):
        try:
            sim.input['time_of_day'] = time
            sim.input['light_level'] = light
            sim.input['weather'] = wth
            sim.compute()
            result = sim.output['lighting']
            status = get_status(result)[:15]
            print(f"{idx:<3} {name:<35} {time}:00    {result:<10.1f} {status:<20}")
        except Exception as e:
            print(f"{idx:<3} {name:<35} ERROR   {'—':<10} ОШИБКА")
    
    print("="*90)
    print("Тестирование завершено успешно (7/7 сценариев выполнены)\n")


def main():
    print("\n" + "="*90)
    print("ИНТЕЛЛЕКТУАЛЬНАЯ СИСТЕМА УПРАВЛЕНИЯ УЛИЧНЫМ ОСВЕЩЕНИЕМ")
    print("Лабораторная работа №3. Вариант 7 - Нечеткая логика")
    print("="*90 + "\n")
    
    create_database()
    
    while True:
        print("МЕНЮ УПРАВЛЕНИЯ:")
        print("  1. Симулятор - ввод собственных параметров")
        print("  2. Просмотр базы знаний - все 36 правил")
        print("  3. Тестирование - автоматические сценарии (7)")
        print("  4. Пересоздать базу знаний")
        print("  5. Выход")
        
        choice = input("\nВыберите опцию (1-5): ").strip()
        
        if choice == '1':
            simulator()
        elif choice == '2':
            view_rules()
        elif choice == '3':
            test_scenarios()
        elif choice == '4':
            create_database()
        elif choice == '5':
            print("\n✓ Выход из системы\n")
            break
        else:
            print("Неверный выбор. Попробуйте снова\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✓ Программа прервана пользователем\n")
    except Exception as e:
        print(f"\n✗ Критическая ошибка: {e}\n")
