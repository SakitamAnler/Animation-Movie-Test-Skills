# Collection tests

Tests that cover the whole skill collection rather than a single module.

Run from the collection root with Python 3.10+ (no extra dependencies):

```sh
python -m unittest discover -s tests -v
```

Module-specific tests live next to each skill:

```sh
python -m unittest discover -s skills/live2d/tests -v
python -m unittest discover -s skills/flashcard/tests -v
```
