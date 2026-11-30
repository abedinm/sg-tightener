"""An account's flow-log read runs in a process of its own, so the console keeps answering pages while many
accounts are read (24 reads in its own process held its interpreter lock, and a page took a minute)."""

import threading

import boto3
import pytest

import sg_console
import sg_review


def _sess():
    return sg_review.SafeSession(boto3.Session(aws_access_key_id="AKIDTEST", aws_secret_access_key="x",
                                               aws_session_token="t", region_name="eu-west-1"))


def test_the_read_runs_in_its_own_process_and_saves_the_account():
    assert sg_console._frozen(_sess()) == ("AKIDTEST", "x", "t")
    got = sg_console.read_slices("111122223333", "Test", _sess(), [], 1, 1_800_000_000.0, threading.Event())
    assert got["done"] == 0 and got["bytes"] == 0
    doc = sg_review.load("111122223333")
    assert doc and doc["reads"] and doc["reads"][-1]["days"] == 1, "the read in the other process saved it"


def test_a_read_that_fails_in_its_process_fails_here():
    with pytest.raises(RuntimeError):
        sg_console.read_slices("111122224444", "Test", _sess(), [("eu-west-1",)], 1, 1_800_000_000.0, threading.Event())


def test_a_session_without_credentials_reads_here():
    class Fake:
        def get_credentials(self):
            return None

    assert sg_console._frozen(Fake()) is None
    assert sg_console._frozen(object()) is None
