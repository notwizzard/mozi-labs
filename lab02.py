# лабораторная 2: криптоанализ аффинного шифра
#
# простыми словами: это шифр замены, где номер буквы умножают на a, прибавляют b
# и берут остаток от деления на 32
#   шифрование     y = (a*x + b) mod 32
#   расшифрование  x = a^(-1) * (y - b) mod 32
# a^(-1) — "обратное" к a число: a * a^(-1) даёт остаток 1 при делении на 32
# оно есть, только если у a и 32 нет общих делителей, то есть a нечётное
# поэтому ключей 16 вариантов a на 32 варианта b, всего 512
#
# как взламываем: в русском тексте чаще всего встречаются о, е, а
# значит, самые частые буквы шифртекста — скорее всего зашифрованные о, е или а
# угадали две пары "открытая буква -> буква шифртекста" — получили два уравнения с неизвестными a и b,
# решили их и проверили, читается ли расшифровка
# в варианте 3 подошла пара "а -> г, е -> в": ключ (19, 3), открытый текст — Пушкин
import argparse
from collections import Counter
from pathlib import Path

from arithmetic import ALPHABET, bezout, inverse, russian_letters

# шифртекст варианта 3
CIPHERTEXT = (
    "щгзшмпвжгщгзфвлыоцунпыщумжгфбгъгйвщйртжыпыщщгзъгъвйвпн"
    "здтпнунхбгтжфвпдъвйыпгъъдтийвувоыицмлбгщгзъгбмучытънхбгтжщны"
    "щцвинбнъцвипйвуво"
)
# буквы русского языка от самой частой к самой редкой, в таком порядке строим гипотезы
FREQUENCY_ORDER = "оеаитнсрвлкмдпуяызъьбгчйхжюшцщэф"


# решает уравнение a*x ≡ b (mod m): ищет все x от 0 до m-1, при которых a*x и b дают одинаковый остаток
# всё решает g = НОД(a, m):
#   если b не делится на g, решений нет
#   иначе решений ровно g, и они идут с шагом m/g
# пример: 6x ≡ 4 (mod 32) имеет два решения, 6 и 22 (6*6 = 36 = 32 + 4)
# а 6x ≡ 3 (mod 32) не имеет ни одного: слева всегда чётное число, справа нечётное
def congruence(a, b, m):
    if m < 2:
        raise ValueError("Модуль должен быть не меньше 2")
    # coefficient — коэффициент Безу при a: a*coefficient + m*y = g
    g, coefficient, _ = bezout(a, m)
    if b % g:
        return []
    step = m // g
    # a*coefficient даёт остаток g, умножаем на b/g и получаем остаток b — это первое решение
    first = (coefficient * (b // g)) % step
    return [first + k * step for k in range(g)]


# находит ключ (A, B) по двум угаданным парам "открытая буква -> буква шифртекста"
# каждая пара даёт уравнение:
#   A*a + B ≡ b (mod m)    буква с кодом a перешла в букву с кодом b
#   A*c + B ≡ d (mod m)    буква с кодом c перешла в букву с кодом d
# вычитаем одно из другого, B пропадает: A*(a - c) ≡ b - d (mod m), его решает congruence
# потом из первого уравнения B = b - A*a mod m
# решений может быть несколько или ни одного, поэтому возвращаем список пар (A, B)
def system(a, b, c, d, m):
    return [(x, (b - a*x) % m) for x in congruence(a-c, b-d, m)]


# расшифровывает текст ключом (a, b) по формуле x = a^(-1) * (y - b) mod 32
def decrypt(ciphertext, a, b):
    inv = inverse(a, 32)  # a^(-1) по модулю 32 через расширенный алгоритм Евклида
    return ''.join(ALPHABET[inv * (ALPHABET.index(c) - b) % 32]
                   for c in russian_letters(ciphertext))


# по очереди выдаёт гипотезы о ключе
# first и second — две самые частые буквы шифртекста
# гипотеза: "буква x зашифровалась в first, а буква y — в second",
# x и y перебираем начиная с самых частых букв языка
# для каждой гипотезы решаем систему и получаем ключ (бывает несколько или ни одного)
# yield отдаёт гипотезы по одной: следующая считается, только когда её попросят
def hypotheses(ciphertext):
    counts = Counter(russian_letters(ciphertext))  # сколько раз встречается каждая буква
    if len(counts) < 2:
        raise ValueError("Для двух сравнений нужны две различные буквы")
    (first, _), (second, _) = counts.most_common(2)
    # сначала буквы по частоте в языке, затем весь алфавит; dict.fromkeys убирает повторы, сохраняя порядок
    order = list(dict.fromkeys(FREQUENCY_ORDER + ALPHABET))
    seen = set()  # уже выданные ключи, чтобы не повторять их
    for x in order:
        for y in order:
            if x == y:
                continue  # одна буква не может перейти сразу в две разные
            for key in system(ALPHABET.index(x), ALPHABET.index(first),
                              ALPHABET.index(y), ALPHABET.index(second), 32):
                # key[0] % 2 — a нечётное, иначе ключ необратим и расшифровать нельзя
                if key[0] % 2 and key not in seen:
                    seen.add(key)
                    yield x, y, key


# криптоанализ варианта: частоты букв, две самые частые, гипотезы с расшифровками
# каждая строка выводится на экран и пишется в файл
# с --step гипотезы идут по одной: Enter — следующая, q — остановиться
def run_variant(output, step):
    counts = Counter(CIPHERTEXT)
    total = sum(counts.values())
    first, second = [c for c, _ in counts.most_common(2)]
    with output.open("w", encoding="utf-8") as file:
        # одна строка сразу и на экран, и в файл
        def record(line):
            print(line)
            file.write(line + "\n")

        record(f"Шифртекст: {CIPHERTEXT}")
        record("Частоты: " + " ".join(f"{c}={counts[c]}/{total}" for c in ALPHABET))
        record(f"Две наиболее частые буквы: {first}, {second}")
        for x, y, key in hypotheses(CIPHERTEXT):
            record(f"{x}→{first}, {y}→{second}; ключ {key}: {decrypt(CIPHERTEXT, *key)}")
            if step and input("Enter — дальше, q — остановиться: ").strip().lower() == "q":
                return
        if not step:
            # ключ выбран вручную: при гипотезе "а -> г, е -> в" получается (19, 3) и читаемый текст Пушкина
            record(f"Выбранный ключ (19, 3): {decrypt(CIPHERTEXT, 19, 3)}")


# режимы:
#   variant                      криптоанализ шифртекста варианта
#   inverse, congruence, system  отдельные вычисления, числа вводятся с консоли
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="variant",
                        choices=["variant", "inverse", "congruence", "system"])
    parser.add_argument("--step", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("lab02_results.txt"))
    args = parser.parse_args()
    try:
        if args.mode == "variant":
            run_variant(args.output, args.step)
        elif args.mode == "inverse":
            print(inverse(*map(int, input("a m: ").split())))
        elif args.mode == "congruence":
            print(congruence(*map(int, input("a b m: ").split())))
        else:
            print(system(*map(int, input("a b c d m: ").split())))
    # неверное число аргументов или нечисловой ввод превращаем в понятное сообщение об ошибке
    except (TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
