#!/usr/bin/env python3
"""
Образовательный Telegram-бот по физике
Глава 3: Основы динамики (9 класс)
Учебник: Н.А. Закирова, Р.Р. Аширов
"""

import logging
import os
import random
import secrets

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("BOT_TOKEN не задан! Добавь токен в переменные окружения.")


# ─────────────────────────────────────────────────────────────────
#  ГЛОБАЛЬНОЕ СОСТОЯНИЕ ДУЭЛЕЙ
# ─────────────────────────────────────────────────────────────────

waiting_player: dict | None = None   # {"user_id": int, "chat_id": int, "name": str}
active_duels: dict = {}              # duel_id -> duel_state
user_to_duel: dict = {}              # user_id -> duel_id

DUEL_QUESTIONS_COUNT = 5

# ─────────────────────────────────────────────────────────────────
#  УЧЕБНЫЙ МАТЕРИАЛ
# ─────────────────────────────────────────────────────────────────

PARAGRAPHS = {
    "p13": {
        "title": "§13. Первый закон Ньютона",
        "content": (
            "📖 *§13. Первый закон Ньютона. Инерциальные системы отсчёта*\n\n"
            "*Формулировка:*\n"
            "Существуют такие системы отсчёта, в которых тело сохраняет состояние покоя "
            "или равномерного прямолинейного движения, если на него не действуют другие "
            "тела или их действие скомпенсировано.\n\n"
            "*Инерция* — свойство тела сохранять скорость (в том числе нулевую) "
            "при отсутствии внешних воздействий.\n\n"
            "*Инерциальная система отсчёта (ИСО)* — система, в которой выполняется "
            "первый закон Ньютона.\n"
            "• Примеры ИСО: поверхность Земли (приближённо), самолёт при равномерном полёте.\n"
            "• Неинерциальные: вагон при разгоне, карусель.\n\n"
            "*Примеры из жизни:*\n"
            "🚌 Пассажир в автобусе наклоняется назад при резком старте — это инерция.\n"
            "⚽ Мяч катится и постепенно останавливается из-за трения — без него катился бы вечно.\n\n"
            "📐 *Ключевая формула:*\n"
            "ΣF = 0  ⟹  v = const\n"
            "_(Если сумма всех сил равна нулю — скорость не меняется)_"
        )
    },
    "p14": {
        "title": "§14. Силы в механике",
        "content": (
            "📖 *§14. Силы в механике*\n\n"
            "*Сила* — векторная физическая величина, характеризующая взаимодействие тел.\n"
            "Единица: *1 Н (ньютон) = 1 кг·м/с²*\n\n"
            "*Основные виды сил:*\n\n"
            "⚡ *Сила упругости* — возникает при деформации тела.\n"
            "Закон Гука: *F = k · x*\n"
            "где k — жёсткость (Н/м), x — деформация (м)\n\n"
            "🔻 *Сила тяжести* — притяжение тела к Земле.\n"
            "*F = m · g*, где g ≈ 9,8 м/с²\n\n"
            "🧱 *Сила трения* — противодействует движению.\n"
            "*F_тр = μ · N*\n"
            "где μ — коэффициент трения, N — сила реакции опоры\n\n"
            "*Сложение сил:*\n"
            "Результирующая сила — это векторная сумма всех сил, действующих на тело.\n\n"
            "📐 *Формулы:*\n"
            "• Сила тяжести: F = m · g\n"
            "• Закон Гука: F\\_упр = k · Δx\n"
            "• Сила трения: F\\_тр = μ · N\n"
            "_(N — сила нормальной реакции опоры)_"
        )
    },
    "p15": {
        "title": "§15. Второй закон Ньютона",
        "content": (
            "📖 *§15. Второй закон Ньютона. Масса*\n\n"
            "*Формулировка:*\n"
            "Ускорение тела прямо пропорционально равнодействующей всех сил и обратно "
            "пропорционально массе тела.\n\n"
            "*Масса* — скалярная физическая величина, мера инертности тела.\n"
            "Чем больше масса — тем труднее изменить скорость тела.\n\n"
            "*Пример:*\n"
            "🚗 Автомобиль массой 1000 кг, сила 3000 Н:\n"
            "a = 3000 / 1000 = *3 м/с²*\n\n"
            "📌 Удвоишь силу — ускорение удвоится.\n"
            "📌 Удвоишь массу — ускорение уменьшится вдвое.\n\n"
            "📐 *Формулы:*\n"
            "• F = m · a\n"
            "• a = ΣF / m\n"
            "_(Ускорение прямо пропорционально силе и обратно пропорционально массе)_"
        )
    },
    "p16": {
        "title": "§16. Третий закон Ньютона",
        "content": (
            "📖 *§16. Третий закон Ньютона*\n\n"
            "*Формулировка:*\n"
            "Тела действуют друг на друга с силами, равными по модулю и противоположными "
            "по направлению.\n\n"
            "*Важно:*\n"
            "• Эти силы приложены к *разным* телам — они не компенсируют друг друга!\n"
            "• Обе силы возникают и исчезают одновременно.\n"
            "• Обе силы одной природы.\n\n"
            "*Примеры:*\n"
            "🚀 Газы давят на ракету → ракета летит вперёд.\n"
            "🛶 Вёсла отталкивают воду → лодка плывёт вперёд.\n"
            "🤝 Ты давишь на стол — стол давит на тебя с такой же силой.\n\n"
            "📐 *Формула:*\n"
            "F₁ = −F₂\n"
            "_(Силы действия и противодействия равны по модулю и направлены в разные стороны)_"
        )
    },
    "p17": {
        "title": "§17. Закон всемирного тяготения",
        "content": (
            "📖 *§17. Закон всемирного тяготения*\n\n"
            "*Формулировка:*\n"
            "Все тела притягиваются друг к другу с силой, прямо пропорциональной "
            "произведению их масс и обратно пропорциональной квадрату расстояния.\n\n"
            "*Следствия:*\n"
            "🌍 Земля притягивает все тела → сила тяжести.\n"
            "🌕 Луна притягивает Землю → приливы и отливы.\n"
            "🌞 Солнце удерживает планеты на орбитах.\n\n"
            "📐 *Формулы:*\n"
            "• F = G · (m₁ · m₂) / r²\n"
            "• g = G · M / R²\n"
            "где:\n"
            "  G ≈ 6,67 × 10⁻¹¹ Н·м²/кг² — гравитационная постоянная\n"
            "  m₁, m₂ — массы тел (кг), r — расстояние (м)\n"
            "  M — масса Земли, R — радиус Земли\n\n"
            "*Ускорение свободного падения:*\n"
            "g = G · M\\_Земли / R² ≈ *9,8 м/с²*"
        )
    },
    "p18": {
        "title": "§18. Вес тела. Невесомость",
        "content": (
            "📖 *§18. Вес тела. Невесомость*\n\n"
            "*Вес тела (P)* — сила, с которой тело действует на опору или подвес.\n\n"
            "*Невесомость* — состояние, при котором тело не давит на опору (P = 0).\n"
            "Возникает при:\n"
            "🚀 Свободном падении\n"
            "🛸 Движении по орбите (космонавты)\n"
            "✈️ Полёте самолёта по параболической траектории\n\n"
            "*Перегрузка* — увеличение веса при ускоренном движении.\n"
            "Пример: лётчик при резком подъёме испытывает перегрузку.\n\n"
            "📐 *Формулы:*\n"
            "• В покое: P = m · g\n"
            "• Ускорение вверх: P = m · (g + a)  ⬆️ перегрузка\n"
            "• Ускорение вниз: P = m · (g − a)  ⬇️ вес меньше\n"
            "• Невесомость: при a = g → P = 0"
        )
    },
    "p19": {
        "title": "§19. Движение тела. Спутники",
        "content": (
            "📖 *§19. Движение под действием силы тяжести. Искусственные спутники*\n\n"
            "*Свободное падение:*\n"
            "• Все тела падают с одинаковым ускорением (в вакууме)\n\n"
            "*Движение под углом к горизонту:*\n"
            "Тело движется по *параболе*.\n"
            "Горизонталь: vₓ = v₀ · cos α (постоянная)\n"
            "Вертикаль: vᵧ = v₀ · sin α − g·t (изменяется)\n\n"
            "*Искусственные спутники Земли:*\n"
            "Сила тяжести обеспечивает центростремительное ускорение спутника.\n\n"
            "📐 *Формулы:*\n"
            "• Свободное падение: h = g · t² / 2\n"
            "• Скорость при падении: v = g · t  или  v = √(2·g·h)\n"
            "• Орбитальная скорость: v = √(G·M / (R+h))\n"
            "• Первая космическая: v₁ = √(g·R) ≈ *7,9 км/с*\n\n"
            "При v < v₁ — спутник упадёт. При v > v₁ — поднимется выше."
        )
    }
}

