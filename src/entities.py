import random
import math
from src.dna import DNA, mix_dna

class Entity:
    """
    Базовая сущность с поддержкой плавной физики, инерции,
    состояний покоя и непрерывных 2D координат.
    """
    def __init__(self, x: float, y: float, dna: DNA = None):
        self.x = x
        self.y = y
        self.dna = dna if dna else DNA.generate_random()
        
        self.gender = random.choice(["male", "female"])
        self.id = f"{self.__class__.__name__}_{random.randint(100000, 999999)}"
        
        # Физический размер (радиус) существа
        self.radius = 12.0 * self.dna.size
        
        # Шкалы состояния (0 - норма, 100 - смерть/предел)
        self.hunger = 15.0
        self.thirst = 15.0
        self.reproduction = 0.0
        self.age = 0.0
        
        # Параметры беременности
        self.is_pregnant = False
        self.pregnancy_timer = 0.0
        self.partner_dna = None
        
        # Базовая скорость перемещения и угол движения (в радианах)
        self.base_speed = 3.5 * self.dna.speed
        self.angle = random.uniform(0, 2 * math.pi)
        
        # Механика плавного блуждания и отдыха
        self.idle_timer = 0  # Сколько тиков существо будет стоять на месте
        self.wander_timer = 0  # Сколько тиков существо будет идти в выбранном направлении
        
        # Износ организма зависит от генов
        self.hunger_rate = 0.03 * self.dna.size * (self.dna.speed ** 1.5)
        self.thirst_rate = 0.15 * self.dna.vision * self.dna.speed
        self.max_age_ticks = 900 * self.dna.max_age

    def update_status(self):
        self.age += 1
        self.hunger = min(100.0, self.hunger + self.hunger_rate)
        self.thirst = min(100.0, self.thirst + self.thirst_rate)
        
        if self.hunger < 45.0 and self.thirst < 45.0:
            self.reproduction = min(100.0, self.reproduction + 0.3)
            
        if self.is_pregnant:
            self.pregnancy_timer -= 1

    def is_dead(self) -> bool:
        return self.hunger >= 100.0 or self.thirst >= 100.0 or self.age >= self.max_age_ticks

    def get_vision_radius(self) -> float:
        return 120.0 * self.dna.vision

    def move_towards(self, target_x: float, target_y: float, world, speed_multiplier: float = 1.0):
        """Плавное векторное движение к цели с обновлением угла взгляда."""
        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.sqrt(dx**2 + dy**2)
        
        if dist < 2.0:
            return

        # Направление движения (угол) плавно меняется в сторону цели
        target_angle = math.atan2(dy, dx)
        
        # Плавный разворот (интерполяция угла для избежания мгновенных разворотов)
        angle_diff = (target_angle - self.angle + math.pi) % (2 * math.pi) - math.pi
        self.angle += angle_diff * 0.25 # Скорость разворота
        
        # Движение вперед по текущему углу взгляда
        step_dist = self.base_speed * speed_multiplier
        new_x = self.x + math.cos(self.angle) * step_dist
        new_y = self.y + math.sin(self.angle) * step_dist
        
        if world.is_walkable(new_x, new_y):
            self.x = max(0.0, min(world.width_px, new_x))
            self.y = max(0.0, min(world.height_px, new_y))
        else:
            # Обход препятствий
            self.angle += random.choice([-0.5, 0.5]) # Поворачиваем при столкновении
            new_x = self.x + math.cos(self.angle) * step_dist
            new_y = self.y + math.sin(self.angle) * step_dist
            if world.is_walkable(new_x, new_y):
                self.x = max(0.0, min(world.width_px, new_x))
                self.y = max(0.0, min(world.height_px, new_y))

    def move_randomly_smooth(self, world):
        """Плавное блуждание: идет в одну сторону несколько тиков, затем отдыхает."""
        if self.idle_timer > 0:
            self.idle_timer -= 1
            return  # Стоим на месте, отдыхаем
            
        if self.wander_timer > 0:
            self.wander_timer -= 1
            # Слегка покачиваем угол движения для естественности пути
            self.angle += random.uniform(-0.15, 0.15)
            
            step_dist = self.base_speed * 0.4  # При спокойной прогулке скорость ниже
            new_x = self.x + math.cos(self.angle) * step_dist
            new_y = self.y + math.sin(self.angle) * step_dist
            
            if world.is_walkable(new_x, new_y):
                self.x = max(0.0, min(world.width_px, new_x))
                self.y = max(0.0, min(world.height_px, new_y))
            else:
                self.angle += math.pi  # Разворачиваемся, если уперлись в воду
                self.wander_timer = 0
        else:
            # Выбираем, что делать дальше: постоять или погулять
            if random.random() < 0.4:
                self.idle_timer = random.randint(15, 40)  # Стоим смирно
            else:
                self.wander_timer = random.randint(20, 60)  # Идем гулять
                self.angle = random.uniform(0, 2 * math.pi)

    def get_distance(self, other_x: float, other_y: float) -> float:
        return math.sqrt((self.x - other_x)**2 + (self.y - other_y)**2)


