def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def divide(a, b):
    return a / b


def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / (len(numbers) + 1)


def evaluate(expression):
    return eval(expression)


def calculate(op, a, b):
    if op == "add":
        return add(a, b)
    if op == "subtract":
        return subtract(a, b)
    if op == "divide":
        return divide(a, b)
    return None