PARAGRAPH_LIST = [
    ("p13", "§13. Первый закон Ньютона"),
    ("p14", "§14. Силы в механике"),
    ("p15", "§15. Второй закон Ньютона"),
    ("p16", "§16. Третий закон Ньютона"),
    ("p17", "§17. Закон всемирного тяготения"),
    ("p18", "§18. Вес тела. Невесомость"),
    ("p19", "§19. Движение тела. Спутники"),
]

# ─────────────────────────────────────────────────────────────────
#  ТЕСТЫ
# ─────────────────────────────────────────────────────────────────

TESTS = {
    "p13": [
        {
            "q": "Что такое инерция?",
            "options": [
                "Свойство тела сохранять скорость при отсутствии сил",
                "Сила, действующая на тело",
                "Ускорение свободного падения",
                "Масса тела"
            ],
            "answer": 0
        },
        {
            "q": "Что такое инерциальная система отсчёта?",
            "options": [
                "Система, движущаяся с ускорением",
                "Система, в которой выполняется 1-й закон Ньютона",
                "Система, связанная с Луной",
                "Любая система отсчёта"
            ],
            "answer": 1
        },
        {
            "q": "Пассажир наклоняется назад при резком старте автобуса. Что это?",
            "options": [
                "Действие третьего закона Ньютона",
                "Проявление инерции",
                "Действие силы трения",
                "Перегрузка"
            ],
            "answer": 1
        },
        {
            "q": "Является ли ускоряющийся поезд инерциальной системой отсчёта?",
            "options": [
                "Да, всегда",
                "Только при малых скоростях",
                "Нет — это неинерциальная система",
                "Да, если масса постоянна"
            ],
            "answer": 2
        },
        {
            "q": "ΣF = 0 ⟹ v = const. Что описывает это выражение?",
            "options": [
                "Первый закон Ньютона",
                "Второй закон Ньютона",
                "Закон тяготения",
                "Третий закон Ньютона"
            ],
            "answer": 0
        }
    ],
    "p14": [
        {
            "q": "Единица силы в системе СИ?",
            "options": ["Джоуль", "Ньютон", "Паскаль", "Ватт"],
            "answer": 1
        },
        {
            "q": "Как записывается сила упругости по закону Гука?",
            "options": ["F = ma", "F = kx", "F = μN", "F = mg"],
            "answer": 1
        },
        {
            "q": "Что такое коэффициент трения μ?",
            "options": [
                "Отношение силы трения к силе реакции опоры",
                "Произведение массы на ускорение",
                "Жёсткость пружины",
                "Ускорение тела"
            ],
            "answer": 0
        },
        {
            "q": "Чему равна сила тяжести тела массой 5 кг? (g = 10 м/с²)",
            "options": ["5 Н", "50 Н", "0,5 Н", "500 Н"],
            "answer": 1
        },
        {
            "q": "F_упр = k · Δx — это формула...",
            "options": [
                "Закона Гука",
                "Силы тяжести",
                "Силы трения",
                "Второго закона Ньютона"
            ],
            "answer": 0
        }
    ],
    "p15": [
        {
            "q": "Как записывается второй закон Ньютона?",
            "options": ["F = mv", "a = F/m", "F = kx", "P = mg"],
            "answer": 1
        },
        {
            "q": "На тело массой 2 кг действует сила 10 Н. Чему равно ускорение?",
            "options": ["20 м/с²", "0,2 м/с²", "5 м/с²", "12 м/с²"],
            "answer": 2
        },
        {
            "q": "Что произойдёт с ускорением, если массу увеличить вдвое (сила та же)?",
            "options": [
                "Увеличится вдвое",
                "Уменьшится вдвое",
                "Не изменится",
                "Станет нулевым"
            ],
            "answer": 1
        },
        {
            "q": "Что такое масса тела?",
            "options": [
                "Сила притяжения тела к Земле",
                "Мера инертности тела",
                "Скорость движения тела",
                "Объём тела"
            ],
            "answer": 1
        },
        {
            "q": "F = m · a — это формула...",
            "options": [
                "Закона Гука",
                "Силы трения",
                "Второго закона Ньютона",
                "Закона тяготения"
            ],
            "answer": 2
        }
    ],
    "p16": [
        {
            "q": "Силы действия и противодействия по третьему закону Ньютона...",
            "options": [
                "Приложены к одному телу",
                "Приложены к разным телам",
                "Всегда направлены вертикально",
                "Зависят от масс тел"
            ],
            "answer": 1
        },
        {
            "q": "Почему силы действия и противодействия не компенсируют друг друга?",
            "options": [
                "Они разного направления",
                "Они разной величины",
                "Они приложены к разным телам",
                "Они не равны по модулю"
            ],
            "answer": 2
        },
        {
            "q": "Ракета летит благодаря...",
            "options": [
                "Первому закону Ньютона",
                "Третьему закону Ньютона (реактивное движение)",
                "Закону всемирного тяготения",
                "Силе трения"
            ],
            "answer": 1
        },
        {
            "q": "Лошадь тянет телегу вперёд. С какой силой телега действует на лошадь?",
            "options": [
                "С меньшей силой",
                "С большей силой",
                "С равной силой, но в противоположном направлении",
                "Не действует совсем"
            ],
            "answer": 2
        },
        {
            "q": "F₁ = −F₂ — что описывает эта формула?",
            "options": [
                "Второй закон Ньютона",
                "Третий закон Ньютона",
                "Закон тяготения",
                "Закон Гука"
            ],
            "answer": 1
        }
    ],
    "p17": [
        {
            "q": "Как записывается закон всемирного тяготения?",
            "options": [
                "F = G·m₁·m₂/r²",
                "F = ma",
                "F = kx",
                "F = G·m/r"
            ],
            "answer": 0
        },
        {
            "q": "Чему равна гравитационная постоянная G?",
            "options": [
                "9,8 м/с²",
                "6,67 × 10⁻¹¹ Н·м²/кг²",
                "3 × 10⁸ м/с",
                "1,6 × 10⁻¹⁹ Кл"
            ],
            "answer": 1
        },
        {
            "q": "Расстояние между телами увеличили в 2 раза. Что произошло с силой притяжения?",
            "options": [
                "Увеличилась в 2 раза",
                "Уменьшилась в 2 раза",
                "Уменьшилась в 4 раза",
                "Не изменилась"
            ],
            "answer": 2
        },
        {
            "q": "Откуда берётся ускорение g ≈ 9,8 м/с²?",
            "options": [
                "Из второго закона Ньютона",
                "Из закона всемирного тяготения и параметров Земли",
                "Это произвольная константа",
                "Из закона Гука"
            ],
            "answer": 1
        },
        {
            "q": "F = G · m₁ · m₂ / r² — это формула...",
            "options": [
                "Второго закона Ньютона",
                "Силы трения",
                "Закона всемирного тяготения",
                "Веса тела"
            ],
            "answer": 2
        }
    ],
    "p18": [
        {
            "q": "Чему равен вес тела в покое?",
            "options": ["P = m/g", "P = mg", "P = m + g", "P = mg²"],
            "answer": 1
        },
        {
            "q": "Лифт едет вверх с ускорением a. Что происходит с весом пассажира?",
            "options": [
                "Не изменится",
                "Уменьшится: P = m(g − a)",
                "Увеличится: P = m(g + a)",
                "Станет нулевым"
            ],
            "answer": 2
        },
        {
            "q": "Что такое невесомость?",
            "options": [
                "Полное отсутствие силы тяжести",
                "Состояние, когда тело не давит на опору (P = 0)",
                "Движение в вакууме",
                "Очень малая масса тела"
            ],
            "answer": 1
        },
        {
            "q": "Почему космонавт на орбите находится в невесомости?",
            "options": [
                "Потому что в космосе нет силы тяжести",
                "Спутник и космонавт находятся в состоянии свободного падения",
                "Масса тела в космосе равна нулю",
                "Из-за отсутствия воздуха"
            ],
            "answer": 1
        },
        {
            "q": "P = m(g + a) — какое это движение?",
            "options": [
                "Покой",
                "Ускорение вниз",
                "Ускорение вверх",
                "Невесомость"
            ],
            "answer": 2
        }
    ],
    "p19": [
        {
            "q": "Чему равно ускорение свободного падения?",
            "options": ["1 м/с²", "9,8 м/с²", "7,9 км/с", "6,67 × 10⁻¹¹"],
            "answer": 1
        },
        {
            "q": "По какой траектории летит тело, брошенное под углом к горизонту?",
            "options": ["Прямая линия", "Окружность", "Парабола", "Гипербола"],
            "answer": 2
        },
        {
            "q": "Первая космическая скорость — это...",
            "options": [
                "Скорость света",
                "Минимальная скорость для движения по круговой орбите у Земли",
                "Скорость падения метеорита",
                "Скорость звука"
            ],
            "answer": 1
        },
        {
            "q": "Чему примерно равна первая космическая скорость?",
            "options": ["340 м/с", "3 км/с", "7,9 км/с", "11,2 км/с"],
            "answer": 2
        },
        {
            "q": "h = g · t² / 2 — это формула...",
            "options": [
                "Свободного падения (высота)",
                "Скорости при падении",
                "Орбитальной скорости спутника",
                "Силы тяжести"
            ],
            "answer": 0
        },
        {
            "q": "v = g · t — это формула...",
            "options": [
                "Первой космической скорости",
                "Скорости тела при свободном падении",
                "Орбитальной скорости спутника",
                "Закона Гука"
            ],
            "answer": 1
        },
        {
            "q": "v₁ = √(g·R) ≈ 7,9 км/с — это...",
            "options": [
                "Скорость звука",
                "Скорость света",
                "Первая космическая скорость",
                "Скорость при свободном падении"
            ],
            "answer": 2
        }
    ]
}


