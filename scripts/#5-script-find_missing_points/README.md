# FindMissingPoints

Этот скрипт предназначен для поиска точек, которые присутствуют в файле `points.json`, но отсутствуют в файле `temp-data-2.json`.
Результат сохраняется в файл `missing-points.json`.

## 📌 Назначение

Скрипт помогает определить точки, которые должны быть в итоговых данных, но не были перенесены или обработаны в процессе работы с `temp-data-2.json`.

Это удобно для:

* проверки корректности объединения данных,
* поиска потерянных или пропущенных точек,
* дополнительной валидации данных после merge-операций.

---

## 📂 Входные файлы

* **points.json** — основной список точек, эталон.
* **temp-data-2.json** — итоговый файл после объединения, с которым идет сравнение.

Обе структуры должны содержать объекты с полем:

```json
{
  "MeshName": "string"
}
```

---

## 📤 Выходной файл

* **missing-points.json**
  Содержит массив всех объектов из `points.json`, чьи `MeshName` отсутствуют в `temp-data-2.json`.

---

## ▶️ Как работает скрипт

1. Загружает `points.json` и `temp-data-2.json`.
2. Собирает все `MeshName` из `temp-data-2.json` в множество для быстрого поиска.
3. Проверяет каждую точку из `points.json`.
4. Если точки нет в `temp-data-2.json`, добавляет её в результат.
5. Сохраняет найденные отсутствующие точки в `missing-points.json`.

---

## 📌 Пример запуска

Запуск выполняется просто:

```bash
python FindMissingPoints.py
```

После выполнения в консоль выводится количество отсутствующих точек и путь к результату.

---

## 📜 Скрипт

```python
import json

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def find_missing_points(points_file, temp_data_file, output_file):
    points = load_json(points_file)
    temp_data = load_json(temp_data_file)

    temp_mesh_set = {p["MeshName"] for p in temp_data}

    missing = [p for p in points if p["MeshName"] not in temp_mesh_set]

    save_json(output_file, missing)
    print(f"Готово! Найдено {len(missing)} отсутствующих точек. Сохранено в {output_file}")

if __name__ == "__main__":
    find_missing_points(
        points_file="points.json",
        temp_data_file="temp-data-2.json",
        output_file="missing-points.json"
    )
```