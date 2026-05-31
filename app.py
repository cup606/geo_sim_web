import sys
import os
from flask import Flask, render_template, jsonify, request

# Настройка путей для импорта модулей из папки src
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.world import World

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'), static_folder=os.path.join(BASE_DIR, 'static'))

# Храним объект симуляции в памяти сервера
world = World(width_px=800, height_px=800)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/init', methods=['POST'])
def init_world():
    """Сброс и создание нового мира со случайными параметрами."""
    global world
    width = request.json.get('width_px', 800) if request.json else 800
    height = request.json.get('height_px', 800) if request.json else 800
    world = World(width_px=width, height_px=height)
    return jsonify(get_world_data())

@app.route('/api/tick', methods=['POST'])
def tick():
    """Один шаг времени вперед в экосистеме."""
    world.tick()
    return jsonify(get_world_data())

def get_world_data():
    """Сериализует состояние мира для отправки на фронтенд."""
    # Упаковываем карту
    serialized_terrain = []
    for y in range(world.grid_size):
        row_data = []
        for x in range(world.grid_size):
            row_data.append({
                "type": world.terrain[y][x]["type"],
                "grass_value": round(world.terrain[y][x]["grass_value"], 1)
            })
        serialized_terrain.append(row_data)

    # Упаковываем зайцев
    serialized_rabbits = []
    for r in world.rabbits:
        serialized_rabbits.append({
            "id": r.id,
            "x": r.x,
            "y": r.y,
            "gender": r.gender,
            "hunger": round(r.hunger, 1),
            "thirst": round(r.thirst, 1),
            "reproduction": round(r.reproduction, 1),
            "age": r.age,
            "max_age": r.max_age_ticks,
            "is_pregnant": r.is_pregnant,
            "dna": r.dna.to_dict()
        })

    # Упаковываем лис
    serialized_foxes = []
    for f in world.foxes:
        serialized_foxes.append({
            "id": f.id,
            "x": f.x,
            "y": f.y,
            "gender": f.gender,
            "hunger": round(f.hunger, 1),
            "thirst": round(f.thirst, 1),
            "reproduction": round(f.reproduction, 1),
            "age": f.age,
            "max_age": f.max_age_ticks,
            "is_pregnant": f.is_pregnant,
            "dna": f.dna.to_dict()
        })

    return {
        "tick_number": world.tick_number,
        "width": world.width_px,
        "height": world.height_px,
        "terrain": serialized_terrain,
        "rabbits": serialized_rabbits,
        "foxes": serialized_foxes,
        "rabbits_count": len(world.rabbits),
        "foxes_count": len(world.foxes)
    }

if __name__ == '__main__':
    app.run(debug=True, port=5000)