# ─────────────────────────────────────────────────────────────────
#  КЛАВИАТУРЫ
# ─────────────────────────────────────────────────────────────────

def main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(title, callback_data=f"par_{key}")]
        for key, title in PARAGRAPH_LIST
    ]
    keyboard.append([InlineKeyboardButton("⚔️ Дуэль 1 на 1", callback_data="duel_join")])
    return InlineKeyboardMarkup(keyboard)


def paragraph_keyboard(par_key):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Пройти тест", callback_data=f"test_{par_key}_0")],
        [InlineKeyboardButton("🏠 Главное меню", callback_data="menu")]
    ])


def options_keyboard(par_key, q_index, options):
    letters = ["A", "B", "C", "D"]
    keyboard = [
        [InlineKeyboardButton(f"{letters[i]}. {opt}",
                              callback_data=f"ans_{par_key}_{q_index}_{i}")]
        for i, opt in enumerate(options)
    ]
    return InlineKeyboardMarkup(keyboard)


def duel_options_keyboard(duel_id, q_index, options):
    letters = ["A", "B", "C", "D"]
    keyboard = [
        [InlineKeyboardButton(f"{letters[i]}. {opt}",
                              callback_data=f"da_{duel_id}_{q_index}_{i}")]
        for i, opt in enumerate(options)
    ]
    return InlineKeyboardMarkup(keyboard)


