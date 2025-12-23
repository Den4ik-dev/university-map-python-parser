import json

# -------------------------------
# Файлы
# -------------------------------
TEMP_DATA_FILE = "./temp-data.json"
POINTS_FILE = "./points.json"

OUTPUT_TEMP_DATA_2 = "./temp-data-2.json"
OUTPUT_MERGE = "./merge-points.json"

# -------------------------------
# Загрузка данных
# -------------------------------
with open(TEMP_DATA_FILE, "r", encoding="utf-8") as f:
    temp_data = json.load(f)

with open(POINTS_FILE, "r", encoding="utf-8") as f:
    points_data = json.load(f)

# Переводим points.json в словарь по MeshName
points_by_name = {p["MeshName"]: p for p in points_data}

merged_output = []
merge_conflicts = []

# -------------------------------
# Основная логика
# -------------------------------
for temp_item in temp_data:
    name = temp_item["MeshName"]
    temp_connections = temp_item.get("Connections", [])

    if name in points_by_name:
        points_item = points_by_name[name]
        points_connections = points_item.get("Connections", [])

        temp_set = set(temp_connections)
        points_set = set(points_connections)

        # 1) В temp-data.json connections пустые → заменяем
        if not temp_connections:
            temp_item["Connections"] = points_connections
            merged_output.append(temp_item)
            continue

        # 2) Полное совпадение → просто добавляем
        if temp_set == points_set and len(points_set):
            merged_output.append(temp_item)
            continue

        # 3) Частичное совпадение → добавляем в оба файла
        if temp_set != points_set:
            # Добавляем обновлённую версию в temp-data-2.json
            # (в логике не сказано обновлять connections, поэтому оставляем как есть)
            merged_output.append(temp_item)

            # Добавляем в merge-points.json для ручной проверки
            merge_conflicts.append({
                "MeshName": name,
                "ConnectionsFromTemp": temp_connections,
                "ConnectionsFromPoints": points_connections,
            })

    else:
        # Точка из temp-data.json отсутствует в points.json → просто копируем
        merged_output.append(temp_item)

# -------------------------------
# Сохранение файлов
# -------------------------------
with open(OUTPUT_TEMP_DATA_2, "w", encoding="utf-8") as f:
    json.dump(merged_output, f, ensure_ascii=False, indent=4)

with open(OUTPUT_MERGE, "w", encoding="utf-8") as f:
    json.dump(merge_conflicts, f, ensure_ascii=False, indent=4)

print("Готово!")
print(f"Создан файл: {OUTPUT_TEMP_DATA_2}")
print(f"Создан файл: {OUTPUT_MERGE}")
