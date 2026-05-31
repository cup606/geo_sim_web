let simulationInterval = null;
let isPlaying = false;
let tickDelay = 30; // 30 миллисекунд по умолчанию
let selectedEntityId = null;
let lastWorldState = null;

// Настройка Canvas
const canvas = document.getElementById("eco-canvas");
const ctx = canvas.getContext("2d");

// Слайдер скоростей
const SPEEDS = {
    1: 150,
    2: 80,
    3: 30,
    4: 15,
    5: 5
};

// ==========================================================
// 🎨 ПОПИКСЕЛЬНЫЕ МАТРИЦЫ СПРАЙТОВ (Ретро-стиль 8x8)
// 1 - основной цвет, 2 - цвет ушей/акцентов, 3 - белый глаз, 4 - черный глаз/нос
// ==========================================================

const SPRITE_RABBIT = [
    [0, 2, 0, 0, 2, 0, 0, 0],
    [0, 2, 0, 0, 2, 0, 0, 0],
    [0, 1, 1, 1, 1, 0, 0, 0],
    [0, 1, 3, 4, 1, 0, 0, 0],
    [0, 1, 1, 1, 1, 1, 1, 0],
    [0, 1, 1, 1, 1, 1, 1, 0],
    [0, 1, 0, 1, 0, 1, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0]
];

const SPRITE_FOX = [
    [0, 2, 0, 0, 0, 2, 0, 0],
    [1, 1, 1, 1, 1, 1, 0, 0],
    [1, 1, 3, 1, 3, 1, 0, 0],
    [1, 1, 4, 1, 4, 1, 0, 0],
    [0, 1, 1, 4, 1, 1, 0, 0],
    [0, 1, 1, 1, 1, 1, 2, 0],
    [0, 1, 0, 1, 0, 1, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0]
];

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("play-pause-btn").addEventListener("click", togglePlay);
    document.getElementById("step-btn").addEventListener("click", makeSingleStep);
    document.getElementById("reset-btn").addEventListener("click", resetWorld);
    
    const speedRange = document.getElementById("speed-range");
    speedRange.addEventListener("input", (e) => {
        tickDelay = SPEEDS[e.target.value];
        document.getElementById("speed-label").innerText = `${tickDelay}мс`;
        
        if (isPlaying) {
            clearInterval(simulationInterval);
            simulationInterval = setInterval(makeSingleStep, tickDelay);
        }
    });

    canvas.addEventListener("click", handleCanvasClick);
    resetWorld();
});

function togglePlay() {
    const playBtn = document.getElementById("play-pause-btn");
    if (isPlaying) {
        clearInterval(simulationInterval);
        playBtn.innerText = "Запустить ▶️";
        playBtn.style.borderColor = "#10b981";
        isPlaying = false;
    } else {
        simulationInterval = setInterval(makeSingleStep, tickDelay);
        playBtn.innerText = "Пауза ⏸️";
        playBtn.style.borderColor = "#ef4444";
        isPlaying = true;
    }
}

async function makeSingleStep() {
    try {
        const response = await fetch('/api/tick', { method: 'POST' });
        const data = await response.json();
        renderWorld(data);
    } catch (err) {
        console.error("Ошибка шага:", err);
    }
}

async function resetWorld() {
    try {
        const response = await fetch('/api/init', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ width_px: 800, height_px: 800 })
        });
        const data = await response.json();
        
        selectedEntityId = null;
        document.getElementById("analyzer-placeholder").style.display = "block";
        document.getElementById("analyzer-content").style.display = "none";
        
        renderWorld(data);
    } catch (err) {
        console.error("Ошибка сброса:", err);
    }
}

function handleCanvasClick(e) {
    if (!lastWorldState) return;

    const rect = canvas.getBoundingClientRect();
    const clickX = ((e.clientX - rect.left) / rect.width) * canvas.width;
    const clickY = ((e.clientY - rect.top) / rect.height) * canvas.height;

    let foundEntity = null;
    let minDistance = 20.0;

    lastWorldState.rabbits.forEach(r => {
        const dist = Math.sqrt((r.x - clickX)**2 + (r.y - clickY)**2);
        if (dist < minDistance) {
            minDistance = dist;
            foundEntity = r;
        }
    });

    if (!foundEntity) {
        lastWorldState.foxes.forEach(f => {
            const dist = Math.sqrt((f.x - clickX)**2 + (f.y - clickY)**2);
            if (dist < minDistance) {
                minDistance = dist;
                foundEntity = f;
            }
        });
    }

    if (foundEntity) {
        selectedEntityId = foundEntity.id;
        updateActiveAnalyzer(lastWorldState);
    } else {
        selectedEntityId = null;
        document.getElementById("analyzer-placeholder").style.display = "block";
        document.getElementById("analyzer-content").style.display = "none";
    }
}