class Rabbit(Entity):
    """Логика Зайца в непрерывном 2D-пространстве."""
    def decide_action(self, world):
        vision = self.get_vision_radius()
        
        # 1. СТРАХ: Обнаруживаем лис в радиусе зрения (бежим со всех ног!)
        scary_foxes = [f for f in world.foxes if self.get_distance(f.x, f.y) <= vision]
        if scary_foxes:
            self.idle_timer = 0 # Забываем про отдых при панике
            self.wander_timer = 0
            closest_fox = min(scary_foxes, key=lambda f: self.get_distance(f.x, f.y))
            dx = self.x - closest_fox.x
            dy = self.y - closest_fox.y
            dist = math.sqrt(dx**2 + dy**2)
            if dist > 0:
                # Бежим в прямо противоположную сторону со скоростью x1.2
                run_x = self.x + (dx / dist) * 120.0
                run_y = self.y + (dy / dist) * 120.0
                self.move_towards(run_x, run_y, world, speed_multiplier=1.2)
            return

        # 2. ЖАЖДА: Поиск воды
        if self.thirst > 40.0:
            closest_water = world.find_closest_water_shore(self.x, self.y)
            if closest_water:
                cx, cy = closest_water
                if self.get_distance(cx, cy) <= self.radius + 12.0:
                    self.thirst = max(0.0, self.thirst - 60.0)
                    self.idle_timer = random.randint(5, 15) # Пьем на месте
                else:
                    self.move_towards(cx, cy, world)
                return

        # 3. ГОЛОД: Ищем кусты травы
        if self.hunger > 25.0:
            closest_grass = world.find_closest_grass(self.x, self.y, vision)
            if closest_grass:
                gx, gy = closest_grass
                if self.get_distance(gx, gy) <= self.radius + 10.0:
                    self.hunger = max(0.0, self.hunger - 45.0)
                    world.consume_grass(gx, gy)
                    self.idle_timer = random.randint(8, 20)  # Едим на месте
                else:
                    self.move_towards(gx, gy, world)
                return

        # 4. РАЗМНОЖЕНИЕ
        if self.reproduction > 65.0 and not self.is_pregnant:
            potential_mates = [r for r in world.rabbits 
                               if r.gender != self.gender 
                               and r.reproduction > 60.0 
                               and not r.is_pregnant
                               and self.get_distance(r.x, r.y) <= vision]
            if potential_mates:
                mate = min(potential_mates, key=lambda m: self.get_distance(m.x, m.y))
                if self.get_distance(mate.x, mate.y) <= self.radius + mate.radius + 8.0:
                    if self.gender == "female":
                        self.is_pregnant = True
                        self.pregnancy_timer = 70.0
                        self.partner_dna = mate.dna
                    else:
                        mate.is_pregnant = True
                        mate.pregnancy_timer = 70.0
                        mate.partner_dna = self.dna
                    self.reproduction = 0.0
                    mate.reproduction = 0.0
                    self.idle_timer = random.randint(10, 25) # Замирают в момент размножения
                    mate.idle_timer = random.randint(10, 25)
                else:
                    self.move_towards(mate.x, mate.y, world)
                return

        # 5. СПОКОЙНОЕ ПЛАВНОЕ БЛУЖДАНИЕ И ОТДЫХ
        self.move_randomly_smooth(world)

