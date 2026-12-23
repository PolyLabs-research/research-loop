"""Small deterministic systems with one size, N, and one outcome.

    python machines.py SYSTEM N [CAP]        one measurement, by running the system

On a ring of N cells, one of them started at 1 and the rest at 0, the outcome is the length of
the cycle of states the ring ends in:

    ring2 ring3 ring5 ring7     every cell becomes the sum of its two neighbours, modulo 2, 3, 5, 7
    trio2 trio3                 the sum of itself and its two neighbours, modulo 2 or 3
    rule30 rule45 rule54        Wolfram's elementary rules of those numbers, which are not sums
    rule106 rule110

Other systems:

    digits10 digits12 digits15  long division of 1 by N in that base: the length of the block
                                of digits that repeats
    fibonacci                   the Fibonacci numbers modulo N: after how many they repeat
    collatz                     halve an even number, take an odd one to 3 N + 1: the steps from
                                N down to 1
    totient                     how many of 1 to N have no factor in common with N, by counting

Everything is run, nothing is looked up: a system is stepped until a state comes back (Brent's
method, so only two states are kept). A run that has not finished within `cap` steps gives None,
as an experiment that ran out of time does.
"""

from __future__ import annotations

import sys

CAP = 4_000_000


def brent(step, start, cap):
    """The length of the cycle that start, step(start), ... ends in, or None within `cap`."""
    power = length = 1
    slow, fast = start, step(start)
    for _ in range(cap):
        if slow == fast:
            return length
        if power == length:
            slow, power, length = fast, power * 2, 0
        fast = step(fast)
        length += 1
    return None


def ring2(n):
    mask = (1 << n) - 1

    def step(s):
        left = ((s << 1) | (s >> (n - 1))) & mask
        right = (s >> 1) | ((s & 1) << (n - 1))
        return left ^ right

    return step, 1


def elementary(rule):
    """rule(a, b, c, mask) on whole rows of bits: the left neighbours, the cells, the right."""

    def make(n):
        mask = (1 << n) - 1

        def step(s):
            left = ((s << 1) | (s >> (n - 1))) & mask
            right = (s >> 1) | ((s & 1) << (n - 1))
            return rule(left, s, right, mask)

        return step, 1

    return make


def sums(p, itself=False):
    """The sum of a cell's two neighbours, and of itself, modulo p (at most 7): a row is one
    whole number with six bits for each cell, so that a step is a few operations on it."""
    width = 6

    def make(n):
        total = n * width
        mask, ones = (1 << total) - 1, sum(1 << (i * width) for i in range(n))
        lift, top = (32 - p) * ones, width - 1

        def reduce(t):  # take p from every cell that holds p or more
            return t - p * (((t + lift) >> top) & ones)

        def step(s):
            left = ((s << width) | (s >> (total - width))) & mask
            right = (s >> width) | ((s << (total - width)) & mask)
            t = reduce(left + right)
            return reduce(t + s) if itself else t

        return step, 1

    return make


def digits(base):
    def make(n):
        return (lambda r: r * base % n), 1 % n

    return make


def fibonacci(n):
    return (lambda s: (s[1], (s[0] + s[1]) % n)), (0, 1 % n)


def collatz(n, cap):
    steps = 0
    while n != 1:
        if steps >= cap:
            return None
        n, steps = (n // 2 if n % 2 == 0 else 3 * n + 1), steps + 1
    return steps


def totient(n, cap):
    from math import gcd

    return sum(gcd(i, n) == 1 for i in range(1, n + 1))


COUNTS = {"collatz": collatz, "totient": totient}
SYSTEMS = {
    "ring2": ring2,
    "ring3": sums(3),
    "ring5": sums(5),
    "ring7": sums(7),
    "trio2": elementary(lambda a, b, c, m: a ^ b ^ c),
    "trio3": sums(3, itself=True),
    "rule30": elementary(lambda a, b, c, m: a ^ (b | c)),
    "rule45": elementary(lambda a, b, c, m: a ^ (b | (c ^ m))),
    "rule106": elementary(lambda a, b, c, m: (a & b) ^ c),
    "rule110": elementary(lambda a, b, c, m: (b | c) ^ (a & b & c)),
    "rule54": elementary(lambda a, b, c, m: (a | c) ^ b),
    "digits10": digits(10),
    "digits12": digits(12),
    "digits15": digits(15),
    "fibonacci": fibonacci,
}


def measure(system, n, cap=CAP):
    if system in COUNTS:
        return COUNTS[system](n, cap)
    step, start = SYSTEMS[system](n)
    return brent(step, start, cap)


if __name__ == "__main__":
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else CAP
    print(measure(sys.argv[1], int(sys.argv[2]), cap))