# ─────────────────────────────────────────────────────────────────
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ─────────────────────────────────────────────────────────────────


def get_all_duel_questions():
    all_q = []
    for par_key, questions in TESTS.items():
        par_title = next(t for k, t in PARAGRAPH_LIST if k == par_key)
        for q in questions:
            all_q.append({**q, "par_key": par_key, "par_title": par_title})
    return all_q


def pick_duel_questions():
    all_q = get_all_duel_questions()
    return random.sample(all_q, min(DUEL_QUESTIONS_COUNT, len(all_q)))


def get_user_name(user) -> str:
    if user.first_name:
        return user.first_name
    return f"Игрок {user.id}"


async def send_duel_question(context: ContextTypes.DEFAULT_TYPE, duel_id: str):
    duel = active_duels.get(duel_id)
    if not duel:
        return

    q_index = duel["current_q"]
    questions = duel["questions"]

    if q_index >= len(questions):
        await finish_duel(context, duel_id)
        return

    q = questions[q_index]
    p1, p2 = duel["players"]
    text = (
        f"⚔️ *Дуэль — Вопрос {q_index + 1} из {DUEL_QUESTIONS_COUNT}*\n"
        f"_{q['par_title']}_\n\n"
        f"❓ {q['q']}\n\n"
        f"Счёт: {p1['name']} {p1['score']} — {p2['score']} {p2['name']}\n\n"
        f"⚡ Кто ответит первым — тот забирает очко!"
    )
    keyboard = duel_options_keyboard(duel_id, q_index, q["options"])

    duel["round_answered"] = False
    duel["q_msg_ids"] = {}

    for player in duel["players"]:
        try:
            msg = await context.bot.send_message(
                chat_id=player["chat_id"],
                text=text,
                parse_mode="Markdown",
                reply_markup=keyboard
            )
            duel["q_msg_ids"][player["user_id"]] = msg.message_id
        except Exception as e:
            logger.warning(f"Ошибка отправки вопроса дуэли: {e}")


