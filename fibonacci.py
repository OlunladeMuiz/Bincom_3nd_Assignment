MAX_N = 100_000


def generate_fibonacci(n):
    """
    Generate the first n terms of the Fibonacci sequence.
    Returns a list of integers.
    """
    if isinstance(n, bool):
        raise TypeError("n must be an int, not bool")
    if not isinstance(n, int):
        raise TypeError("n must be an int")
    if n < 0:
        raise ValueError("n cannot be negative")
    if n > MAX_N:
        raise ValueError(f"n cannot exceed {MAX_N}")

    if n == 0:
        return []

    sequence = [0, 1]
    while len(sequence) < n:
        next_val = sequence[-1] + sequence[-2]
        sequence.append(next_val)

    return sequence[:n]