function renderWorld(data) {
    lastWorldState = data;
    
    document.getElementById("tick-counter").innerText = data.tick_number;
    document.getElementById("rabbits-count").innerText = data.rabbits_count;
    document.getElementById("foxes-count").innerText = data.foxes_count;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 1. Отрисовка ландшафта (плитки)
    const cellW = canvas.width / data.terrain[0].length;
    const cellH = canvas.height / data.terrain.length;

    for (let y = 0; y < data.terrain.length; y++) {
        for (let x = 0; x < data.terrain[y].length; x++) {
            const tile = data.terrain[y][x];
            
            if (tile.type === "water") {
                ctx.fillStyle = "#0a2540"; // Тёмно-синяя вода
            } else if (tile.type === "forest") {
                ctx.fillStyle = "#0d3a2b"; // Глубокий лесной зеленый
            } else {
                const alpha = 0.2 + (tile.grass_value / 100) * 0.8;
                ctx.fillStyle = `rgba(34, 112, 63, ${alpha})`; // Травяной покров
            }
            
            ctx.fillRect(x * cellW, y * cellH, cellW + 0.3, cellH + 0.3);
        }
    }

    // 2. Рисуем пиксельных зайцев
    data.rabbits.forEach(r => {
        drawPixelCreature(r, SPRITE_RABBIT, {
            1: "#f1f5f9", // Тело (светло-серый)
            2: "#f472b6", // Ушки (розовые)
            3: "#ffffff", // Глазик
            4: "#0f172a"  // Зрачок (черный)
        });
    });

    // 3. Рисуем пиксельных лис
    data.foxes.forEach(f => {
        drawPixelCreature(f, SPRITE_FOX, {
            1: "#ea580c", // Тело (оранжевый)
            2: "#ffffff", // Грудка/хвостик (белый)
            3: "#facc15", // Глаз (жёлтый)
            4: "#000000"  // Носик (черный)
        });
    });

    if (selectedEntityId) {
        updateActiveAnalyzer(data);
    }
}

// ==========================================================
// 🎨 ФУНКЦИЯ ПОПИКСЕЛЬНОЙ ОТРИСОВКИ СПРАЙТОВ С ПОВОРОТОМ И ОРИЕНТАЦИЕЙ
// ==========================================================
function drawPixelCreature(c, spriteMatrix, palette) {
    const size = 14.0 * c.dna.size; // Размер спрайта зависит от гена размера (SIZE)
    const pixelSize = size / 8;    // Наш спрайт состоит из сетки 8x8 пикселей

    ctx.save();
    
    // Переносим холст в координаты центра существа
    ctx.translate(c.x, c.y);

    // Рисуем рамку выбора, если существо выделено в анализаторе
    if (c.id === selectedEntityId) {
        ctx.beginPath();
        ctx.arc(0, 0, size + 6.0, 0, 2 * Math.PI);
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 1.5;
        ctx.setLineDash([3, 3]);
        ctx.stroke();
    }

    // Розовая неоновая аура в случае беременности
    if (c.is_pregnant) {
        ctx.beginPath();
        ctx.arc(0, 0, size + 2.0, 0, 2 * Math.PI);
        ctx.strokeStyle = "rgba(244, 114, 182, 0.6)";
        ctx.lineWidth = 2.5;
        ctx.stroke();
    }

    // Вычисляем угол поворота (направление движения). 
    // Поскольку у наших спрайтов "лицо" смотрит вправо, мы выравниваем разворот
    ctx.rotate(c.angle);

    // Рисуем сетку 8x8 пикселей
    for (let r = 0; r < 8; r++) {
        for (let col = 0; col < 8; col++) {
            const pixelType = spriteMatrix[r][col];
            if (pixelType !== 0) {
                ctx.fillStyle = palette[pixelType] || "transparent";
                
                // Центрируем спрайт относительно точки (c.x, c.y)
                const px = (col - 4) * pixelSize;
                const py = (r - 4) * pixelSize;
                
                ctx.fillRect(px, py, pixelSize + 0.3, pixelSize + 0.3);
            }
        }
    }

    // Рисуем точку пола (синяя - самец, розовая - самка) прямо под существом
    ctx.beginPath();
    ctx.arc(0, size + 2, 2, 0, 2 * Math.PI);
    ctx.fillStyle = c.gender === "male" ? "#3b82f6" : "#ec4899";
    ctx.fill();

    ctx.restore();
}

function updateActiveAnalyzer(data) {
    let entity = data.rabbits.find(r => r.id === selectedEntityId);
    let type = "Заяц 🐰";
    
    if (!entity) {
        entity = data.foxes.find(f => f.id === selectedEntityId);
        type = "Лиса 🦊";
    }

    if (!entity) {
        document.getElementById("analyzer-placeholder").innerHTML = "Выбранная особь погибла в борьбе за выживание... 💀";
        document.getElementById("analyzer-placeholder").style.display = "block";
        document.getElementById("analyzer-content").style.display = "none";
        selectedEntityId = null;
        return;
    }

    document.getElementById("analyzer-placeholder").style.display = "none";
    document.getElementById("analyzer-content").style.display = "block";

    document.getElementById("entity-title").innerText = type;
    document.getElementById("entity-id").innerText = `#${entity.id.split('_')[1]}`;
    
    const genderText = entity.gender === "male" ? "Мужской ♂️" : "Женский ♀️";
    const genderEl = document.getElementById("entity-gender-val");
    genderEl.innerText = genderText;
    genderEl.className = entity.gender === "male" ? "gender-male" : "gender-female";

    document.getElementById("entity-age-val").innerText = Math.round(entity.age);
    document.getElementById("entity-maxage-val").innerText = Math.round(entity.max_age);
    document.getElementById("entity-pregnant-val").innerText = entity.is_pregnant ? "Да (Вынашивание)" : "Нет";

    document.getElementById("entity-hunger-val").innerText = `${Math.round(entity.hunger)}%`;
    document.getElementById("entity-thirst-val").innerText = `${Math.round(entity.thirst)}%`;
    document.getElementById("entity-repro-val").innerText = `${Math.round(entity.reproduction)}%`;

    updateGeneRow("speed", entity.dna.speed);
    updateGeneRow("vision", entity.dna.vision);
    updateGeneRow("size", entity.dna.size);
    updateGeneRow("age", entity.dna.max_age);
}

function updateGeneRow(geneName, geneValue) {
    document.getElementById(`gene-${geneName}-val`).innerText = geneValue.toFixed(2);
    const percent = Math.min(100, Math.max(5, ((geneValue - 0.4) / 2.1) * 100));
    document.getElementById(`gene-${geneName}-bar`).style.width = `${percent}%`;
}