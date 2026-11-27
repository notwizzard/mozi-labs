# лабораторная 1: шифр Цезаря
#
# простыми словами: каждую букву заменяем на букву, стоящую на k позиций дальше по алфавиту,
# алфавит замкнут в кольцо, поэтому после "я" снова идёт "а"
#   пример при k = 3: "а" -> "г", "б" -> "д", "я" -> "в"
# расшифровка — тот же сдвиг, только назад
#
# в числах: буквы нумеруем от 0 до 31 (а = 0, б = 1, ..., я = 31)
#   шифрование     y = (x + k) mod 32
#   расшифрование  x = (y - k) mod 32
# mod 32 — остаток от деления на 32, он и замыкает алфавит в кольцо
#
# почему шифр слабый: ключей всего 31, можно перепробовать все и глазами найти осмысленный текст,
# так и взламываем вариант 3: подходит ключ 19
import argparse
from pathlib import Path

from arithmetic import ALPHABET

# шифртекст варианта 3
CIPHERTEXT = "кшюбхшэребхшюыэбюшвабребъхжкыецбгчб"


# сдвигает каждую русскую букву текста на key позиций по кругу
# key > 0 шифрует, key < 0 расшифровывает
# пробелы, знаки препинания и латиница остаются как есть
def shift(text, key):
    # готовим сдвинутый алфавит: для key = 3 это "гдеж...яабв"
    # буква с номером i заменяется на rotated[i], то есть на букву с номером (i + key) mod 32
    # % 32 приводит любой ключ, в том числе отрицательный, к сдвигу от 0 до 31
    rotated = ALPHABET[key % 32:] + ALPHABET[:key % 32]
    # str.maketrans строит таблицу замены "символ -> символ", translate применяет её ко всей строке
    return text.translate(str.maketrans(
        # заглавные буквы заменяются заглавными, так сохраняется регистр
        ALPHABET + ALPHABET.upper() + 'ёЁ',
        # ё нет в алфавите, поэтому она шифруется как е (код 5)
        rotated + rotated.upper() + rotated[5] + rotated[5].upper(),
    ))


# три режима работы:
#   variant  взлом варианта: перебор всех 31 ключа, результаты пишутся в файл
#   encrypt  зашифровать текст с консоли ключом --key
#   decrypt  расшифровать текст с консоли ключом --key
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="variant", choices=["variant", "encrypt", "decrypt"])
    parser.add_argument("--key", type=int, choices=range(1, 32))
    parser.add_argument("--output", type=Path, default=Path("lab01_results.txt"))
    args = parser.parse_args()
    if args.mode == "variant":
        rows = [f"Шифртекст: {CIPHERTEXT}"]
        # полный перебор: сдвигаем шифртекст назад на каждый ключ от 1 до 31
        rows.extend(f"{k:02}: {shift(CIPHERTEXT, -k)}" for k in range(1, 32))
        # осмысленный текст получается только при ключе 19, его выбрали, просмотрев все строки
        title = "горькийнадне"
        # по заданию фамилия автора и название шифруются найденным ключом
        rows.extend(["Ключ: 19", "Автор и произведение: Максим Горький, «На дне»",
                     f"Фамилия и название в шифре: {shift(title, 19)}"])
    else:
        if args.key is None:
            parser.error("укажите --key")
        # шифрование — сдвиг вперёд, расшифрование — сдвиг назад на тот же ключ
        sign = 1 if args.mode == "encrypt" else -1
        rows = [f"Ключ {args.key}: {shift(input('Текст: '), sign * args.key)}"]
    result = "\n".join(rows) + "\n"
    # decrypt дописывает в конец файла, чтобы расшифровки копились, остальные режимы перезаписывают файл
    with args.output.open("a" if args.mode == "decrypt" else "w", encoding="utf-8") as file:
        file.write(result)
    print(result, end="")


if __name__ == "__main__":
    main()