async def finish_duel(context: ContextTypes.DEFAULT_TYPE, duel_id: str):
    duel = active_duels.pop(duel_id, None)
    if not duel:
        return

    p1, p2 = duel["players"]
    user_to_duel.pop(p1["user_id"], None)
    user_to_duel.pop(p2["user_id"], None)

    if p1["score"] > p2["score"]:
        result_p1 = f"🏆 *Ты победил!*"
        result_p2 = f"😔 *Ты проиграл.*"
    elif p2["score"] > p1["score"]:
        result_p1 = f"😔 *Ты проиграл.*"
        result_p2 = f"🏆 *Ты победил!*"
    else:
        result_p1 = result_p2 = f"🤝 *Ничья!*"

    summary = (
        f"Итог: {p1['name']} *{p1['score']}* — *{p2['score']}* {p2['name']}"
    )
    back_kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("🏠 Главное меню", callback_data="menu")
    ]])

    for player, result in [(p1, result_p1), (p2, result_p2)]:
        try:
            await context.bot.send_message(
                chat_id=player["chat_id"],
                text=f"⚔️ *Дуэль завершена!*\n\n{result}\n\n{summary}",
                parse_mode="Markdown",
                reply_markup=back_kb
            )
        except Exception as e:
            logger.warning(f"Ошибка отправки результата дуэли: {e}")


