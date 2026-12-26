import pytest

from cousin import papers


def test_quote_is_found_with_its_line():
    assert papers.find_quote("gym-contract", "end this agreement at any time with 30 days' written notice") == 43


def test_quote_may_run_over_a_line_break():
    quote = "A sleeping member may end this agreement with 7 days' written notice instead of 30."
    assert papers.find_quote("gym-contract", quote) == 45


@pytest.mark.parametrize("quote", ["with 5 days' written notice", "sleeping members may leave at once", "gym", ""])
def test_wrong_or_tiny_quotes_are_refused(quote):
    assert papers.find_quote("gym-contract", quote) is None


def test_every_line_with_words_can_be_quoted():
    for paper in papers.names():
        for n, line in enumerate(papers.read(paper), 1):
            if len(line.strip()) > 30:
                assert papers.find_quote(paper, line) is not None, (paper, n)


def test_unknown_paper_names_the_real_ones():
    with pytest.raises(ValueError, match="gym-contract"):
        papers.read("../../.env")


def test_the_helpful_clause_is_its_own_piece():
    sleeping = [p for p in papers.pieces("gym-contract") if "sleeping member" in p["text"]]
    assert len(sleeping) == 1 and sleeping[0]["line"] == 45
    assert "Ending The Membership" in sleeping[0]["text"]
