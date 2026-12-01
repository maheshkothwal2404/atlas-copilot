import pytest

from atlas.exceptions import ValidationError
from atlas.models import Answer


def test_create_answer():
    answer = Answer(
        answer_id="ANS001",
        question="How to reset password?",
        response="Click Forgot Password.",
        citations=("DOC001",),
    )

    assert answer.answer_id == "ANS001"
    assert answer.question == "How to reset password?"
    assert answer.citations == ("DOC001",)


def test_answer_empty_id():
    with pytest.raises(ValidationError):
        Answer(
            answer_id="",
            question="How to reset password?",
            response="Click Forgot Password.",
        )


def test_answer_empty_question():
    with pytest.raises(ValidationError):
        Answer(
            answer_id="ANS001",
            question="",
            response="Click Forgot Password.",
        )


def test_answer_empty_response():
    with pytest.raises(ValidationError):
        Answer(
            answer_id="ANS001",
            question="How to reset password?",
            response="",
        )


def test_answer_empty_citation():
    with pytest.raises(ValidationError):
        Answer(
            answer_id="ANS001",
            question="How to reset password?",
            response="Click Forgot Password.",
            citations=("",),
        )
