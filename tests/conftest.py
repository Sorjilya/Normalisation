import itertools
import random

import pytest

from fdtool import FD, Schema
from fdtool.generate import random_schema


def schemas_random(n=150, max_attrs=7):
    out = []
    for seed in range(n):
        rng = random.Random(seed)
        na = rng.randint(3, max_attrs)
        nf = rng.randint(1, 7)
        out.append(random_schema(na, nf, seed=seed))
    return out


RANDOM_SCHEMAS = schemas_random()


@pytest.fixture(params=RANDOM_SCHEMAS, ids=lambda s: s.name)
def rnd(request):
    return request.param


def S(attrs, *fds, name="R"):
    return Schema.make(attrs, list(fds), name)


ABC = S("ABC", "AB -> C", "C -> B")
