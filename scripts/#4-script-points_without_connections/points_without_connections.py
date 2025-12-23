import json

# -------------------------------
# Файлы
# -------------------------------
INPUT_FILE = "temp-data-2.json"
OUTPUT_FILE = "points_without_connections.json"

# -------------------------------
# Загрузка данных
# -------------------------------
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    points_data = json.load(f)

# -------------------------------
# Поиск точек без connections
# -------------------------------
points_without_connections = []

for point in points_data:
    connections = point.get("Connections", [])
    if not connections:
        points_without_connections.append(point["MeshName"])

# -------------------------------
# Сохранение файла
# -------------------------------
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(points_without_connections, f, ensure_ascii=False, indent=4)

print(f"Найдено {len(points_without_connections)} точек без connections.")
print(f"Файл с такими точками: {OUTPUT_FILE}")