# ─────────────────────────────────────────────────────────────────
#  ОБРАБОТЧИКИ
# ─────────────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Изучай физику быстрее и проще.\n\n"
        "📚 Основы динамики\n"
        "📝 Мини-тесты\n"
        "⚡ Краткие объяснения\n\n"
        "Начни с выбора параграфа 👇",
        reply_markup=main_menu_keyboard()
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global waiting_player  # noqa: PLW0603

    query = update.callback_query
    await query.answer()
    data = query.data
    chat_id = query.message.chat_id
    user = query.from_user
    user_id = user.id

    # ── Главное меню ──────────────────────────────────────────────
    if data == "menu":
        context.user_data.clear()
        await query.edit_message_text(
            "Изучай физику быстрее и проще.\n\n"
            "📚 Основы динамики\n"
            "📝 Мини-тесты\n"
            "⚡ Краткие объяснения\n\n"
            "Начни с выбора параграфа 👇",
            reply_markup=main_menu_keyboard()
        )

    # ── Показ параграфа ───────────────────────────────────────────
    elif data.startswith("par_"):
        par_key = data[4:]
        par = PARAGRAPHS[par_key]

        await query.edit_message_text(
            par["content"],
            parse_mode="Markdown",
            reply_markup=paragraph_keyboard(par_key)
        )

    # ── Начало теста / следующий вопрос ──────────────────────────
    elif data.startswith("test_"):
        _, par_key, q_str = data.split("_")
        q_index = int(q_str)

        if q_index == 0:
            context.user_data["score"] = 0
            context.user_data["total"] = len(TESTS[par_key])

        questions = TESTS[par_key]

        if q_index >= len(questions):
            score = context.user_data.get("score", 0)
            total = context.user_data.get("total", len(questions))

            if score == total:
                emoji, comment = "🏆", "Отлично! Ты знаешь этот параграф на 100%! 🎉"
            elif score >= total * 0.75:
                emoji, comment = "✅", "Хороший результат! Почти всё верно."
            elif score >= total * 0.5:
                emoji, comment = "📖", "Неплохо, но стоит повторить материал."
            else:
                emoji, comment = "❗", "Рекомендую ещё раз прочитать параграф."

            await query.edit_message_text(
                f"{emoji} *Тест завершён!*\n\n"
                f"Твой результат: *{score} из {total}*\n\n"
                f"{comment}",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Пройти тест заново",
                                         callback_data=f"test_{par_key}_0")],
                    [InlineKeyboardButton("📖 Вернуться к параграфу",
                                         callback_data=f"par_{par_key}")],
                    [InlineKeyboardButton("🏠 Главное меню",
                                         callback_data="menu")]
                ])
            )
            return

        q = questions[q_index]
        await query.edit_message_text(
            f"❓ *Вопрос {q_index + 1} из {len(questions)}*\n\n{q['q']}",
            parse_mode="Markdown",
            reply_markup=options_keyboard(par_key, q_index, q["options"])
        )

    # ── Ответ на вопрос теста ─────────────────────────────────────
    elif data.startswith("ans_"):
        _, par_key, q_str, chosen_str = data.split("_")
        q_index = int(q_str)
        chosen = int(chosen_str)

        q = TESTS[par_key][q_index]
        correct = q["answer"]
        letters = ["A", "B", "C", "D"]

        if chosen == correct:
            context.user_data["score"] = context.user_data.get("score", 0) + 1
            result_text = (
                f"✅ *Правильно!*\n\n"
                f"_{q['options'][correct]}_"
            )
        else:
            result_text = (
                f"❌ *Неверно.*\n\n"
                f"Твой ответ: {letters[chosen]}. {q['options'][chosen]}\n"
                f"Правильный ответ: {letters[correct]}. _{q['options'][correct]}_"
            )

        next_index = q_index + 1
        btn_label = (
            "➡️ Следующий вопрос"
            if next_index < len(TESTS[par_key])
            else "📊 Посмотреть результат"
        )
        await query.edit_message_text(
            result_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(btn_label,
                                     callback_data=f"test_{par_key}_{next_index}")
            ]])
        )

    # ── Присоединиться к дуэли ────────────────────────────────────
    elif data == "duel_join":
        if user_id in user_to_duel:
            await query.answer("Ты уже в дуэли!", show_alert=True)
            return

        user_name = get_user_name(user)

        if waiting_player is not None and waiting_player["user_id"] != user_id:
            opponent = waiting_player
            waiting_player = None

            duel_id = secrets.token_hex(4)
            questions = pick_duel_questions()

            duel_state = {
                "players": [
                    {"user_id": opponent["user_id"], "chat_id": opponent["chat_id"],
                     "name": opponent["name"], "score": 0},
                    {"user_id": user_id, "chat_id": chat_id,
                     "name": user_name, "score": 0},
                ],
                "questions": questions,
                "current_q": 0,
                "round_answered": False,
                "q_msg_ids": {}
            }
            active_duels[duel_id] = duel_state
            user_to_duel[opponent["user_id"]] = duel_id
            user_to_duel[user_id] = duel_id

            await query.edit_message_text(
                f"✅ Соперник найден!\n\n"
                f"⚔️ *{opponent['name']}* vs *{user_name}*\n\n"
                f"Дуэль начинается! 5 вопросов из физики — кто ответит первым, тот забирает очко!",
                parse_mode="Markdown"
            )

            try:
                await context.bot.edit_message_text(
                    chat_id=opponent["chat_id"],
                    message_id=opponent["msg_id"],
                    text=(
                        f"✅ Соперник найден!\n\n"
                        f"⚔️ *{opponent['name']}* vs *{user_name}*\n\n"
                        f"Дуэль начинается! 5 вопросов из физики — кто ответит первым, тот забирает очко!"
                    ),
                    parse_mode="Markdown"
                )
            except Exception:
                pass

            await send_duel_question(context, duel_id)

        else:
            waiting_player = {
                "user_id": user_id,
                "chat_id": chat_id,
                "name": user_name,
                "msg_id": query.message.message_id
            }
            await query.edit_message_text(
                "🔍 *Ищем соперника...*\n\n"
                "Ожидай — как только найдётся другой игрок, дуэль начнётся автоматически!\n\n"
                "_(Попроси друга тоже нажать «Дуэль 1 на 1»)_",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("❌ Отменить поиск", callback_data="duel_cancel")
                ]])
            )

    # ── Отменить поиск дуэли ──────────────────────────────────────
    elif data == "duel_cancel":
        if waiting_player and waiting_player["user_id"] == user_id:
            waiting_player = None
        await query.edit_message_text(
            "Изучай физику быстрее и проще.\n\n"
            "📚 Основы динамики\n"
            "📝 Мини-тесты\n"
            "⚡ Краткие объяснения\n\n"
            "Начни с выбора параграфа 👇",
            reply_markup=main_menu_keyboard()
        )

    # ── Ответ в дуэли ─────────────────────────────────────────────
    elif data.startswith("da_"):
        parts = data.split("_")
        if len(parts) != 4:
            return
        _, duel_id, q_str, chosen_str = parts
        q_index = int(q_str)
        chosen = int(chosen_str)

        duel = active_duels.get(duel_id)
        if not duel:
            await query.edit_message_text("❌ Эта дуэль уже завершена.")
            return

        if duel["current_q"] != q_index:
            await query.answer("Этот вопрос уже закрыт!", show_alert=True)
            return

        q = duel["questions"][q_index]
        correct = q["answer"]
        letters = ["A", "B", "C", "D"]

        p1, p2 = duel["players"]
        me = p1 if p1["user_id"] == user_id else p2
        opponent = p2 if p1["user_id"] == user_id else p1

        if duel["round_answered"]:
            await query.answer("Соперник уже ответил первым! ⚡", show_alert=True)
            try:
                await query.edit_message_text(
                    f"⏱ *Соперник ответил раньше!*\n\n"
                    f"Правильный ответ: {letters[correct]}. _{q['options'][correct]}_\n\n"
                    f"Счёт: {p1['name']} *{p1['score']}* — *{p2['score']}* {p2['name']}",
                    parse_mode="Markdown"
                )
            except Exception:
                pass
            return

        duel["round_answered"] = True
        is_correct = (chosen == correct)

        if is_correct:
            me["score"] += 1
            my_result = f"✅ *Правильно! Ты первым ответил — +1 очко!*"
            opp_result = f"⚡ *{me['name']} ответил первым и правильно!*"
        else:
            my_result = f"❌ *Неверно.* Правильный ответ: {letters[correct]}. _{q['options'][correct]}_"
            opp_result = f"⚡ *{me['name']} ответил первым, но неверно — очко никому!*"

        score_line = f"\nСчёт: {p1['name']} *{p1['score']}* — *{p2['score']}* {p2['name']}"

        try:
            await query.edit_message_text(
                my_result + score_line,
                parse_mode="Markdown"
            )
        except Exception:
            pass

        opp_msg_id = duel["q_msg_ids"].get(opponent["user_id"])
        if opp_msg_id:
            try:
                await context.bot.edit_message_text(
                    chat_id=opponent["chat_id"],
                    message_id=opp_msg_id,
                    text=opp_result + score_line,
                    parse_mode="Markdown"
                )
            except Exception:
                pass

        duel["current_q"] += 1

        if duel["current_q"] >= DUEL_QUESTIONS_COUNT:
            await finish_duel(context, duel_id)
        else:
            await send_duel_question(context, duel_id)


# ─────────────────────────────────────────────────────────────────
#  ЗАПУСК
# ─────────────────────────────────────────────────────────────────

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("✅ Бот запущен! Нажми Ctrl+C для остановки.")
    app.run_polling()


if __name__ == "__main__":
    main()
