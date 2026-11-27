# лабораторная 6: факторизация — разложение числа на множители
# зачем: если уметь быстро раскладывать n = p*q, то RSA ломается, как в лабораторной 5
# вариант 3: m = 578287 = 463 * 1249, раскладываем двумя способами
#
# метод Ферма простыми словами: нечётное n = p*q можно записать как разность квадратов
#   n = x^2 - y^2 = (x - y)(x + y)
# поэтому перебираем x и ждём, когда x^2 - n окажется точным квадратом y^2
#   пример для 319: x = 18, 19, 20, при x = 20 получаем 400 - 319 = 81 = 9^2, значит 319 = 11 * 29
# решёта ускоряют перебор: по остатку от деления на 3, 5, 7 часто сразу видно, что число точно не квадрат
#
# ρ-метод Полларда простыми словами: гоняем числа по правилу x -> x^2 + 1 mod n
# рано или поздно значения начинают повторяться по кругу, путь похож на букву ρ: хвост и петля
# по модулю скрытого делителя p круг замыкается гораздо раньше, чем по модулю n
# ловим этот момент двумя бегунами: медленный делает один шаг, быстрый — два (черепаха и заяц)
# когда они совпали по модулю p, разность их значений делится на p, и НОД(разность, n) выдаёт p
import argparse

from arithmetic import bezout, integer_root

M = 578287


# метод Ферма с решётами, возвращает (x, y, p, q) или None
# x перебираем от ⌊√n⌋ + 1, чтобы x^2 - n было положительным, до (n + 1) / 2 не включительно:
# при x = (n + 1) / 2 получилось бы бесполезное разложение 1 * n
# решето по модулю m: квадрат может давать при делении на m только некоторые остатки
# (например, по модулю 3 только 0 и 1), поэтому если z mod 3 = 2, то z точно не квадрат
# так большинство x отсеивается дёшево, без вычисления корня
def sieve_difference(n, moduli):
    # для каждого модуля решета множество остатков, которые бывают у квадратов: {i^2 mod m}
    residues = [{i*i % m for i in range(m)} for m in moduli]
    for x in range(integer_root(n)+1, (n+1)//2):
        z = x*x - n
        # хотя бы одно решето отсеяло: z не может быть квадратом, переходим к следующему x
        if any(z % m not in allowed for m, allowed in zip(moduli, residues)):
            continue
        # решёта пройдены — проверяем точно через целый корень
        y = integer_root(z)
        if y*y == z:
            return x, y, x-y, x+y
    return None


# ρ-метод Полларда, возвращает (шаг, медленное, быстрое, разность, делитель, второй делитель) или None
# slow и fast на входе — два начальных значения последовательности
# на каждом шаге slow делает один шаг x -> x^2 + 1 mod n, а fast — два
# как только НОД(|slow - fast|, n) больше 1, делитель найден
def rho(n, slow, fast):
    # один шаг последовательности
    def advance(x):
        return (x*x+1) % n

    for step in range(1, n+1):
        slow = advance(slow)
        fast = advance(advance(fast))
        difference = abs(slow-fast)
        divisor = bezout(difference, n)[0]  # НОД(разность, n) алгоритмом Евклида
        if divisor == n:
            # значения совпали и по модулю n: делитель так не найти, нужны другие начальные значения
            return None
        if divisor > 1:
            # нашли нетривиальный делитель, второй множитель — n // divisor
            return step, slow, fast, difference, divisor, n//divisor
    return None


# спрашивает три модуля решёт и два начальных значения ρ (или берёт их из --moduli и --seeds)
# и раскладывает m обоими методами
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--moduli", type=int, nargs=3)
    parser.add_argument("--seeds", type=int, nargs=2)
    args = parser.parse_args()
    try:
        moduli = args.moduli or list(map(int, input("Три модуля решёт: ").split()))
        seeds = args.seeds or list(map(int, input("Два начальных значения ρ: ").split()))
        if len(moduli) != 3 or any(not 2 <= m <= M for m in moduli):
            raise ValueError("Введите три модуля от 2 до m")
        if len(seeds) != 2:
            raise ValueError("Введите два начальных значения")
    except ValueError as error:
        parser.error(str(error))
    print(f"m={M}, модули={moduli}, начальные значения={seeds}")
    result = sieve_difference(M, moduli)
    print("Решето (x, y, p, q):", result)
    result = rho(M, *seeds)
    print("ρ (шаг, медленное, быстрое, разность, НОД, второй делитель):", result)
    if result is None:
        print("ρ: выберите другие начальные значения")


if __name__ == "__main__":
    main()
