# лабораторная 3: модель открытого текста
#
# простыми словами: энтропия — это сколько вопросов "да/нет" в среднем нужно, чтобы угадать букву
# если бы все 32 буквы встречались одинаково часто, нужно было бы 5 вопросов: log2(32) = 5 бит
# в настоящем тексте буквы неравноправны: "о" встречается часто, "ф" редко,
# а многие сочетания букв почти не бывают, поэтому угадывать легче и энтропия меньше
# криптоаналитику это нужно, чтобы отличать осмысленный текст от мусора при переборе ключей
#
# что считаем: берём не одну букву, а k букв подряд (k-грамму) и смотрим, насколько разнообразны такие куски
#   H_k      энтропия k-грамм
#   H_k / k  та же энтропия в пересчёте на одну букву
# чем больше k, тем больше связей между соседними буквами учитываем и тем меньше H_k / k
#
# важно: в тексте варианта всего 180 букв, и уже при k >= 3 почти все k-граммы встречаются по одному разу,
# поэтому H_k упирается в log2(числа окон) ≈ 7,46, а H_k / k падает просто как 7,46 / k
# предел для языка по такому короткому тексту не определить
import argparse
from collections import Counter
from math import log2
from pathlib import Path

from arithmetic import russian_letters

# текст варианта 3: Пастернак, "Гамлет"
VARIANT = (
    "Гул затих. Я вышел на подмостки. Прислонясь к дверному косяку, "
    "Я ловлю в далеком отголоске, Что случится на моем веку. На меня наставлен "
    "сумрак ночи Тысячью биноклей на оси. Если только можно, Авва Отче, "
    "Чашу эту мимо пронеси."
)


# энтропия k-грамм текста
# окно — кусок текста длиной k, который скользит по тексту с шагом в одну букву
#   для "мама" и k = 2 окна такие: "ма", "ам", "ма", всего len(text) - k + 1 = 3
# p(w) — доля окон, в которых стоит кусок w: p("ма") = 2/3, p("ам") = 1/3
# H_k = -сумма p(w) * log2 p(w) по всем разным кускам w, для "мама" получается ≈ 0,918
def entropy(text, k):
    windows = len(text) - k + 1
    if k < 1 or windows < 1:
        raise ValueError("Требуется 1 ≤ k ≤ длины текста")
    # Counter считает, сколько раз встретилась каждая k-грамма
    counts = Counter(text[i:i+k] for i in range(windows))
    return -sum((count / windows) * log2(count / windows) for count in counts.values())


# рисует график H_k / k от k в файл SVG вручную, без сторонних библиотек
# по горизонтали k от 1 до 5 с шагом 105 пикселей, по вертикали значение, максимум растянут на 210 пикселей
def plot(values, output):
    # масштаб по наибольшему значению, max(1, ...) не даёт делить на ноль
    top = max(1, max(values))
    xs = [70 + i*105 for i in range(5)]
    # в SVG ось y направлена вниз, поэтому отсчитываем от нижней линии графика y = 260
    ys = [260 - 210*value/top for value in values]
    # точки ломаной в формате "x,y x,y ..."
    points = ' '.join(f'{x},{y:.2f}' for x,y in zip(xs, ys))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="550" height="320" viewBox="0 0 550 320">',
             '<rect width="550" height="320" fill="white"/>',
             '<g font-family="sans-serif" font-size="13" fill="black">',
             '<text x="70" y="25">Энтропия на букву, бит</text>',
             '<path d="M55 45 V260 H515" fill="none" stroke="black"/>',
             f'<polyline points="{points}" fill="none" stroke="#2855a6" stroke-width="2"/>']
    # у каждой точки кружок, подпись значения сверху и номер k под осью
    for i, (x, y, value) in enumerate(zip(xs, ys, values), 1):
        parts.extend([f'<circle cx="{x}" cy="{y:.2f}" r="4" fill="#2855a6"/>',
                      f'<text x="{x}" y="{y-10:.2f}" text-anchor="middle">{value:.3f}</text>',
                      f'<text x="{x}" y="281" text-anchor="middle">{i}</text>'])
    parts.append('<text x="515" y="281">k</text></g></svg>')
    output.write_text('\n'.join(parts), encoding='utf-8')


# готовит текст, печатает таблицу H_k и H_k / k для k = 1..5 и сохраняет график
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default=VARIANT)
    parser.add_argument("--output", type=Path, default=Path("lab03_entropy.svg"))
    args = parser.parse_args()
    # по заданию учитываем только русские буквы, регистр не важен, ё считаем как е
    text = russian_letters(args.text)
    if len(text) < 5:
        parser.error("Нужно минимум пять русских букв")
    values = []
    print(f"Букв: {len(text)}")
    print("k | Окон | H(k) | H(k)/k")
    for k in range(1, 6):
        value = entropy(text, k)
        values.append(value/k)
        print(f"{k} | {len(text)-k+1} | {value:.6f} | {value/k:.6f}")
    plot(values, args.output)


if __name__ == "__main__":
    main()
