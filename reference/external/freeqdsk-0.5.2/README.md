# FreeQDSK external fixture

`test_2.geqdsk` is copied byte-for-byte from
`freeqdsk-0.5.2/tests/data/geqdsk/test_2.geqdsk` in the FreeQDSK 0.5.2 source
distribution published on PyPI.  The source-distribution SHA-256 is
`7b40430f8368a9ac130d441d43aa50944b4165c8c44fc49b752836bd8e822b4b` and the
fixture SHA-256 is
`ed1b332fe2073f7ee8b63ea680904eab55901418de0f5e521c59bd0c12a86abd`.

FreeQDSK describes this fixture as derived from a real G-EQDSK file with its
data randomised.  It is suitable only for format/parser testing and must not be
used for physics.  It is deliberately retained because its non-square
`(NW,NH)=(69,175)` grid detects R/Z transposition.  `LICENSE.FreeQDSK` is the
MIT license shipped in the same source distribution.

Acquisition command:

```text
python -m pip download --no-deps --no-binary=:all: freeqdsk==0.5.2
```

Source: https://pypi.org/project/freeqdsk/0.5.2/
