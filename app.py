import math
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from nicegui import app, ui

# -----------------------------
#   Часовой пояс
# -----------------------------
# Сервер живёт по UTC, поэтому время нужно брать явно в вашем поясе.
# Список названий: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones
TIMEZONE = ZoneInfo("Europe/Moscow")  # <-- ПОМЕНЯЙТЕ НА СВОЙ


def now_local():
    return datetime.now(TIMEZONE).replace(tzinfo=None)


# -----------------------------
#   Настройки времени (модель)
# -----------------------------
HOURS_PER_HART = 8
HARTS_PER_EN = 32
ENS_PER_VEHA = 10

SECONDS_PER_HART = HOURS_PER_HART * 3600
SECONDS_PER_EN = SECONDS_PER_HART * HARTS_PER_EN
SECONDS_PER_VEHA = SECONDS_PER_EN * ENS_PER_VEHA

TIMELINE_NAME = "свобода от потребности внимать"
STARTPOINT = datetime(2026, 9, 25, 23, 30, 0)


# ============================================================
# TIME MODEL (без изменений)
# ============================================================
def convert_elapsed_seconds(total_seconds):
    if total_seconds < 0:
        return 0, 0, 0

    total_hart = int(total_seconds // SECONDS_PER_HART)
    total_en = total_hart // HARTS_PER_EN

    veha = total_en // ENS_PER_VEHA
    en = total_en % ENS_PER_VEHA

    hart_zero = total_hart % HARTS_PER_EN

    if total_en % 2 == 0:
        hart = hart_zero
    else:
        hart = HARTS_PER_EN - 1 - hart_zero

    return hart, en, veha


def get_time_parts():
    now = now_local()
    if now < STARTPOINT:
        return 0, 0, 0
    return convert_elapsed_seconds((now - STARTPOINT).total_seconds())


def convert_datetime(dt):
    if dt < STARTPOINT:
        return 0, 0, 0
    return convert_elapsed_seconds((dt - STARTPOINT).total_seconds())


def get_time_to_hart_end():
    now = now_local()
    if now < STARTPOINT:
        return 0, 0, 0

    total_seconds = (now - STARTPOINT).total_seconds()
    seconds_left = SECONDS_PER_HART - (total_seconds % SECONDS_PER_HART)
    seconds_left = math.ceil(seconds_left)

    hours = int(seconds_left // 3600)
    minutes = int((seconds_left % 3600) // 60)
    seconds = int(seconds_left % 60)
    return hours, minutes, seconds


# -----------------------------
#   Рисование таймлайна (SVG)
# -----------------------------
WIDTH = 900
HEIGHT = 300
POINTS = HARTS_PER_EN
LEFT = 50
RIGHT = WIDTH - 50


def build_svg(current_hart):
    parts = [
        f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'style="width:100%;height:auto;background:white;display:block">'
    ]

    # сетка
    cell = 25
    for x in range(0, WIDTH, cell):
        parts.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{HEIGHT}" stroke="#e6e6e6"/>'
        )
    for y in range(0, HEIGHT, cell):
        parts.append(
            f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="#e6e6e6"/>'
        )

    # точки волны
    mid_y = HEIGHT // 2
    amp = 40
    step = (RIGHT - LEFT) / (POINTS - 1)
    points = [
        (LEFT + i * step, mid_y + math.sin(i * 0.6) * amp)
        for i in range(POINTS)
    ]

    # линия
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="black" stroke-width="2"/>'
        )

    # кружки и номера
    for i, (x, y) in enumerate(points):
        color = "magenta" if i == current_hart else "black"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}"/>')
        parts.append(
            f'<text x="{x:.1f}" y="{y - 15:.1f}" font-size="11" '
            f'font-family="monospace" fill="gray" text-anchor="middle">{i}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


# -----------------------------
#   Картинки паука
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.add_static_files("/gui", os.path.join(BASE_DIR, "gui"))


# -----------------------------
#   Страница
# -----------------------------
@ui.page("/")
def index():
    ui.page_title("0 век")
    state = {"last_en": None}

    with ui.column().classes("w-full items-center"):
        with ui.column().classes("w-full").style("max-width: 900px"):

            # холст + паук поверх него
            with ui.element("div").style("position: relative; width: 100%"):
                svg_view = ui.html("")
                spider = ui.image("/gui/pavuk1.png").style(
                    "position: absolute; right: 2%; bottom: 3%; width: 13%; "
                    "background: transparent"
                )

            main_label = ui.label().style(
                "font-family: monospace; font-size: 1.1rem"
            )
            timer_label = ui.label().style(
                "font-family: monospace; font-size: 1rem"
            )
            ui.label(TIMELINE_NAME).style(
                "font-family: monospace; font-size: 1.2rem; "
                "font-weight: bold; color: #444"
            )

            # конвертер
            with ui.row().classes("items-center"):
                date_input = ui.input("Дата", value="01.02.2027").style("width: 130px")
                time_input = ui.input("Время", value="00:00").style("width: 90px")

                def convert_input():
                    try:
                        dt = datetime.strptime(
                            f"{date_input.value} {time_input.value}",
                            "%d.%m.%Y %H:%M",
                        )
                        hart, en, veha = convert_datetime(dt)
                        result_label.text = f"{hart} харт, {en} эн, {veha} веха"
                    except ValueError:
                        result_label.text = "Неверный формат даты"

                ui.button("Конвертировать", on_click=convert_input)

            result_label = ui.label().style(
                "font-family: monospace; font-size: 1rem"
            )

    def update():
        hart, en, veha = get_time_parts()

        # смена паука при смене эна
        current_en = (veha, en)
        if current_en != state["last_en"]:
            total_en = veha * ENS_PER_VEHA + en
            spider.set_source(
                "/gui/pavuk1.png" if total_en % 2 == 0 else "/gui/pavuk2.png"
            )
            state["last_en"] = current_en

        svg_view.content = build_svg(hart)
        main_label.text = f"{hart} харт, {en} эн, {veha} веха"

        h, m, s = get_time_to_hart_end()
        timer_label.text = f"до конца харта: {h:02}:{m:02}:{s:02}"

    update()
    ui.timer(1.0, update)


ui.run(
    title="0 век",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8080)),
    reload=False,
    show=False,
)
