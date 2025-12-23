import bpy
import json
import math
from mathutils import Vector

# Константы
RAYCAST_DIRECTIONS = [
    Vector((1, 0, 0)),  # +X
    Vector((-1, 0, 0)),  # -X
    Vector((0, 1, 0)),  # +Y
    Vector((0, -1, 0))  # -Y
]
ANGLE_TOLERANCE = math.radians(10)
ENTRY_SEARCH_RADIUS = 1.5
MAX_RAYCAST_DISTANCE = 100.0
Z_TOLERANCE = 0.5  # Tolerance для точек на одном этаже
STAIRS_HORIZONTAL_PROXIMITY = 2.0  # Радиус поиска stairs по XY
CENTER_SEARCH_OFFSET = 1.0  # Offset за границы объекта для центральных точек
FLOOR_HEIGHT = 3.5  # Высота этажа для вертикальных связей stairs


def load_custom_types(filepath):
    """Загружает кастомные типы точек из JSON"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return {item["MeshName"]: item["Type"] for item in data}
            return {}
    except:
        print(f"Custom types file not found or invalid: {filepath}")
        return {}


def get_floor_from_name(mesh_name, parent_name):
    """Определяет этаж по названию меша"""

    # Stairs entry - берём первую цифру после "stairs_entry_"
    if "stairs_entry" in mesh_name:
        parts = mesh_name.split("_")
        for i, part in enumerate(parts):
            if part == "entry" and i + 1 < len(parts):
                try:
                    return int(parts[i + 1][0])
                except:
                    pass

    # Stairs (центр) - первая цифра после "stairs_"
    if "stairs" in mesh_name:
        parts = mesh_name.split("_")
        for i, part in enumerate(parts):
            if part == "stairs" and i + 1 < len(parts):
                try:
                    return int(parts[i + 1][0])
                except:
                    pass

    # Corridor
    if "corridor" in mesh_name:
        parts = mesh_name.split("_")
        for part in parts:
            if part.startswith("f") and len(part) > 1:
                try:
                    return int(part[1])
                except:
                    pass

    # Room
    if "room" in mesh_name:
        parts = mesh_name.split("_")
        for i, part in enumerate(parts):
            if part in ["room", "entry"] and i + 1 < len(parts):
                next_part = parts[i + 1]
                if next_part.isdigit() and len(next_part) >= 3:
                    return int(next_part[0])

    # Library, wardrobe, entry, street
    if any(x in mesh_name for x in ["library", "wardrobe", "entry", "street"]):
        return 1

    return 1


def get_type_from_name(mesh_name, parent_name, custom_types):
    """Определяет тип точки по названию или из кастомных типов"""

    # Проверяем кастомные типы
    if mesh_name in custom_types:
        return custom_types[mesh_name]

    if "point_stairs_entry" in mesh_name:
        return "stairs_entry"
    if "stairs" in mesh_name:
        return "stairs"

    if "street" in mesh_name:
        return "street"

    if "point_entry" in mesh_name:
        if parent_name and "room" in parent_name:
            return "room_and_university_entry"
        return "entry"

    if "corridor" in mesh_name:
        return "corridor"

    if "wardrobe_entry" in mesh_name or "point_room_wardrobe_entry" in mesh_name:
        return "wardrobe_entry"
    if "wardrobe" in mesh_name or "point_room_wardrobe" in mesh_name:
        return "wardrobe"

    if "library_entry" in mesh_name:
        return "library_entry"
    if "library" in mesh_name:
        return "library"

    if "room_entry" in mesh_name:
        return "room_entry"

    if "room" in mesh_name:
        return "room"

    return "unknown"


def get_can_be_start_or_end(mesh_name):
    """Определяет CanBeStartOrEndPoint"""

    if "point_room_" in mesh_name and not "entry" in mesh_name and not "wardrobe" in mesh_name:
        parts = mesh_name.replace("point_room_", "").split("_")
        if parts[0].isdigit():
            return False

    if mesh_name == "point_room_library":
        return False

    if "point_room_wardrobe_" in mesh_name and not "entry" in mesh_name:
        return False

    if "point_stairs_" in mesh_name and not "entry" in mesh_name:
        return False

    return True


def get_parent_name(obj):
    """Получает название родительского объекта"""
    mesh_name = obj.name

    if "street" in mesh_name:
        return "street"

    if "point_entry" in mesh_name:
        if obj.parent and "room" in obj.parent.name:
            return obj.parent.name
        return "floor_1"

    if "corridor" in mesh_name:
        return "floor_1"

    if obj.parent:
        return obj.parent.name

    return "unknown"


def get_parent_bounding_box(parent_obj):
    """Получает bounding box родительского объекта в мировых координатах"""
    if not parent_obj:
        return None

    # Получаем все vertices в мировых координатах
    bbox_corners = [parent_obj.matrix_world @ Vector(corner) for corner in parent_obj.bound_box]

    if not bbox_corners:
        return None

    # Находим min/max по каждой оси
    min_x = min(corner.x for corner in bbox_corners)
    max_x = max(corner.x for corner in bbox_corners)
    min_y = min(corner.y for corner in bbox_corners)
    max_y = max(corner.y for corner in bbox_corners)
    min_z = min(corner.z for corner in bbox_corners)
    max_z = max(corner.z for corner in bbox_corners)

    return {
        'min': Vector((min_x, min_y, min_z)),
        'max': Vector((max_x, max_y, max_z)),
        'center': Vector(((min_x + max_x) / 2, (min_y + max_y) / 2, (min_z + max_z) / 2))
    }


def get_max_distance_in_direction(origin, direction, bbox, offset):
    """Вычисляет максимальное расстояние от origin до границы bbox + offset в направлении"""
    if not bbox:
        return MAX_RAYCAST_DISTANCE

    # Определяем какую границу использовать в зависимости от направления
    if direction.x > 0:  # +X
        boundary = bbox['max'].x
    elif direction.x < 0:  # -X
        boundary = bbox['min'].x
    elif direction.y > 0:  # +Y
        boundary = bbox['max'].y
    elif direction.y < 0:  # -Y
        boundary = bbox['min'].y
    else:
        return MAX_RAYCAST_DISTANCE

    # Расстояние от origin до границы
    if direction.x != 0:
        distance_to_boundary = abs(boundary - origin.x)
    else:
        distance_to_boundary = abs(boundary - origin.y)

    # Добавляем offset
    return distance_to_boundary + offset


def get_all_points(custom_types):
    """Собирает все точки из коллекций"""
    points = []

    for obj in bpy.data.objects:
        if not obj.name.startswith("point_"):
            continue

        world_pos = obj.matrix_world.translation
        parent_name = get_parent_name(obj)
        point_type = get_type_from_name(obj.name, parent_name, custom_types)

        point = {
            "MeshName": obj.name,
            "X": round(world_pos.x, 4),
            "Y": round(world_pos.y, 4),
            "Z": round(world_pos.z, 4),
            "Floor": get_floor_from_name(obj.name, parent_name),
            "Type": point_type,
            "CanBeStartOrEndPoint": get_can_be_start_or_end(obj.name),
            "Parent": parent_name,
            "Connections": [],
            "_obj": obj
        }

        points.append(point)

    return points


def group_points_by_floor_with_tolerance(points):
    """Группирует точки по этажам с учётом Z-tolerance"""
    points_by_floor = {}

    for point in points:
        floor = point["Floor"]
        if floor not in points_by_floor:
            points_by_floor[floor] = []
        points_by_floor[floor].append(point)

    # Проверяем Z-координаты и перемещаем точки если нужно
    for floor, floor_points in points_by_floor.items():
        if not floor_points:
            continue

        # Находим медианную Z для этажа
        z_coords = [p["Z"] for p in floor_points]
        median_z = sorted(z_coords)[len(z_coords) // 2]

        # Проверяем каждую точку
        for point in floor_points[:]:  # копия списка для безопасной модификации
            if abs(point["Z"] - median_z) > Z_TOLERANCE:
                print(f"Warning: {point['MeshName']} on floor {floor} has Z={point['Z']:.2f}, median={median_z:.2f}")

    return points_by_floor


def find_closest_point_in_direction(origin, direction, points_on_floor, current_point_name, exclude_types=None,
                                    max_distance=None, blocking_types=None):
    """Находит ближайшую точку в направлении с учетом толерантности.

    blocking_types - если ближайшая точка имеет такой тип, поиск блокируется
    и возвращается (None, distance, True)
    """

    if exclude_types is None:
        exclude_types = ["room", "library", "wardrobe"]

    if blocking_types is None:
        blocking_types = []

    if max_distance is None:
        max_distance = MAX_RAYCAST_DISTANCE

    # Сначала найдём ВСЕ точки в направлении (включая blocking_types)
    candidates = []

    for point in points_on_floor:
        if point["MeshName"] == current_point_name:
            continue

        point_pos = Vector((point["X"], point["Y"], point["Z"]))
        to_point = point_pos - origin
        distance = to_point.length

        if distance < 0.01 or distance > max_distance:
            continue

        to_point_normalized = to_point.normalized()
        angle = direction.angle(to_point_normalized)

        if angle <= ANGLE_TOLERANCE:
            candidates.append((distance, point))

    # Сортируем по расстоянию
    candidates.sort(key=lambda x: x[0])

    # Проверяем ближайшую точку
    for distance, point in candidates:
        # Если ближайшая точка блокирующего типа - возвращаем blocked=True
        if point["Type"] in blocking_types:
            return None, distance, True

        # Если это exclude_types - пропускаем и ищем следующую
        if point["Type"] in exclude_types:
            continue

        # Нашли подходящую точку
        return point, distance, False

    # Ничего не нашли
    return None, float('inf'), False


def find_wall_in_direction(origin, direction):
    """Находит ближайшую стену или stairs в направлении"""

    result = bpy.context.scene.ray_cast(
        bpy.context.view_layer.depsgraph,
        origin,
        direction,
        distance=MAX_RAYCAST_DISTANCE
    )

    hit, location, normal, index, obj, matrix = result

    if hit and obj:
        obj_name = obj.name.lower()
        if "wall" in obj_name or "stairs" in obj_name:
            return True, location, (location - origin).length, obj

    return False, None, float('inf'), None


def find_entry_near_wall(wall_location, points_on_floor):
    """Находит entry точки рядом с точкой столкновения со стеной"""

    entry_points = []

    for point in points_on_floor:
        if "entry" not in point["Type"]:
            continue

        point_pos = Vector((point["X"], point["Y"], point["Z"]))
        distance = (point_pos - wall_location).length

        if distance <= ENTRY_SEARCH_RADIUS:
            entry_points.append(point)

    return entry_points


def get_room_name_from_wall(wall_obj):
    """Извлекает название комнаты из объекта стены"""
    wall_name = wall_obj.name

    # wall_room_170 -> room_170
    if "wall_room_" in wall_name:
        return wall_name.replace("wall_room_", "room_")

    # wall_library -> room_library
    if "wall_library" in wall_name:
        return "room_library"

    # wall_room_wardrobe_1 -> room_wardrobe_1
    if "wall_room_wardrobe_" in wall_name:
        return wall_name.replace("wall_room_wardrobe_", "room_wardrobe_")

    return None


def find_room_center_by_parent(parent_name, points):
    """Находит центр комнаты/stairs по имени родителя"""
    for point in points:
        if point["Parent"] == parent_name and point["Type"] in ["room", "library", "wardrobe", "stairs"]:
            return point
    return None

def find_room_center_through_wall(wall_obj, points):
    """Находит центр комнаты через стену"""
    room_name = get_room_name_from_wall(wall_obj)
    if not room_name:
        return None

    for point in points:
        if point["Parent"] == room_name and point["Type"] in ["room", "library", "wardrobe"]:
            return point

    return None


def find_closest_stairs_center(origin, floor, points):
    """Находит центр ближайшей лестницы"""
    min_distance = float('inf')
    closest_stairs = None

    for point in points:
        if point["Type"] != "stairs" or point["Floor"] != floor:
            continue

        point_pos = Vector((point["X"], point["Y"], point["Z"]))
        distance = (point_pos - origin).length

        if distance < min_distance:
            min_distance = distance
            closest_stairs = point

    return closest_stairs


def find_closest_point_outside_parent(origin, parent_name, points_on_floor, z_tolerance=0.5, max_radius=10.0):
    """Находит ближайшую точку вне родительского объекта с учетом Z-tolerance"""

    min_distance = float('inf')
    closest_point = None

    for point in points_on_floor:
        # Пропускаем точки из того же parent
        if point["Parent"] == parent_name:
            continue

        # Пропускаем центры комнат
        if point["Type"] in ["room", "library", "wardrobe"]:
            continue

        # Пропускаем street - они не должны быть в connections
        if point["Type"] == "street":
            continue

        point_pos = Vector((point["X"], point["Y"], point["Z"]))

        # Расстояние в 3D
        full_distance = (point_pos - origin).length

        if full_distance > max_radius:
            continue

        # Расстояние в XY (игнорируем Z если в пределах tolerance)
        z_diff = abs(point_pos.z - origin.z)

        if z_diff <= z_tolerance:
            # Z в пределах tolerance - считаем расстояние только по XY
            distance = math.sqrt((point_pos.x - origin.x) ** 2 + (point_pos.y - origin.y) ** 2)
        else:
            # Z вне tolerance - используем полное 3D расстояние
            distance = full_distance

        if distance < min_distance and distance > 0.01:
            min_distance = distance
            closest_point = point

    return closest_point


def add_entry_connections(points, points_by_floor):
    """Добавляет connections для всех типов entry точек"""

    points_dict = {p["MeshName"]: p for p in points}

    for point in points:
        if "entry" not in point["Type"]:
            continue

        origin = Vector((point["X"], point["Y"], point["Z"]))
        floor = point["Floor"]
        points_on_floor = points_by_floor.get(floor, [])

        print(f"\nProcessing {point['Type']}: {point['MeshName']}")

        # 1. room_entry, room_and_university_entry, library_entry, wardrobe_entry
        if point["Type"] in ["room_entry", "room_and_university_entry", "library_entry", "wardrobe_entry"]:
            # Связь 1: Центр родительской комнаты/library/wardrobe
            room_center = find_room_center_by_parent(point["Parent"], points)
            if room_center:
                point["Connections"].append(room_center["MeshName"])
                print(f"  -> {room_center['MeshName']} (center)")

            # Связь 2: Ближайшая точка вне комнаты (радиальный поиск)
            closest = find_closest_point_outside_parent(origin, point["Parent"], points_on_floor)
            if closest:
                point["Connections"].append(closest["MeshName"])
                print(
                    f"  -> {closest['MeshName']} (outside, distance: {(Vector((closest['X'], closest['Y'], closest['Z'])) - origin).length:.2f})")
            else:
                print(f"  WARNING: No outside point found for {point['MeshName']}")

        # 2. room_and_stairs_entry
        elif point["Type"] == "room_and_stairs_entry":
            # Связь 1: Центр родительской комнаты
            room_center = find_room_center_by_parent(point["Parent"], points)
            if room_center:
                point["Connections"].append(room_center["MeshName"])
                print(f"  -> {room_center['MeshName']} (room center)")

            # Связь 2: Центр ближайшей лестницы
            stairs_center = find_closest_stairs_center(origin, floor, points)
            if stairs_center:
                point["Connections"].append(stairs_center["MeshName"])
                print(f"  -> {stairs_center['MeshName']} (stairs center)")
            else:
                print(f"  WARNING: No stairs found for {point['MeshName']}")

        # 3. room_entry_between_rooms
        elif point["Type"] == "room_entry_between_rooms":
            # Связь 1: Центр родительской комнаты
            room_center = find_room_center_by_parent(point["Parent"], points)
            if room_center:
                point["Connections"].append(room_center["MeshName"])
                print(f"  -> {room_center['MeshName']} (own room center)")

            # Связь 2: Центр другой комнаты через стену
            found_other_room = False
            for direction in RAYCAST_DIRECTIONS:
                hit_wall, wall_loc, wall_dist, wall_obj = find_wall_in_direction(origin, direction)

                if hit_wall and wall_obj:
                    other_room_center = find_room_center_through_wall(wall_obj, points)
                    if other_room_center and other_room_center["Parent"] != point["Parent"]:
                        if other_room_center["MeshName"] not in point["Connections"]:
                            point["Connections"].append(other_room_center["MeshName"])
                            print(f"  -> {other_room_center['MeshName']} (other room center)")
                            found_other_room = True
                            break

            if not found_other_room:
                print(f"  WARNING: No other room found for {point['MeshName']}")

        # 4. stairs_entry
        elif point["Type"] == "stairs_entry":
            # Связь 1: Центр stairs
            stairs_center = find_room_center_by_parent(point["Parent"], points)
            if stairs_center:
                point["Connections"].append(stairs_center["MeshName"])
                print(f"  -> {stairs_center['MeshName']} (stairs center)")

            # Связь 2: Ближайшая точка вне stairs (радиальный поиск)
            closest = find_closest_point_outside_parent(origin, point["Parent"], points_on_floor)
            if closest:
                point["Connections"].append(closest["MeshName"])
                print(
                    f"  -> {closest['MeshName']} (outside stairs, distance: {(Vector((closest['X'], closest['Y'], closest['Z'])) - origin).length:.2f})")
            else:
                print(f"  WARNING: No outside point found for {point['MeshName']}")

        # 5. entry (обычная)
        elif point["Type"] == "entry":
            # 2 ближайшие точки через радиальный поиск
            distances = []

            for other_point in points_on_floor:
                if other_point["MeshName"] == point["MeshName"]:
                    continue

                if other_point["Type"] in ["room", "library", "wardrobe"]:
                    continue

                # Пропускаем street - они не должны быть в connections
                if other_point["Type"] == "street":
                    continue

                other_pos = Vector((other_point["X"], other_point["Y"], other_point["Z"]))

                # Учитываем Z-tolerance
                z_diff = abs(other_pos.z - origin.z)
                if z_diff <= Z_TOLERANCE:
                    distance = math.sqrt((other_pos.x - origin.x) ** 2 + (other_pos.y - origin.y) ** 2)
                else:
                    distance = (other_pos - origin).length

                if distance > 0.01 and distance < 20.0:  # max radius 20м
                    distances.append((distance, other_point))

            # Берём 2 ближайших
            distances.sort(key=lambda x: x[0])
            for i, (dist, other_point) in enumerate(distances[:2]):
                point["Connections"].append(other_point["MeshName"])
                print(f"  -> {other_point['MeshName']} (closest #{i + 1}, distance: {dist:.2f})")

            if len(distances) < 2:
                print(f"  WARNING: Found only {len(distances)} nearby points for {point['MeshName']}")

def add_raycast_connections(points, points_by_floor):
    """Добавляет connections через raycast для активных точек (corridor)"""

    active_types = ["corridor"]  # street убран - он не ищет connections

    for floor, points_on_floor in points_by_floor.items():
        print(f"\nProcessing floor {floor} with {len(points_on_floor)} points")

        for point in points_on_floor:
            if point["Type"] not in active_types:
                continue

            origin = Vector((point["X"], point["Y"], point["Z"]))

            for direction in RAYCAST_DIRECTIONS:
                closest_point, point_dist, blocked = find_closest_point_in_direction(
                    origin, direction, points_on_floor, point["MeshName"],
                    blocking_types=["street"]
                )

                # Если поиск заблокирован street - пропускаем направление
                if blocked:
                    continue

                hit_wall, wall_loc, wall_dist, wall_obj = find_wall_in_direction(origin, direction)

                if closest_point and point_dist < wall_dist:
                    if closest_point["MeshName"] not in point["Connections"]:
                        point["Connections"].append(closest_point["MeshName"])
                        print(f"{point['MeshName']} -> {closest_point['MeshName']} (direct)")

                elif hit_wall and wall_loc:
                    entry_points = find_entry_near_wall(wall_loc, points_on_floor)

                    for entry in entry_points:
                        if entry["MeshName"] not in point["Connections"]:
                            point["Connections"].append(entry["MeshName"])
                            print(f"{point['MeshName']} -> {entry['MeshName']} (via wall)")


def add_center_point_connections(points, points_by_floor):
    """Добавляет connections для центральных точек (stairs, room, library, wardrobe)"""

    center_types = ["stairs", "room", "library", "wardrobe"]

    for floor, points_on_floor in points_by_floor.items():
        print(f"\nProcessing center points on floor {floor}")

        for point in points_on_floor:
            if point["Type"] not in center_types:
                continue

            # Получаем родительский объект
            parent_obj = point["_obj"].parent
            if not parent_obj:
                print(f"WARNING: {point['MeshName']} has no parent object")
                continue

            # Получаем bounding box
            bbox = get_parent_bounding_box(parent_obj)
            if not bbox:
                print(f"WARNING: Could not get bounding box for {point['MeshName']}")
                continue

            origin = Vector((point["X"], point["Y"], point["Z"]))

            print(f"\n{point['MeshName']} (type: {point['Type']})")
            print(f"  BBox: min={bbox['min']}, max={bbox['max']}")

            # Raycast в 4 направлениях с ограничением
            for direction in RAYCAST_DIRECTIONS:
                max_dist = get_max_distance_in_direction(origin, direction, bbox, CENTER_SEARCH_OFFSET)

                print(f"  Direction {direction}: max_dist={max_dist:.2f}m")

                closest_point, point_dist, blocked = find_closest_point_in_direction(
                    origin, direction, points_on_floor, point["MeshName"],
                    exclude_types=["room", "library", "wardrobe", "stairs"],  # Исключаем другие центры
                    max_distance=max_dist,
                    blocking_types=["street"]
                )

                # Если поиск заблокирован street - пропускаем направление
                if blocked:
                    continue

                if closest_point:
                    if closest_point["MeshName"] not in point["Connections"]:
                        point["Connections"].append(closest_point["MeshName"])
                        print(f"    -> {closest_point['MeshName']} (distance: {point_dist:.2f}m)")


def add_stairs_vertical_connections(points):
    """Добавляет вертикальные connections между stairs на соседних этажах"""

    stairs_points = [p for p in points if p["Type"] == "stairs"]

    print(f"\nProcessing {len(stairs_points)} stairs for vertical connections")

    for stairs in stairs_points:
        current_floor = stairs["Floor"]
        origin = Vector((stairs["X"], stairs["Y"], stairs["Z"]))

        for other_stairs in stairs_points:
            if other_stairs["MeshName"] == stairs["MeshName"]:
                continue

            other_floor = other_stairs["Floor"]

            # Соседний этаж
            if abs(other_floor - current_floor) != 1:
                continue

            other_pos = Vector((other_stairs["X"], other_stairs["Y"], other_stairs["Z"]))

            # Горизонтальное расстояние
            horizontal_dist = math.sqrt(
                (origin.x - other_pos.x) ** 2 + (origin.y - other_pos.y) ** 2
            )

            # Вертикальное расстояние
            vertical_dist = abs(origin.z - other_pos.z)

            # Проверяем оба условия
            if horizontal_dist < STAIRS_HORIZONTAL_PROXIMITY and vertical_dist <= FLOOR_HEIGHT:
                if other_stairs["MeshName"] not in stairs["Connections"]:
                    stairs["Connections"].append(other_stairs["MeshName"])
                    print(
                        f"{stairs['MeshName']} (floor {current_floor}) -> {other_stairs['MeshName']} (floor {other_floor})")
                    print(f"  Horizontal: {horizontal_dist:.2f}m, Vertical: {vertical_dist:.2f}m")


def add_entry_reverse_connections(points):
    """Добавляет обратные connections для entry-инициированных связей"""

    points_dict = {p["MeshName"]: p for p in points}

    for point in points:
        if "entry" not in point["Type"]:
            continue

        for conn_name in point["Connections"]:
            if conn_name in points_dict:
                target = points_dict[conn_name]
                if point["MeshName"] not in target["Connections"]:
                    target["Connections"].append(point["MeshName"])
                    print(f"Added reverse: {target['MeshName']} -> {point['MeshName']}")


def remove_one_way_connections(points):
    """Удаляет односторонние connections, оставляя только двунаправленные"""

    points_dict = {p["MeshName"]: p for p in points}

    for point in points:
        connections_to_keep = []

        for conn_name in point["Connections"]:
            if conn_name in points_dict:
                target_point = points_dict[conn_name]
                if point["MeshName"] in target_point["Connections"]:
                    connections_to_keep.append(conn_name)
                else:
                    print(f"Removed one-way: {point['MeshName']} -> {conn_name}")

        point["Connections"] = connections_to_keep


def export_to_json(points, filepath):
    """Экспортирует точки в JSON"""

    clean_points = []
    for point in points:
        clean_point = {k: v for k, v in point.items() if k != "_obj"}
        clean_points.append(clean_point)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(clean_points, f, ensure_ascii=False, indent=2)

    print(f"\nExported {len(clean_points)} points to {filepath}")


def main():
    print("=" * 60)
    print("STARTING POINT COLLECTION")
    print("=" * 60)

    # Загрузка кастомных типов
    custom_types_path = 'C:/CodeProjects/plan-of-university/python-parser/blender-models/temps/custom-types.json'
    custom_types = load_custom_types(custom_types_path)
    print(f"Loaded {len(custom_types)} custom types")

    points = get_all_points(custom_types)
    print(f"\nFound {len(points)} total points")

    points_by_floor = group_points_by_floor_with_tolerance(points)

    print("\n" + "=" * 60)
    print("ADDING ENTRY CONNECTIONS")
    print("=" * 60)
    add_entry_connections(points, points_by_floor)

    print("\n" + "=" * 60)
    print("ADDING CENTER POINT CONNECTIONS")
    print("=" * 60)
    add_center_point_connections(points, points_by_floor)

    print("\n" + "=" * 60)
    print("ADDING RAYCAST CONNECTIONS")
    print("=" * 60)
    add_raycast_connections(points, points_by_floor)

    print("\n" + "=" * 60)
    print("ADDING STAIRS VERTICAL CONNECTIONS")
    print("=" * 60)
    add_stairs_vertical_connections(points)

    print("\n" + "=" * 60)
    print("ADDING ENTRY REVERSE CONNECTIONS")
    print("=" * 60)
    add_entry_reverse_connections(points)

    print("\n" + "=" * 60)
    print("REMOVING ONE-WAY CONNECTIONS")
    print("=" * 60)
    remove_one_way_connections(points)

    print("\n" + "=" * 60)
    print("CLEARING STREET CONNECTIONS")
    print("=" * 60)
    # Очищаем connections у всех street точек (на случай если что-то попало через reverse)
    for point in points:
        if point["Type"] == "street":
            if point["Connections"]:
                print(f"Cleared connections for {point['MeshName']}: {point['Connections']}")
            point["Connections"] = []

    output_path = 'C:/CodeProjects/plan-of-university/python-parser/blender-models/temps/temp-data.json'
    export_to_json(points, output_path)

    print("\n" + "=" * 60)
    print("DONE!")
    print("=" * 60)

main()