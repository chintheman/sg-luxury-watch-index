"""Each watch counted once, and dials that price apart published apart.

Both guard the same failure: a believable fair range that describes the wrong
thing. Reposts let the dealer who posts most often set the price, and one
reference number can cover two dials thousands of dollars apart.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "parser"))
sys.path.insert(0, str(ROOT / "index"))

from attributes import extract_attributes  # noqa: E402
from dedupe import build_groups  # noqa: E402
from references import dial_of, one_per_watch, price_block, split_dials  # noqa: E402


def post(id, price, date="2026-11-01", stock=None, dial=None, nick=None, year=None, channel="a"):
    return {"id": id, "channel": channel, "brand": "Rolex", "ref": "126500LN", "price": price,
            "date": date, "stock_code": stock,
            "attrs": {"dial_colour": dial, "dial_nickname": nick, "year": year}}


def watches(posts):
    return {p["id"]: i for i, g in enumerate(build_groups(posts)) for p in g}


def block(posts):
    return price_block(posts, posts, watches(posts))


def many(start, n, price, **kw):
    """n different watches, one post each, at prices stepping up by 100."""
    return [post(start + i, price + 100 * i, stock=f"S{start + i}", **kw) for i in range(n)]


# ── One watch, one price ──

def test_a_watch_reposted_daily_does_not_set_the_price():
    loud = [post(i, 50000, f"2026-11-{i:02d}", "Z1") for i in range(1, 21)]
    quiet = [post(101, 38000, stock="Z2"), post(102, 39000, stock="Z3")]
    b = block(loud + quiet)
    assert b["n_watches"] == 3
    assert b["median"] == 39000, "twenty posts of one watch outvoted two other watches"


def test_the_newest_asking_price_is_the_one_used():
    b = block([post(1, 20000, "2026-10-01", "Z1"), post(2, 18500, "2026-11-10", "Z1")])
    assert (b["n_watches"], b["low"], b["high"]) == (1, 18500, 18500)


def test_an_unknown_listing_stands_for_itself():
    assert len(one_per_watch([post(1, 100), post(2, 100)], {})) == 2


def test_a_month_needs_three_watches_not_three_posts():
    reposts = [post(i, 20000, f"2026-11-{i:02d}", "Z1") for i in range(1, 6)]
    assert block(reposts)["monthly"] == []
    assert block(many(1, 3, 20000))["monthly"] == [{"month": "2026-11", "median": 20100, "n": 3}]


def test_year_is_kept_when_a_repost_drops_it():
    posts = []
    for i in range(3):
        posts += [post(10 * i + 1, 20000, "2026-11-01", f"Z{i}", year=2022),
                  post(10 * i + 2, 20000, "2026-11-08", f"Z{i}")]
    assert block(posts)["by_year"] == [{"year": 2022, "median": 20000, "n": 3}]


def test_latest_lists_different_watches_newest_first():
    posts = [post(1, 1000, "2026-11-01", "A1"), post(2, 2000, "2026-11-02", "B1"),
             post(3, 2000, "2026-11-09", "B1"), post(4, 3000, "2026-11-05", "C1"),
             post(5, 4000, "2026-10-01", "D1")]
    assert [x["price"] for x in block(posts)["latest"]] == [2000, 3000, 1000]


# ── Which dial a watch has ──

def test_dial_words_that_mean_the_same_colour():
    assert dial_of([post(1, 1, dial="gray")]) == "grey"
    assert dial_of([post(1, 1, dial="slate")]) == "grey"
    assert dial_of([post(1, 1, dial="Mother  of Pearl")]) == "mother of pearl"


def test_a_dial_name_beats_the_colour_word():
    assert dial_of([post(1, 1, dial="blue", nick="Ice Blue")]) == "ice blue"
    assert dial_of([post(1, 1, nick="Panda")]) == "white"


def test_bezel_names_are_not_dials():
    assert dial_of([post(1, 1, nick="Pepsi")]) is None


def test_dial_is_read_from_any_post_of_the_watch():
    assert dial_of([post(1, 1, dial="white"), post(2, 1)]) == "white"


def test_dial_written_as_a_label_is_read():
    assert extract_attributes("Rolex Daytona 126500LN\nDial: White")["dial_colour"] == "white"
    assert extract_attributes("Dial colour - sunburst blue")["dial_colour"] == "blue"
    assert extract_attributes("Black dial. Dial: White")["dial_colour"] == "black"
    assert extract_attributes("Dial in great shape, black strap")["dial_colour"] is None


# ── Splitting ──

def test_dials_that_price_apart_are_published_apart():
    posts = many(1, 6, 47000, dial="white") + many(50, 6, 38000, dial="black")
    out = {d["dial"]: d for d in split_dials(posts, posts, watches(posts))}
    assert set(out) == {"white", "black"}
    assert out["white"]["median"] == 47250
    assert out["black"]["median"] == 38250


def test_the_rest_keeps_every_watch_that_never_named_its_dial():
    posts = (many(1, 6, 20700, dial="turquoise") + many(50, 6, 13700, dial="black")
             + many(90, 4, 13600))
    out = {d["dial"]: d["n_watches"] for d in split_dials(posts, posts, watches(posts))}
    assert out["turquoise"] == 6
    assert sum(out.values()) == 16


def test_dials_at_the_same_price_are_not_split():
    posts = many(1, 6, 19000, dial="white") + many(50, 6, 19100, dial="black")
    assert split_dials(posts, posts, watches(posts)) == []


def test_four_watches_are_too_few_to_split_on():
    posts = many(1, 4, 47000, dial="white") + many(50, 8, 38000, dial="black")
    assert split_dials(posts, posts, watches(posts)) == []


def test_reposts_cannot_earn_a_dial_its_own_price():
    posts = [post(i, 47000, f"2026-11-{i:02d}", "Z1", dial="white") for i in range(1, 15)]
    posts += many(50, 8, 38000, dial="black")
    assert split_dials(posts, posts, watches(posts)) == []
