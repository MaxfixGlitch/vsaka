"""
Пересборка «Задания по ПМ.03» из скана в нормальный печатный PDF.

Текст набирается вектором (Tinos — метрический аналог Times New Roman,
как в исходном DOCX), подписи, дата и эмблема берутся из скана и вставляются
как прозрачные картинки на свои места. Итог — чистый документ при печати.

Запуск: python3 практика/build_задание.py
"""
import os
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import black, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'шрифты')
ASSETS = os.path.join(HERE, 'подписи')

pdfmetrics.registerFont(TTFont('TNR', os.path.join(FONTS, 'Tinos-Regular.ttf')))
pdfmetrics.registerFont(TTFont('TNR-Bold', os.path.join(FONTS, 'Tinos-Bold.ttf')))
pdfmetrics.registerFont(TTFont('TNR-Italic', os.path.join(FONTS, 'Tinos-Italic.ttf')))
pdfmetrics.registerFont(TTFont('PSN', os.path.join(FONTS, 'PTSansNarrow-Regular.ttf')))
pdfmetrics.registerFont(TTFont('PSN-Bold', os.path.join(FONTS, 'PTSansNarrow-Bold.ttf')))
pdfmetrics.registerFont(TTFont('PSN-B', os.path.join(FONTS, 'PTSansNarrow-Bold.ttf')))

# python3 build_задание.py                 -> чистый бланк (пустые линии, без подписей)
# python3 build_задание.py --fill           -> с данными студента, без подписей
# python3 build_задание.py --sign           -> с подписями из скана + пустые данные
# python3 build_задание.py --fill --sign    -> с данными студента и подписями
FILL = '--fill' in sys.argv
SIGN = '--sign' in sys.argv
if FILL and SIGN:
    OUT = os.path.join(HERE, '..', 'Задание_ПМ.03_печать_подписанное.pdf')
elif FILL:
    OUT = os.path.join(HERE, '..', 'Задание_ПМ.03_печать_заполненное.pdf')
elif SIGN:
    OUT = os.path.join(HERE, '..', 'Задание_ПМ.03_печать_подписи.pdf')
else:
    OUT = os.path.join(HERE, '..', 'Задание_ПМ.03_печать.pdf')

STUDENT = 'Исаев Максим'
PLACE_1 = 'ООО «Чудово РВС»'
PLACE_2 = '174210, Новгородская обл., Чудовский р-н, г. Чудово, ул. Державина, 3'
GROUP = '3952'

W, H = A4
LEFT, RIGHT, TOP = 3.0 * cm, 1.5 * cm, 2.0 * cm
CW = W - LEFT - RIGHT
BODY = 12.0
LEAD = 0.487 * cm
BOTTOM = 1.15 * cm          # нижняя граница контента

BLUE = Color(0x2B / 255, 0x31 / 255, 0x81 / 255)
GREY = Color(0.35, 0.35, 0.35)

c = canvas.Canvas(OUT, pagesize=A4)
c.setTitle('ЗАДАНИЕ по модулю ПМ.03')
c.setAuthor('Политехнический колледж НовГУ')

MIN_Y = BOTTOM            # самая низкая достигнутая точка — для контроля


def line(x1, y1, x2, y2, w=0.6):
    global MIN_Y
    c.setLineWidth(w)
    c.setStrokeColor(black)
    c.line(x1, y1, x2, y2)
    MIN_Y = min(MIN_Y, y1, y2)


def box(x, y, w, h, lw=0.7):
    global MIN_Y
    c.setLineWidth(lw)
    c.setStrokeColor(black)
    c.rect(x, y, w, h, stroke=1, fill=0)
    MIN_Y = min(MIN_Y, y)


def sw(s, font='TNR', size=BODY):
    return pdfmetrics.stringWidth(s, font, size)


def text(x, y, s, font='TNR', size=BODY, color=black, align='left'):
    global MIN_Y
    c.setFont(font, size)
    c.setFillColor(color)
    if align == 'left':
        c.drawString(x, y, s)
    elif align == 'center':
        c.drawCentredString(x, y, s)
    else:
        c.drawRightString(x, y, s)
    MIN_Y = min(MIN_Y, y)


