"""Command-line parsing and core/load pairing."""
import pytest

import cpu_load_generator as clg


@pytest.fixture(autouse=True)
def eight_cores(monkeypatch):
    monkeypatch.setattr(clg, '_available_cores', lambda: list(range(8)))


def pairs(args):
    return clg._parse_args(args.split())[0]


@pytest.mark.parametrize('args, expected', [
    ('-l 0.65 -c 0 -c 1 -c 5', [(0, 0.65), (1, 0.65), (5, 0.65)]),
    ('-l 0.65 -c 0 1 5', [(0, 0.65), (1, 0.65), (5, 0.65)]),
    ('-c 0 -c 3 -l 0.55 -l 0.12', [(0, 0.55), (3, 0.12)]),
    ('-c 3 0 -l 0.55 0.12', [(3, 0.55), (0, 0.12)]),
    ('-c 1 1 2 -l 0.3', [(1, 0.3), (2, 0.3)]),
    ('-c 1 1 2 -l 0.1 0.1 0.9', [(1, 0.1), (2, 0.9)]),
    ('-c 4', [(4, 0.2)]),
    ('', [(c, 0.2) for c in range(8)]),
])
def test_core_load_pairs(args, expected):
    assert pairs(args) == expected


@pytest.mark.parametrize('args', [
    '-c 9', '-l 1.5', '-c 0 -s 0', '-c 0 -s -1', '-c 0 1 2 -l 0.1 0.2',
    '-c 1 1 -l 0.1 0.9', '-c 0 --plot',
])
def test_invalid_arguments_exit(args):
    with pytest.raises(SystemExit) as error:
        pairs(args)
    assert error.value.code not in (0, None)


def test_plot_without_matplotlib_explains_what_to_install(monkeypatch):
    monkeypatch.setattr(clg.importlib.util, 'find_spec', lambda name: None)
    with pytest.raises(SystemExit, match='requires matplotlib'):
        pairs('-c 0 -d 1 --plot')