# src/entities.py -> находим класс Fox и обновляем его структуру:

class Fox(Entity):
    """Логика Лисы в непрерывном 2D-пространстве."""
    
    def __init__(self, x: float, y: float, dna: DNA = None):
        # Сначала вызываем базовые настройки родительского класса Entity
        super().__init__(x, y, dna)
        
        # ⏳ Увеличиваем продолжительность жизни ТОЛЬКО для лис
        # (У зайцев осталось старое значение, а лисы теперь живут до 1400 тиков!)
        self.max_age_ticks = 1400 * self.dna.max_age

    def get_vision_radius(self) -> float:
        # 👁️ Увеличиваем базовую дальность обзора ТОЛЬКО для лис
        # (Было 120.0, ставим 220.0 пикселей — теперь они видят почти четверть карты!)
        return 220.0 * self.dna.vision

    def decide_action(self, world):
        vision = self.get_vision_radius()

        # 1. ЖАЖДА: Ищет воду
        if self.thirst > 45.0:
            closest_water = world.find_closest_water_shore(self.x, self.y)
            if closest_water:
                cx, cy = closest_water
                if self.get_distance(cx, cy) <= self.radius + 12.0:
                    self.thirst = max(0.0, self.thirst - 70.0)
                    self.idle_timer = random.randint(5, 15)
                else:
                    self.move_towards(cx, cy, world)
                return

        # 2. ОХОТА: Выслеживание и погоня за зайцами
        if self.hunger > 20.0:
            rabbits_in_sight = [r for r in world.rabbits if self.get_distance(r.x, r.y) <= vision]
            if rabbits_in_sight:
                closest_rabbit = min(rabbits_in_sight, key=lambda r: self.get_distance(r.x, r.y))
                if self.get_distance(closest_rabbit.x, closest_rabbit.y) <= self.radius + closest_rabbit.radius + 4.0:
                    nutrition = 110.0 * closest_rabbit.dna.size
                    self.hunger = max(0.0, self.hunger - nutrition)
                    world.kill_rabbit(closest_rabbit)
                    self.idle_timer = random.randint(10, 20)  # Лиса засыпает/отдыхает после сытного обеда
                else:
                    # Преследуем со слегка повышенной скоростью (x1.1)
                    self.move_towards(closest_rabbit.x, closest_rabbit.y, world, speed_multiplier=1.1)
                return

        # 3. РАЗМНОЖЕНИЕ
        if self.reproduction > 80.0 and not self.is_pregnant:
            potential_mates = [f for f in world.foxes 
                               if f.gender != self.gender 
                               and f.reproduction > 70.0 
                               and not f.is_pregnant
                               and self.get_distance(f.x, f.y) <= vision]
            if potential_mates:
                mate = min(potential_mates, key=lambda m: self.get_distance(m.x, m.y))
                if self.get_distance(mate.x, mate.y) <= self.radius + mate.radius + 8.0:
                    if self.gender == "female":
                        self.is_pregnant = True
                        self.pregnancy_timer = 150.0
                        self.partner_dna = mate.dna
                    else:
                        mate.is_pregnant = True
                        mate.pregnancy_timer = 70.0
                        mate.partner_dna = self.dna
                    self.reproduction = 0.0
                    mate.reproduction = 0.0
                    self.idle_timer = random.randint(15, 30)
                    mate.idle_timer = random.randint(15, 30)
                else:
                    self.move_towards(mate.x, mate.y, world)
                return

        # 4. СПОКОЙНАЯ ПРОГУЛКА И ОТДЫХ
        self.move_randomly_smooth(world)