def justify(x, y, s, width, font='TNR', size=BODY):
    words = s.split(' ')
    if len(words) < 2:
        text(x, y, s, font, size)
        return
    natural = sum(sw(w, font, size) for w in words)
    gap = (width - natural) / (len(words) - 1)
    c.setFont(font, size)
    c.setFillColor(black)
    cx = x
    for w in words:
        c.drawString(cx, y, w)
        cx += sw(w, font, size) + gap


def wrap(s, font, size, maxw):
    words, lines, cur = s.split(' '), [], ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if sw(trial, font, size) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def item(x, y, n, s, hang=1.00 * cm, maxw=None, size=BODY):
    maxw = maxw or (CW - hang)
    lines = wrap(s, 'TNR', size, maxw)
    tag = f'{n}.' if n != '' else ''
    for i, ln in enumerate(lines):
        if i == 0 and tag:
            text(x, y, tag, 'TNR', size)
        if i == len(lines) - 1:
            text(x + hang, y, ln, 'TNR', size)
        else:
            justify(x + hang, y, ln, maxw)
        y -= LEAD
    return y


_INK_CACHE = {}


def ink_box(name):
    """Границы реальной краски внутри png (в долях размера картинки)."""
    if name in _INK_CACHE:
        return _INK_CACHE[name]
    from PIL import Image
    im = Image.open(os.path.join(ASSETS, name)).convert('RGBA')
    bbox = im.split()[-1].getbbox()
    w, h = im.size
    res = (bbox[0] / w, bbox[1] / h, bbox[2] / w, bbox[3] / h)
    _INK_CACHE[name] = res
    return res


def place(name, cx=None, left=None, baseline=None, h=None, w=None, anchor=None):
    """Ставит картинку так, чтобы её КРАСКА оказалась в нужном месте.

    cx  — центр краски по горизонтали
    left — левый край краски (если cx не задан)
    baseline — нижняя граница краски
    h или w — размер краски
    """
    x0, y0, x1, y1 = ink_box(name)
    iw, ih = ImageReader(os.path.join(ASSETS, name)).getSize()
    ink_w, ink_h = (x1 - x0) * iw, (y1 - y0) * ih
    if h:
        scale = h / ink_h
    else:
        scale = w / ink_w
    draw_w, draw_h = iw * scale, ih * scale
    px = (cx - (x0 + x1) / 2 * draw_w) if cx is not None else (left - x0 * draw_w)
    if anchor is not None:
        # anchor = (доля_высоты_картинки, y) — эта точка картинки попадает в y
        frac, ytarget = anchor
        py = ytarget - (1 - frac) * draw_h
    else:
        # baseline — низ КРАСКИ
        py = baseline - y0 * draw_h
    c.drawImage(os.path.join(ASSETS, name), px, py,
                width=draw_w, height=draw_h, mask='auto')
    global MIN_Y
    MIN_Y = min(MIN_Y, py)


def picture(name, x, y, w=None, h=None):
    global MIN_Y
    path = os.path.join(ASSETS, name)
    iw, ih = ImageReader(path).getSize()
    if w and not h:
        h = w * ih / iw
    if h and not w:
        w = h * iw / ih
    c.drawImage(path, x, y, width=w, height=h, mask='auto')
    MIN_Y = min(MIN_Y, y)


# ───────────────────────── шапка ─────────────────────────
y = H - TOP

hdr_h = 2.62 * cm
logo_w = 1.95 * cm
box(LEFT, y - hdr_h, CW, hdr_h, 0.8)
line(LEFT + logo_w, y, LEFT + logo_w, y - hdr_h, 0.8)
place('logo.png', cx=LEFT + logo_w / 2, baseline=y - hdr_h + 0.22 * cm, h=hdr_h - 0.50 * cm)

cx = LEFT + logo_w + (CW - logo_w) / 2
hh = y - 0.46 * cm
for s in ['Министерство науки и высшего образования Российской Федерации',
          'Федеральное государственное бюджетное образовательное учреждение',
          'высшего образования',
          '«Новгородский государственный университет имени Ярослава Мудрого»',
          'Политехнический институт']:
    text(cx, hh, s, 'PSN', 9.4, color=GREY, align='center')
    hh -= 0.375 * cm
