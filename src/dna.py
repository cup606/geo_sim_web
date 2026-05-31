import random

class DNA:
    """
    Генетический код существа. Значения непрерывно влияют 
    на физические показатели в 2D-пространстве без порогов.
    """
    def __init__(self, speed: float = 1.0, vision: float = 1.0, size: float = 1.0, max_age: float = 1.0):
        self.speed = max(0.4, min(2.5, speed))      # Множитель физической скорости бега
        self.vision = max(0.4, min(2.5, vision))    # Множитель радиуса зрения (в пикселях)
        self.size = max(0.5, min(2.0, size))        # Физический радиус отрисовки существа
        self.max_age = max(0.5, min(2.5, max_age))  # Время жизни в секундах/тиках

    @staticmethod
    def generate_random() -> 'DNA':
        return DNA(
            speed=random.uniform(0.8, 1.2),
            vision=random.uniform(0.8, 1.2),
            size=random.uniform(0.8, 1.2),
            max_age=random.uniform(0.8, 1.2)
        )

    def to_dict(self) -> dict:
        return {
            "speed": round(self.speed, 2),
            "vision": round(self.vision, 2),
            "size": round(self.size, 2),
            "max_age": round(self.max_age, 2)
        }

def mix_dna(dna1: DNA, dna2: DNA, mutation_chance: float = 0.1) -> DNA:
    """Скрещивание генов родителей со случайной мутацией."""
    child_speed = (dna1.speed + dna2.speed) / 2
    child_vision = (dna1.vision + dna2.vision) / 2
    child_size = (dna1.size + dna2.size) / 2
    child_max_age = (dna1.max_age + dna2.max_age) / 2

    def mutate(val: float) -> float:
        if random.random() < mutation_chance:
            return val * random.uniform(0.85, 1.15)
        return val

    return DNA(
        speed=mutate(child_speed),
        vision=mutate(child_vision),
        size=mutate(child_size),
        max_age=mutate(child_max_age)
    )
