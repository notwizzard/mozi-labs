# лабораторная 4: шифрование с открытым ключом RSA
#
# простыми словами: раздаём всем открытый навесной замок, а ключ от него оставляем себе
# защёлкнуть замок (зашифровать) может любой, открыть (расшифровать) — только владелец ключа
# открытый ключ (e, n) — это замок, закрытый ключ d — ключ от него
# всё держится на том, что перемножить два простых числа легко, а разложить произведение обратно трудно
#
# как получаются ключи (в скобках пример на маленьких числах):
#   берём два простых числа p и q                     (p = 5, q = 11)
#   n = p*q — публикуем                               (n = 55)
#   φ(n) = (p-1)*(q-1) — держим в секрете             (φ = 40)
#   e — любое число без общих делителей с φ(n)        (e = 3)
#   d — такое, что e*d даёт остаток 1 при делении на φ(n)      (d = 27: 3*27 = 81 = 2*40 + 1)
# шифрование     C = M^e mod n                        (7^3 mod 55 = 343 mod 55 = 13)
# расшифрование  M = C^d mod n                        (13^27 mod 55 = 7)
#
# почему расшифровка возвращает M: e*d = 1 + t*φ(n), а по теореме Эйлера M^φ(n) даёт остаток 1,
# поэтому C^d = M^(e*d) = M * (M^φ(n))^t ≡ M * 1 = M (mod n)
# стойкость: чтобы найти d, нужно знать φ(n), а для этого надо разложить n на p и q
import argparse

from arithmetic import ALPHABET, bezout, inverse, power_mod

# простые числа варианта 3
P, Q = 101, 233
N = P * Q
# функция Эйлера для n = p*q: сколько чисел от 1 до n не имеют общих делителей с n
PHI = (P - 1) * (Q - 1)
# коды букв: А = 10, Б = 11, ..., Я = 41; все двузначные, поэтому строка цифр однозначно делится на пары
CODES = {letter: str(i) for i, letter in enumerate(ALPHABET.upper(), 10)}
CODES[" "] = "99"  # пробел
LETTERS = {code: letter for letter, code in CODES.items()}  # обратная таблица: код -> буква


# три пары ключей: перебираем e = 2, 3, 4, ... и берём первые три e без общих делителей с φ
# для каждого e закрытый d — обратный к e по модулю φ, то есть e*d даёт остаток 1 при делении на φ
# для варианта 3 получаются пары (3, 15467), (7, 9943), (9, 12889)
def key_pairs(phi):
    pairs = []
    for e in range(2, phi):
        if bezout(e, phi)[0] == 1:  # НОД(e, φ) = 1
            pairs.append((e, inverse(e, phi)))
            if len(pairs) == 3:
                return pairs
    raise ValueError("Меньше трёх допустимых показателей")


# переводит текст в строку цифр по таблице кодов, ё считаем как е
# пример: "Вася" -> 12 10 27 41 -> "12102741"
def encode(text):
    try:
        return ''.join(CODES[c] for c in text.upper().replace('Ё', 'Е'))
    except KeyError as error:
        # символа нет в таблице: цифра, латиница или знак препинания
        raise ValueError(f"Недопустимый символ: {error.args[0]!r}") from error


# режет строку цифр на блоки-числа, каждый блок шифруется отдельно
# правила:
#   блок меньше n, иначе после mod n исходное число не восстановить
#   блок не начинается с 0, иначе ведущий ноль потеряется при переводе в число
# берём самый длинный подходящий кусок, но следим, чтобы и следующий кусок не начинался с 0
# пример для n = 23533: "121027419922242124141532" -> 12102, 7419, 9222, 4212, 4141, 532
def split_blocks(digits, modulus):
    blocks = []
    while digits:
        # пробуем длину от числа цифр в n-1 вниз до одной цифры
        for length in range(min(len(digits), len(str(modulus-1))), 0, -1):
            head, tail = digits[:length], digits[length:]
            if head[0] != '0' and int(head) < modulus and not tail.startswith('0'):
                blocks.append(int(head))
                digits = tail
                break
        # for ... else: сюда попадаем, только если ни одна длина не подошла и break не случился
        else:
            raise ValueError("Далее нельзя выделить блок без начального нуля")
    return blocks


# склеивает расшифрованные блоки в одну строку цифр и переводит каждую пару цифр обратно в букву
def decode(blocks):
    digits = ''.join(map(str, blocks))
    if len(digits) % 2:
        raise ValueError("Некорректная длина строки кодов")
    return ''.join(LETTERS[digits[i:i+2]] for i in range(0, len(digits), 2))


# печатает ключи, берёт текст и номер ключа из аргументов или с консоли,
# шифрует каждый блок открытым ключом и сразу расшифровывает закрытым для проверки
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text")
    parser.add_argument("--key", type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    keys = key_pairs(PHI)
    print(f"p={P}, q={Q}, n={N}, φ={PHI}")
    for i,(e,d) in enumerate(keys, 1):
        print(f"{i}. Открытый ({e}, {N}), закрытый ({d}, {N})")
    try:
        text = args.text if args.text is not None else input("Текст: ")
        index = args.key if args.key is not None else int(input("Выберите ключ 1–3: "))
        if index not in (1, 2, 3):
            raise ValueError("Ключ должен быть от 1 до 3")
        e, d = keys[index-1]
        blocks = split_blocks(encode(text), N)
        # шифрование каждого блока: C = M^e mod n
        ciphertext = [power_mod(block, e, N) for block in blocks]
        # расшифрование: M = C^d mod n, затем блоки снова превращаются в буквы
        decrypted = decode([power_mod(block, d, N) for block in ciphertext])
        print(f"Текст: {text}\nБлоки: {blocks}\nШифртекст: {ciphertext}\nРасшифровка: {decrypted}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
