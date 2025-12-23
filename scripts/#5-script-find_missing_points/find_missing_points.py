import json

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def find_missing_points(points_file, temp_points_file, output_file):
    points = load_json(points_file)
    temp_points = load_json(temp_points_file)

    # Для быстрого поиска MeshName
    temp_mesh_set = {p["MeshName"] for p in temp_points}

    missing = [p for p in points if p["MeshName"] not in temp_mesh_set]

    save_json(output_file, missing)
    print(f"Готово! Найдено {len(missing)} отсутствующих точек. Сохранено в {output_file}")

if __name__ == "__main__":
    find_missing_points(
        points_file="points.json",
        temp_points_file="temp-data-2.json",
        output_file="missing-points.json"
    )