text(cx, hh + 0.03 * cm, 'ПОЛИТЕХНИЧЕСКИЙ КОЛЛЕДЖ', 'PSN-Bold', 9.8, color=BLUE, align='center')

y -= hdr_h + 0.78 * cm

# ─────────── блок «Рассмотрено / Утверждаю» ───────────
colw = 9.4 * cm
col2 = LEFT + colw + 0.40 * cm

text(LEFT, y, 'Рассмотрено на заседании', 'TNR', BODY)
text(col2, y, 'Утверждаю', 'TNR', BODY)

y -= LEAD
text(LEFT, y, 'предметной цикловой комиссии', 'TNR', BODY)
text(col2, y, 'Зам. директора ПТК НовГУ по УПР', 'TNR', BODY)
y -= LEAD
text(LEFT, y, 'Специальности 09.02.01,', 'TNR', BODY)
y -= LEAD

pre = 'протокол № 1 от 09.09.2026 г.'
text(LEFT, y, pre, 'TNR', BODY)
pw = sw(pre, 'TNR', BODY)
line(LEFT + sw('протокол № 1 от ', 'TNR', BODY),
     y - 0.10 * cm,
     LEFT + sw('протокол № 1 от 09.09.2026', 'TNR', BODY),
     y - 0.10 * cm, 0.5)

# строка «_______________ А.М. Чернега»: подпись ложится НА линию
line(col2, y - 0.10 * cm, col2 + 2.55 * cm, y - 0.10 * cm, 0.6)
if SIGN:
    place('sig_chernega.png', left=col2 + 0.10 * cm, baseline=y - 0.12 * cm, w=2.05 * cm)
text(col2 + 2.72 * cm, y, 'А.М. Чернега', 'TNR', BODY)

y -= LEAD
pre2 = 'Председатель:'
text(LEFT, y, pre2, 'TNR', BODY)
px = LEFT + sw(pre2, 'TNR', BODY) + 0.08 * cm
line(px, y - 0.10 * cm, px + 3.85 * cm, y - 0.10 * cm, 0.6)
if SIGN:
    place('sig_predsedatel.png', cx=px + 1.70 * cm, baseline=y - 0.20 * cm, h=0.72 * cm)
text(px + 3.95 * cm, y, 'Савинова М. А.', 'TNR', BODY)

# дата утверждения — на той же строке справа
text(col2, y, '“', 'TNR', BODY)
q = col2 + sw('“', 'TNR', BODY) + 0.06 * cm
line(q, y - 0.10 * cm, q + 1.22 * cm, y - 0.10 * cm, 0.6)
if SIGN:
    place('date_08.png', left=q + 0.08 * cm, baseline=y - 0.11 * cm, h=0.52 * cm)
text(q + 1.28 * cm, y, '”', 'TNR', BODY)
mq = q + 1.28 * cm + sw('”', 'TNR', BODY) + 0.14 * cm
line(mq, y - 0.10 * cm, mq + 1.85 * cm, y - 0.10 * cm, 0.6)
if SIGN:
    place('date_avgusta.png', left=mq + 0.10 * cm, baseline=y - 0.11 * cm, h=0.46 * cm)
text(mq + 1.92 * cm, y, '2026 г.', 'TNR', BODY)

# СОГЛАСОВАНО
y -= 0.72 * cm
text(LEFT, y, 'СОГЛАСОВАНО:', 'TNR', BODY)
y -= 0.50 * cm
ptxt = 'Представитель предприятия:'
text(LEFT, y, ptxt, 'TNR', BODY)
sx = LEFT + sw(ptxt, 'TNR', BODY) + 0.20 * cm
line(sx, y - 0.10 * cm, sx + 3.7 * cm, y - 0.10 * cm, 0.6)
text(sx + 3.75 * cm, y, '/', 'TNR', BODY)
line(sx + 3.98 * cm, y - 0.10 * cm, LEFT + CW - 0.30 * cm, y - 0.10 * cm, 0.6)
text(LEFT + CW - 0.26 * cm, y, '/', 'TNR', BODY)
y -= 0.46 * cm
text(sx + 1.35 * cm, y, 'МП', 'TNR', BODY)

