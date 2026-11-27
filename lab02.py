# лабораторная 2: криптоанализ аффинного шифра
# ключ — пара (a, b):
#   шифрование     y = (a*x + b) mod 32
#   расшифрование  x = a^(-1) * (y - b) mod 32
# a^(-1) существует только при НОД(a, 32) = 1, то есть a нечётное
# всего ключей 16 * 32 = 512
# взлом: две самые частые буквы шифртекста считаем образами частых букв языка,
# это даёт систему из двух сравнений, из которой находим ключ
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


# решает линейное сравнение a*x ≡ b (mod m), возвращает список всех решений от 0 до m-1
# пусть g = НОД(a, m):
#   если b не делится на g, решений нет
#   иначе решений ровно g, они идут с шагом m/g: x0, x0 + m/g, x0 + 2*m/g и так далее
# первое решение: из a*c + m*y = g следует a*c*(b/g) ≡ b (mod m), то есть x0 = c*(b/g) mod (m/g)
# пример: 6x ≡ 4 (mod 32) имеет два решения 6 и 22, а 6x ≡ 3 (mod 32) не имеет ни одного
def congruence(a, b, m):
    if m < 2:
        raise ValueError("Модуль должен быть не меньше 2")
    # coefficient — коэффициент Безу при a: a*coefficient + m*y = g
    g, coefficient, _ = bezout(a, m)
    if b % g:
        return []
    step = m // g
    first = (coefficient * (b // g)) % step
    return [first + k * step for k in range(g)]


# находит ключ (A, B) по двум парам "открытая буква -> буква шифртекста":
#   A*a + B ≡ b (mod m)    буква с кодом a перешла в букву с кодом b
#   A*c + B ≡ d (mod m)    буква с кодом c перешла в букву с кодом d
# вычитаем второе из первого и получаем A*(a - c) ≡ b - d (mod m) — одно линейное сравнение на A
# для каждого найденного A сдвиг считается как B = b - A*a mod m
# возвращает список пар (A, B): решений может быть несколько или ни одного
def system(a, b, c, d, m):
    return [(x, (b - a*x) % m) for x in congruence(a-c, b-d, m)]


# расшифровывает текст ключом (a, b) по формуле x = a^(-1) * (y - b) mod 32
def decrypt(ciphertext, a, b):
    inv = inverse(a, 32)  # a^(-1) по модулю 32 через расширенный алгоритм Евклида
    return ''.join(ALPHABET[inv * (ALPHABET.index(c) - b) % 32]
                   for c in russian_letters(ciphertext))


# генератор гипотез о ключе для частотного анализа
# first и second — две самые частые буквы шифртекста
# перебираем пары разных открытых букв (x, y), начиная с самых частых в языке,
# и для гипотезы "x -> first, y -> second" решаем систему из двух сравнений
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
