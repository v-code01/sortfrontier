from srt import (
    classify_error,
    frontier,
    gen_lists,
    is_sorted_exact,
    multiset_preserved,
    parse_nums,
)


def test_gen_lists_deterministic_and_length():
    a = gen_lists(5, 4, seed=1)
    b = gen_lists(5, 4, seed=1)
    assert a == b                          # deterministic for a fixed seed
    assert len(a) == 4
    for lst in a:
        assert len(lst) == 5
        assert all(1 <= x <= 99 for x in lst)


def test_gen_lists_length_independent_streams():
    assert gen_lists(3, 4, seed=1) != gen_lists(8, 4, seed=1)[:4]


def test_parse_nums_last_line():
    assert parse_nums("3 5 9") == [3, 5, 9]
    assert parse_nums("work...\nfinal: 1 2 3 4") == [1, 2, 3, 4]
    assert parse_nums("commas 1, 2, 3") == [1, 2, 3]
    assert parse_nums("no numbers") == []


def test_is_sorted_exact():
    assert is_sorted_exact([1, 2, 3], [3, 1, 2]) is True
    assert is_sorted_exact([1, 3, 2], [3, 1, 2]) is False
    assert is_sorted_exact([1, 2], [3, 1, 2]) is False    # dropped an element


def test_multiset_preserved():
    assert multiset_preserved([3, 1, 2], [1, 2, 3]) is True     # same numbers, any order
    assert multiset_preserved([1, 2, 2], [1, 2, 3]) is False    # 3 replaced by a 2
    assert multiset_preserved([1, 2], [1, 2, 3]) is False       # dropped one


def test_classify_error():
    assert classify_error([1, 2, 3], [3, 2, 1]) == "correct"    # exactly sorted
    assert classify_error([3, 2, 1], [3, 2, 1]) == "order"      # right numbers, wrong order
    assert classify_error([1, 2], [3, 2, 1]) == "set"           # multiset changed


def test_frontier_contiguous():
    assert frontier({3: 1.0, 5: 0.8, 8: 0.3, 12: 0.1}, 0.5) == 5
    assert frontier({3: 0.4}, 0.5) == 0
    assert frontier({}, 0.5) == 0
