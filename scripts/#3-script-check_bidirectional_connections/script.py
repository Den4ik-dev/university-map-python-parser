import json

# -------------------------------
# Файлы
# -------------------------------
INPUT_FILE = "temp-data-2.json"
OUTPUT_FILE = "unidirectional_connections.json"

# -------------------------------
# Загрузка данных
# -------------------------------
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    points_data = json.load(f)

# Создаем словарь для быстрого поиска по MeshName
points_by_name = {p["MeshName"]: p for p in points_data}

# Список проблемных связей
problems = []

# -------------------------------
# Проверка двусторонних connections
# -------------------------------
for point in points_data:
    name = point["MeshName"]
    connections = point.get("Connections", [])

    for conn_name in connections:
        # Проверяем, существует ли точка
        if conn_name not in points_by_name:
            continue  # игнорируем несуществующие точки

        # Точка, на которую есть ссылка
        other_point = points_by_name[conn_name]
        other_connections = other_point.get("Connections", [])

        # Если обратной ссылки нет — добавляем в список проблем
        if name not in other_connections:
            problems.append({
                "FirstPointMeshNameWithoutSecondPoint": conn_name,
                "SecondPointMeshName": name
            })

# -------------------------------
# Сохранение файла с проблемами
# -------------------------------
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(problems, f, ensure_ascii=False, indent=4)

print(f"Проверка завершена. Найдено {len(problems)} проблем(ы).")
print(f"Файл с проблемами: {OUTPUT_FILE}")