# ───────────────────── ЗАДАНИЕ ─────────────────────
y -= 0.52 * cm
text(LEFT + CW / 2, y, 'ЗАДАНИЕ', 'TNR-Bold', BODY + 2, align='center')
y -= 0.46 * cm
text(LEFT + CW / 2, y, 'по модулю', 'TNR-Bold', BODY + 0.5, align='center')
y -= 0.48 * cm
for ln in ['ПМ.03. ТЕХНИЧЕСКОЕ ОБСЛУЖИВАНИЕ И РЕМОНТ КОМПЬЮТЕРНЫХ',
           'СИСТЕМ И КОМПЛЕКСОВ']:
    text(LEFT + CW / 2, y, ln, 'TNR-Bold', BODY + 0.5, align='center')
    y -= 0.48 * cm
text(LEFT + CW / 2, y, 'В период прохождения практики по профилю специальности', 'TNR', BODY, align='center')
y -= LEAD
text(LEFT + CW / 2, y, '09.02.01 “Компьютерные системы и комплексы”', 'TNR', BODY, align='center')
y -= LEAD
text(LEFT + CW / 2, y, 'с 30.11.2026 г. по 27.12.2026 г.', 'TNR', BODY, align='center')

# Студенту / Место / Группа
y -= 0.62 * cm
lbl = 'Студенту'
text(LEFT, y, lbl, 'TNR', BODY)
lx = LEFT + sw(lbl, 'TNR', BODY) + 0.10 * cm
line(lx, y - 0.10 * cm, LEFT + CW, y - 0.10 * cm, 0.7)
if FILL:
    text(lx + 0.20 * cm, y, STUDENT, 'TNR', BODY)

y -= 0.56 * cm
lbl = 'Место прохождения практики:'
text(LEFT, y, lbl, 'TNR', BODY)
lx = LEFT + sw(lbl, 'TNR', BODY) + 0.10 * cm
line(lx, y - 0.10 * cm, LEFT + CW, y - 0.10 * cm, 0.7)
if FILL:
    text(lx + 0.20 * cm, y, PLACE_1, 'TNR', BODY)
y -= 0.52 * cm
line(LEFT, y - 0.10 * cm, LEFT + CW, y - 0.10 * cm, 0.7)
if FILL:
    text(LEFT + 0.10 * cm, y, PLACE_2, 'TNR', BODY)

y -= 0.58 * cm
lbl = 'Группа'
text(LEFT, y, lbl, 'TNR', BODY)
lx = LEFT + sw(lbl, 'TNR', BODY) + 0.10 * cm
line(lx, y - 0.10 * cm, lx + 3.1 * cm, y - 0.10 * cm, 0.7)
if FILL:
    text(lx + 0.25 * cm, y, GROUP, 'TNR', BODY)

# ───────────────────── Виды работ ─────────────────────
y -= 0.64 * cm
text(LEFT, y, 'Виды работ', 'TNR-Bold', BODY)
y -= 0.50 * cm
for i, it in enumerate([
    'Осуществление текущего обслуживания компьютерной техники.',
    'Установка программного обеспечения персональных компьютеров и серверов.',
    'Диагностика технического состояния и контроля параметров компьютерной техники, '
    'выполнение ремонтных работ по заданию руководителя практики.',
    'Оформление отчета о выполнении индивидуального задания в соответствии '
    'с требованиями ГОСТ.',
], 1):
    y = item(LEFT + 0.30 * cm, y, i, it)

# ───────────────────── Содержание отчета ─────────────────────
y -= 0.62 * cm
text(LEFT, y, 'Содержание отчета', 'TNR-Bold', BODY)
y -= 0.50 * cm
for i, it in enumerate([
    'Инструкция по технике безопасности на рабочем месте.',
    'Пакет регламентирующих документов организации (в зависимости от места '
    'прохождения практики).',
    'Организация рабочего места специалиста.',
    'Организационная структура предприятия.',
    'Техническое оснащение предприятия, конфигурирование компьютерных систем и '
    'сетей (схема локальной сети предприятия, топология сети, протоколы, '
    'распределение ресурсов и прав доступа).',
    'Состав программного обеспечения предприятия, описание процесса установки ПО '
    'согласно задания.',
    'Диагностика, наиболее распространённые неисправности компьютерного '
    'оборудования согласно задания.',
], 1):
    y = item(LEFT + 0.30 * cm, y, i, it)

