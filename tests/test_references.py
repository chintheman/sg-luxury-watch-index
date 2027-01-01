"""Per-reference price cards — the properties a published card must hold.

A card makes a direct claim to a buyer ("fair asking is X to Y"), so the
failure mode that matters is not a crash but a plausible, confidently-rendered,
wrong number. These assert against the real generated references.json for the
same reason the v3 index tests do.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "parser"))
sys.path.insert(0, str(ROOT / "index"))

REFS = ROOT / "data" / "references.json"


@pytest.fixture(scope="module")
def refs():
    if not REFS.exists():
        pytest.skip("no built references.json")
    return json.loads(REFS.read_text())


@pytest.fixture(scope="module")
def cards(refs):
    return refs["references"]


# ── The fair range is the product. It must be internally coherent. ──

def test_fair_range_contains_the_median(cards):
    for c in cards:
        assert c["fair_low"] <= c["median"] <= c["fair_high"], c["slug"]


def test_fair_range_sits_inside_the_observed_range(cards):
    for c in cards:
        assert c["low"] <= c["fair_low"], c["slug"]
        assert c["fair_high"] <= c["high"], c["slug"]


def test_every_card_states_its_sample_size(cards):
    """A range without an n is a claim with no evidence attached."""
    for c in cards:
        assert c["n_recent"] >= 10, c["slug"]
        assert c["n_total"] >= c["n_recent"], c["slug"]
        assert c["window_days"] > 0


def test_confidence_tier_matches_the_sample(cards):
    for c in cards:
        expected = "full" if c["n_recent"] >= 20 and c["n_watches"] >= 10 else "limited"
        assert c["confidence"] == expected, c["slug"]


# ── Identity ──

def test_slugs_are_unique_and_url_safe(cards):
    import re
    slugs = [c["slug"] for c in cards]
    assert len(slugs) == len(set(slugs)), "duplicate slugs would collide as URLs"
    for s in slugs:
        assert re.fullmatch(r"[a-z0-9-]+", s), s


def test_slug_is_brand_prefixed(cards):
    """Bare references collide: 9 reference tokens in this corpus are claimed
    by more than one brand."""
    for c in cards:
        assert c["slug"].startswith(c["brand"].lower().split()[0].strip("&.")), c["slug"]


def test_no_card_is_built_on_a_fabricated_reference(cards):
    """Bare 3-digit 'references' were digit runs lifted out of the price."""
    from filter import is_junk_ref
    for c in cards:
        assert not is_junk_ref(c["ref"]), c["slug"]


# ── Thin data is withheld, not smoothed over ──

def test_monthly_points_are_never_built_on_one_listing(cards):
    for c in cards:
        for m in c["monthly"]:
            assert m["n"] >= 3, f"{c['slug']} {m['month']}"


def test_year_breakdown_is_never_built_on_one_listing(cards):
    for c in cards:
        for y in c["by_year"]:
            assert y["n"] >= 3, f"{c['slug']} {y['year']}"


def test_time_to_sell_is_omitted_rather_than_published_thin(cards):
    for c in cards:
        if c["time_to_sell"] is None:
            continue
        assert c["time_to_sell"]["n"] >= 3, c["slug"]
        assert c["time_to_sell"]["n"] == c["sales_observed"], c["slug"]


# ── Specs are consensus, and say how strong the consensus is ──

def test_specs_carry_their_backing_counts(cards):
    """For Rolex 126334 the parser reads one fixed material as two-tone (107),
    steel (15), white gold (9) and null (39). Publishing the mode is fine;
    publishing it without saying how thin the agreement is, is not."""
    for c in cards:
        for name, s in (c["specs"] or {}).items():
            assert s["n"] >= 1, f"{c['slug']}.{name}"
            assert s["n"] <= s["of"], f"{c['slug']}.{name}"
            assert s["value"] not in (None, ""), f"{c['slug']}.{name}"


def test_absent_specs_are_omitted_not_guessed(cards):
    """None means 'not stated', never 'no'. An unstated field must be missing
    from specs entirely rather than present with a falsy value."""
    for c in cards:
        for name, s in (c["specs"] or {}).items():
            assert s is not None, f"{c['slug']}.{name}"


# ── Coverage is declared, not implied ──

def test_coverage_is_published_and_consistent(refs, cards):
    cov = refs["coverage"]
    assert cov["references_published"] == len(cards)
    assert cov["full_confidence"] + cov["limited_confidence"] == len(cards)
    assert sum(cov["by_brand"].values()) == len(cards)


def test_caveat_states_the_two_things_that_could_mislead(refs):
    """Asking-not-sold, and that coverage is concentrated rather than a market
    sample. Both were live misreadings on the previous page."""
    c = refs["caveat"].lower()
    assert "asking" in c and "not transacted" in c or "asking prices" in c
    assert "rolex" in c


def test_sorted_by_confidence(cards):
    ns = [c["n_recent"] for c in cards]
    assert ns == sorted(ns, reverse=True)


# ── Reference families ─────────────────────────────────────────────────────
# Audemars Piguet is the third-biggest brand here (268 priced listings) and
# produced zero cards, because 15510ST.OO.1320ST.06 names one dial on one
# bracelet and its 118 references had a busiest of 7. Grouping at model +
# case metal recovers it.

def test_family_grouping_only_applies_to_structured_references():
    from references import ref_family
    # Variant is encoded in the reference — strip it.
    assert ref_family("Audemars Piguet", "15510ST.OO.1320ST.06") == "15510ST"
    assert ref_family("Omega", "310.32.42.50.02.001") == "310.32.42.50"
    assert ref_family("Hublot", "411.NM.1170.RX") == "411.NM"
    # No variant structure to strip — these must stay whole rather than be
    # truncated into something that merges unrelated watches.
    assert ref_family("Cartier", "WSSA0062") is None
    assert ref_family("Patek Philippe", "5711") is None
    assert ref_family("Panerai", "PAM01312") is None
    assert ref_family("Rolex", "126710BLNR") is None
    # A family identical to the reference is not a family.
    assert ref_family("Audemars Piguet", "15510ST") is None


def test_cards_declare_their_grain(cards):
    for c in cards:
        assert c["grain"] in ("reference", "family", "model"), c["slug"]
        if c["grain"] in ("family", "model"):
            assert c["variants"] >= 1, c["slug"]
        else:
            assert c["variants"] == 0, c["slug"]


def test_grouped_cards_are_coherent(cards):
    """A wide spread on a real reference is a fact about the market and is
    published with a warning. On a group WE built it means our own grouping is
    wrong — Hublot 542.NX came out spanning $6,350-$19,900 — so it must not
    ship at all."""
    for c in cards:
        if c["grain"] in ("family", "model"):
            assert not c["wide_spread"], f"{c['slug']} is an incoherent {c['grain']} group"


def test_model_cards_are_never_leftovers(cards):
    """Assignment is most-specific-wins, so if a brand already prices its
    references individually the model card inherits only what was too thin to
    stand alone. For Rolex that tail is platinum and rare-dial Daytonas, which
    is not the Daytona anyone is shopping for. Such cards must be dropped.

    Comparison is normalised: the reference cards agreed on "GMT Master" while
    the model card came out "GMT-Master", and a plain compare let it through."""
    import re
    def key(brand, model):
        return (brand, re.sub(r"[^a-z0-9]", "", (model or "").lower()))
    priced = {key(c["brand"], c["model"]) for c in cards
              if c["grain"] in ("reference", "family") and c.get("model")}
    for c in cards:
        if c["grain"] == "model":
            assert key(c["brand"], c["model"]) not in priced, (
                f"{c['slug']} is a leftovers card — {c['brand']} already prices "
                f"that model at reference level")


def test_model_cards_carry_the_model_name_as_their_ref(cards):
    for c in cards:
        if c["grain"] == "model":
            assert c["ref"] == c["model"], c["slug"]


def test_a_listing_is_never_counted_in_two_cards(refs, cards):
    """Assignment is most-specific-publishable-wins, mirroring index_engine's
    _unit(). If a family also swept up listings that already have their own
    exact-reference card, the same watch would sit inside two different fair
    ranges and the totals would exceed the corpus."""
    published = sum(c["n_total"] for c in cards)
    assert published <= refs["coverage"]["listings_with_a_reference"], (
        f"{published} listings across cards exceeds the "
        f"{refs['coverage']['listings_with_a_reference']} that carry a reference"
    )
