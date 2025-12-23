import bpy
import json
import re

points = []

def extract_floor_number(name: str) -> int:
    """Находит номер этажа по названию"""
    match = re.search(r"(\d+)", name)
    return int(match.group(1)) if match else 0

def find_floor_name(obj):
    """Рекурсивно поднимается вверх, пока не найдёт floor_X_collection"""
    parent = obj.parent
    while parent:
        if "floor_" in parent.name:
            return parent.name
        parent = parent.parent
    return None

for obj in bpy.data.objects:
    # Мы ищем только EMPTY, потому что это твои навигационные точки
    if obj.type != 'EMPTY':
        continue

    name = obj.name.lower()
    parent = obj.parent.name if obj.parent else None
    floor_name = find_floor_name(obj)
    floor_number = extract_floor_number(floor_name or "")
    
    point_type = None
    parent_id = None
    elevation = None

    # Определяем тип точки
    if "stares" in name or (parent and "stares" in parent.lower()):
        point_type = "stairs"
        stairs_match = re.findall(r"(\d+)", parent or name)
        if len(stairs_match) >= 2:
            elevation = {"from": int(stairs_match[0]), "to": int(stairs_match[1])}
        parent_id = parent or "stares_unknown"

    elif "room" in name or (parent and "room" in parent.lower()):
        point_type = "room"
        parent_id = parent or "room_unknown"

    elif "coridor" in name or (parent and "coridor" in parent.lower()):
        point_type = "corridor"
        parent_id = parent or f"floor_{floor_number}"

    elif "entry" in name or (parent and "entry" in parent.lower()):
        point_type = "entry"
        parent_id = parent or f"floor_{floor_number}"

    else:
        continue  # игнорируем точки, которые не относятся к маршрутам

    # Добавляем точку
    point_data = {
        "id": obj.name,
        "floor": floor_number,
        "x": round(obj.location.x, 3),
        "y": round(obj.location.y, 3),
        "z": round(obj.location.z, 3),
        "connections": [],
        "parent": parent_id,
        "type": point_type
    }

    if elevation:
        point_data["elevation"] = elevation

    points.append(point_data)

# --- Сохраняем JSON ---
output = {"points": points}
path = "C:/Users/Denis/Desktop/nav_points.json"


with open(path, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=4, ensure_ascii=False)

print(f"✅ JSON экспортирован: {path}")