y = item(LEFT + 0.30 * cm, y, '', 'Подготовить презентацию к защитному слову по теме '
         'индивидуального задания.', maxw=CW - 1.00 * cm)

# ───────────────── Руководители практики ─────────────────
y -= 0.38 * cm
tbl_top = y
tbl_h = 1.05 * cm
half = CW / 2
box(LEFT, tbl_top - tbl_h, half, tbl_h, 0.7)
box(LEFT + half, tbl_top - tbl_h, half, tbl_h, 0.7)

ty = tbl_top - 0.32 * cm
text(LEFT + 0.13 * cm, ty, 'Руководители практики', 'TNR', 11)
ty -= 0.44 * cm
text(LEFT + 0.13 * cm, ty, 'от предприятия', 'TNR', 11)
xr = LEFT + 0.13 * cm + sw('от предприятия', 'TNR', 11) + 0.12 * cm
line(xr, ty - 0.09 * cm, LEFT + half - 0.60 * cm, ty - 0.09 * cm, 0.6)
text(LEFT + half - 0.56 * cm, ty, '/', 'TNR', 11)
line(LEFT + half - 0.34 * cm, ty - 0.09 * cm, LEFT + half - 0.10 * cm, ty - 0.09 * cm, 0.6)
text(LEFT + half - 0.07 * cm, ty, '/', 'TNR', 11)

ty2 = tbl_top - 0.32 * cm
text(LEFT + half + 0.13 * cm, ty2, 'Руководители практики', 'TNR', 11)
ty2 -= 0.44 * cm
text(LEFT + half + 0.13 * cm, ty2, 'от колледжа', 'TNR', 11)
xr2 = LEFT + half + 0.13 * cm + sw('от колледжа', 'TNR', 11) + 0.12 * cm
line(xr2, ty2 - 0.09 * cm, LEFT + CW - 2.30 * cm, ty2 - 0.09 * cm, 0.6)
text(LEFT + CW - 2.22 * cm, ty2, '/Алексеева Ю.В./', 'TNR', 11, align='right')

# «Задание принял к исполнению»
y = tbl_top - tbl_h - 0.42 * cm
lbl = 'Задание принял к исполнению'
text(LEFT, y, lbl, 'TNR', 11)
zx = LEFT + sw(lbl, 'TNR', 11) + 0.30 * cm
text(zx, y, '“', 'TNR', 11)
zx += 0.26 * cm
line(zx, y - 0.09 * cm, zx + 0.95 * cm, y - 0.09 * cm, 0.6)
zx += 1.08 * cm
text(zx, y, '”', 'TNR', 11)
zx += 0.30 * cm
line(zx, y - 0.09 * cm, zx + 1.30 * cm, y - 0.09 * cm, 0.6)
zx += 1.44 * cm
text(zx, y, '2026 г.', 'TNR', 11)
zx += sw('2026 г.', 'TNR', 11) + 0.20 * cm
sig_line_x0 = zx
line(sig_line_x0, y - 0.09 * cm, LEFT + CW - 0.42 * cm, y - 0.09 * cm, 0.6)
text(LEFT + CW - 0.38 * cm, y, '/', 'TNR', 11)

y -= 0.38 * cm
text((sig_line_x0 + LEFT + CW - 0.42 * cm) / 2, y, 'подпись', 'TNR', 8, align='center')
text(LEFT + CW - 0.30 * cm, y, 'фамилия', 'TNR', 8, align='center')

c.showPage()
c.save()

print('saved', os.path.abspath(OUT))
print('нижняя точка контента: %.2f см от края (допустимо >= %.2f)' % (MIN_Y / cm, BOTTOM / cm))
assert MIN_Y > 0.6 * cm, 'контент вылез за нижнее поле'
