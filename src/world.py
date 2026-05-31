import random
import math
from src.dna import DNA, mix_dna
from src.entities import Rabbit, Fox

class World:
    """
    Класс мира с поддержкой непрерывных координат.
    Размер поля на экране: 800x800 пикселей.
    """
    def __init__(self, width_px: int = 800, height_px: int = 800):
        self.width_px = width_px
        self.height_px = height_px
        self.tick_number = 0
        
        # Сетка ландшафта (32x32 зоны для травы и водных преград)
        self.grid_size = 32
        self.cell_w = self.width_px / self.grid_size
        self.cell_h = self.height_px / self.grid_size
        
        self.rabbits = []
        self.foxes = []
        self.terrain = []
        
        self.generate_map()
        self.spawn_initial_population()

    def generate_map(self):
        # 1. Инициализируем луг
        self.terrain = []
        for y in range(self.grid_size):
            row = []
            for x in range(self.grid_size):
                row.append({
                    "type": "grass",
                    "grass_value": random.uniform(30.0, 90.0)
                })
            self.terrain.append(row)

        # 2. Озеро (в левом нижнем углу)
        lake_cx = self.grid_size // 4
        lake_cy = (3 * self.grid_size) // 4
        lake_r = self.grid_size // 6
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                dist = math.sqrt((x - lake_cx)**2 + (y - lake_cy)**2)
                if dist < lake_r:
                    self.terrain[y][x]["type"] = "water"
                    self.terrain[y][x]["grass_value"] = 0.0

        # 3. Река (проходит извилисто сверху вниз)
        river_start_x = (3 * self.grid_size) // 5
        for y in range(self.grid_size):
            offset = int(3.5 * math.sin(y * 0.35))
            rx = river_start_x + offset
            for w in range(2):
                tx = rx + w
                if 0 <= tx < self.grid_size:
                    self.terrain[y][tx]["type"] = "water"
                    self.terrain[y][tx]["grass_value"] = 0.0

        # 4. Леса-укрытия
        for _ in range(int(self.grid_size * self.grid_size * 0.12)):
            lx = random.randint(0, self.grid_size - 1)
            ly = random.randint(0, self.grid_size - 1)
            if self.terrain[ly][lx]["type"] == "grass":
                self.terrain[ly][lx]["type"] = "forest"

    def spawn_initial_population(self):
        # 25 зайцев на старте в случайных непрерывных координатах
        while len(self.rabbits) < 25:
            rx = random.uniform(20.0, self.width_px - 20.0)
            ry = random.uniform(20.0, self.height_px - 20.0)
            if self.is_walkable(rx, ry):
                self.rabbits.append(Rabbit(rx, ry, DNA.generate_random()))

        # 7 лис на старте
        while len(self.foxes) < 7:
            fx = random.uniform(20.0, self.width_px - 20.0)
            fy = random.uniform(20.0, self.height_px - 20.0)
            if self.is_walkable(fx, fy):
                self.foxes.append(Fox(fx, fy, DNA.generate_random()))

    def get_cell_coords(self, px: float, py: float):
        """Конвертирует непрерывные пиксели в ячейки сетки."""
        cx = int(px / self.cell_w)
        cy = int(py / self.cell_h)
        return cx, cy

    def is_walkable(self, px: float, py: float) -> bool:
        """Безопасная проверка: проходима ли точка для существа."""
        if 0 <= px < self.width_px and 0 <= py < self.height_px:
            cx, cy = self.get_cell_coords(px, py)
            if 0 <= cx < self.grid_size and 0 <= cy < self.grid_size:
                return self.terrain[cy][cx]["type"] != "water"
        return False

    def find_closest_water_shore(self, px: float, py: float):
        """Ищет ближайшую сушу, граничащую с водой (в физических координатах)."""
        closest_dist = float('inf')
        closest_pt = None
        
        for cy in range(self.grid_size):
            for cx in range(self.grid_size):
                if self.terrain[cy][cx]["type"] == "water":
                    # Считаем физический центр ячейки воды
                    wx = cx * self.cell_w + self.cell_w / 2
                    wy = cy * self.cell_h + self.cell_h / 2
                    
                    # Ищем проходимые соседние точки суши вокруг этой ячейки
                    for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                        nx = wx + dx * self.cell_w
                        ny = wy + dy * self.cell_h
                        if self.is_walkable(nx, ny):
                            dist = math.sqrt((px - nx)**2 + (py - ny)**2)
                            if dist < closest_dist:
                                closest_dist = dist
                                closest_pt = (nx, ny)
        return closest_pt

    def find_closest_grass(self, px: float, py: float, radius: float):
        """Ищет ближайшую сочную траву в радиусе зрения (в пикселях)."""
        closest_dist = float('inf')
        closest_pt = None
        
        # Конвертируем радиус пикселей в количество ячеек для оптимизации поиска
        cx, cy = self.get_cell_coords(px, py)
        cell_rad = int(radius / self.cell_w) + 1
        
        for dy in range(-cell_rad, cell_rad + 1):
            for dx in range(-cell_rad, cell_rad + 1):
                nx = cx + dx
                ny = cy + dy
                if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                    tile = self.terrain[ny][nx]
                    if tile["type"] == "grass" and tile["grass_value"] >= 20.0:
                        # Физический центр куста травы
                        gx = nx * self.cell_w + self.cell_w / 2
                        gy = ny * self.cell_h + self.cell_h / 2
                        dist = math.sqrt((px - gx)**2 + (py - gy)**2)
                        if dist <= radius and dist < closest_dist:
                            closest_dist = dist
                            closest_pt = (gx, gy)
        return closest_pt

    def consume_grass(self, px: float, py: float):
        cx, cy = self.get_cell_coords(px, py)
        if 0 <= cx < self.grid_size and 0 <= cy < self.grid_size:
            self.terrain[cy][cx]["grass_value"] = max(0.0, self.terrain[cy][cx]["grass_value"] - 30.0)

    def kill_rabbit(self, rabbit: Rabbit):
        if rabbit in self.rabbits:
            self.rabbits.remove(rabbit)

    def tick(self):
        self.tick_number += 1

        # 1. Рост травы
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                if self.terrain[y][x]["type"] == "grass":
                    self.terrain[y][x]["grass_value"] = min(100.0, self.terrain[y][x]["grass_value"] + 0.4)

        # 2. Физическое обновление шкал
        for entity in (self.rabbits + self.foxes):
            entity.update_status()

        # 3. Естественная смерть
        self.rabbits = [r for r in self.rabbits if not r.is_dead()]
        self.foxes = [f for f in self.foxes if not f.is_dead()]

        # 4. Движение существ (теперь без квантования ходов, плавный непрерывный ИИ!)
        for r in list(self.rabbits):
            if r in self.rabbits:
                r.decide_action(self)

        for f in list(self.foxes):
            f.decide_action(self)

        # 5. Роды
        self.process_births()

    def process_births(self):
        # Роды зайцев
        for r in list(self.rabbits):
            if r.gender == "female" and r.is_pregnant and r.pregnancy_timer <= 0:
                # Спавним детеныша на случайном небольшом расстоянии вокруг матери
                angle = random.uniform(0, 2 * math.pi)
                nx = r.x + math.cos(angle) * (r.radius + 10.0)
                ny = r.y + math.sin(angle) * (r.radius + 10.0)
                if self.is_walkable(nx, ny):
                    child_dna = mix_dna(r.dna, r.partner_dna)
                    self.rabbits.append(Rabbit(nx, ny, child_dna))
                r.is_pregnant = False
                r.partner_dna = None

        # Роды лис
        for f in list(self.foxes):
            if f.gender == "female" and f.is_pregnant and f.pregnancy_timer <= 0:
                angle = random.uniform(0, 2 * math.pi)
                nx = f.x + math.cos(angle) * (f.radius + 12.0)
                ny = f.y + math.sin(angle) * (f.radius + 12.0)
                if self.is_walkable(nx, ny):
                    child_dna = mix_dna(f.dna, f.partner_dna)
                    self.foxes.append(Fox(nx, ny, child_dna))
                f.is_pregnant = False
                f.partner_dna = None
