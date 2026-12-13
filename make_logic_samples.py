"""Creates samples/L01..L07 and samples/logic_ground_truth.json (run once)."""
import json
import os

SAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
os.makedirs(SAMPLES, exist_ok=True)

PROGRAMS = {
    "L01_average.py": (
        "def average(numbers):\n"
        "    return sum(numbers) / (len(numbers) + 1)\n"
        "\n"
        "print(average([2, 4, 6]))\n"
    ),
    "L02_largest.py": (
        "def largest(numbers):\n"
        "    best = numbers[0]\n"
        "    for n in numbers:\n"
        "        if n < best:\n"
        "            best = n\n"
        "    return best\n"
        "\n"
        "print(largest([3, 9, 4]))\n"
    ),
    "L03_leap_year.py": (
        "def is_leap(year):\n"
        "    return year % 4 == 0 and year % 100 != 0\n"
        "\n"
        "print(is_leap(2000))\n"
    ),
    "L04_factorial.py": (
        "def factorial(n):\n"
        "    result = 1\n"
        "    for i in range(1, n):\n"
        "        result *= i\n"
        "    return result\n"
        "\n"
        "print(factorial(5))\n"
    ),
    "L05_last_item.py": (
        "def last_item(items):\n"
        "    return items[len(items)]\n"
        "\n"
        "print(last_item([1, 2, 3]))\n"
    ),
    "L06_even_ok.py": (
        "def is_even(n):\n"
        "    return n % 2 == 0\n"
        "\n"
        "print(is_even(4))\n"
        "print(is_even(7))\n"
    ),
    "L07_syntax.py": (
        "def greet(name)\n"
        "    return 'Hello ' + name\n"
        "\n"
        "print(greet('Sara'))\n"
    ),
}

# bugs = list of real bugs (empty list = code is correct)
GROUND_TRUTH = {
    "L01_average.py": {
        "intent": "average(numbers) should return the arithmetic mean of the list.",
        "bugs": [{"category": "logic", "line": 2}],
    },
    "L02_largest.py": {
        "intent": "largest(numbers) should return the biggest number in the list.",
        "bugs": [{"category": "logic", "line": 4}],
    },
    "L03_leap_year.py": {
        "intent": "is_leap(year) should follow the real leap year rules, so 2000 is a leap year.",
        "bugs": [{"category": "logic", "line": 2}],
    },
    "L04_factorial.py": {
        "intent": "factorial(n) should return n! so factorial(5) is 120.",
        "bugs": [{"category": "logic", "line": 3}],
    },
    "L05_last_item.py": {
        "intent": "last_item(items) should return the last element of the list.",
        "bugs": [{"category": "runtime", "line": 2}],
    },
    "L06_even_ok.py": {
        "intent": "is_even(n) should return True for even numbers and False for odd numbers.",
        "bugs": [],
    },
    "L07_syntax.py": {
        "intent": "greet(name) should return a greeting with the name.",
        "bugs": [{"category": "syntax", "line": 1}],
    },
}

for name, code in PROGRAMS.items():
    with open(os.path.join(SAMPLES, name), "w", encoding="utf-8") as f:
        f.write(code)

with open(os.path.join(SAMPLES, "logic_ground_truth.json"), "w", encoding="utf-8") as f:
    json.dump(GROUND_TRUTH, f, indent=2)

print(f"Created {len(PROGRAMS)} sample programs and logic_ground_truth.json in samples/")