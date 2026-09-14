#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os
import sys
import tempfile

import pytest

sys.path.append(os.path.join(os.getcwd(), 'bin'))  # noqa
from importlib.machinery import SourceFileLoader
from autojump_data import Entry

aj = SourceFileLoader(
    'autojump_main',
    os.path.join(os.getcwd(), 'bin', 'autojump'),
).load_module()


def test_ith_path_or_dot_returns_path():
    entries = [Entry('/a', 10), Entry('/b', 9)]
    assert aj.ith_path_or_dot(1, entries) == '/a'
    assert aj.ith_path_or_dot(2, entries) == '/b'


def test_ith_path_or_dot_missing_returns_dot():
    # Only an empty match list used to AttributeError; out-of-range with
    # some matches still returns the last item within take(i, ...).
    assert aj.ith_path_or_dot(1, []) == '.'
    assert aj.ith_path_or_dot(3, [Entry('/a', 10)]) == '/a'


def test_literal_path_prefers_dir_ending_with_tab_separator(tmp_path, monkeypatch):
    # Reproduce #727: j 000_play__ must not strip "__" and jump to 000_play.
    play = tmp_path / '000_play'
    play_us = tmp_path / '000_play__'
    play.mkdir()
    play_us.mkdir()
    monkeypatch.chdir(tmp_path / '..' if False else tmp_path)
    # cwd is tmp_path; put entries as children so neither is cwd
    other = tmp_path / 'cwd_anchor'
    other.mkdir()
    monkeypatch.chdir(other)

    entries = [
        Entry(str(play), 50),
        Entry(str(play_us), 10),
    ]
    needles = ['000_play__']
    got = aj.literal_path_for_tab_separator_needle(needles, entries)
    assert got == str(play_us)


def test_literal_path_none_when_only_stripped_name_exists(tmp_path, monkeypatch):
    play = tmp_path / '000_play'
    play.mkdir()
    monkeypatch.chdir(tmp_path)
    # use a nested cwd so play is not cwd
    nest = tmp_path / 'nest'
    nest.mkdir()
    monkeypatch.chdir(nest)

    entries = [Entry(str(play), 50)]
    assert aj.literal_path_for_tab_separator_needle(['000_play__'], entries) is None


def test_literal_path_none_without_trailing_separator():
    entries = [Entry('/tmp/foo', 10)]
    assert aj.literal_path_for_tab_separator_needle(['foo'], entries) is None


def test_end_to_end_no_attributeerror_on_missing_tab_match(tmp_path, monkeypatch):
    """j all__ with no matches must return '.' instead of AttributeError (#669/#727)."""
    data_home = tmp_path / 'xdg'
    aj_home = data_home / 'autojump'
    aj_home.mkdir(parents=True)
    (aj_home / 'autojump.txt').write_text('10.0\t%s\n' % (tmp_path / 'other'))
    (tmp_path / 'other').mkdir()
    monkeypatch.setenv('AUTOJUMP_SOURCED', '1')
    monkeypatch.setenv('XDG_DATA_HOME', str(data_home))
    monkeypatch.chdir(tmp_path)

    # Build args like parse_arguments would for `autojump all__`
    class Args(object):
        add = None
        complete = False
        decrease = None
        increase = None
        purge = False
        stat = False
        directory = ['all__']

    # Capture print_local output
    printed = []

    def capture(path):
        printed.append(path)

    monkeypatch.setattr(aj, 'print_local', capture)
    rc = aj.main(Args())
    assert rc == 0
    assert printed == ['.']


def test_end_to_end_jump_to_dir_with_trailing_underscores(tmp_path, monkeypatch):
    data_home = tmp_path / 'xdg'
    aj_home = data_home / 'autojump'
    aj_home.mkdir(parents=True)
    target = tmp_path / '000_play__'
    decoy = tmp_path / '000_play'
    target.mkdir()
    decoy.mkdir()
    (aj_home / 'autojump.txt').write_text(
        '50.0\t%s\n10.0\t%s\n' % (decoy, target),
    )
    monkeypatch.setenv('AUTOJUMP_SOURCED', '1')
    monkeypatch.setenv('XDG_DATA_HOME', str(data_home))
    monkeypatch.chdir(tmp_path / '000_play')  # not the target

    class Args(object):
        add = None
        complete = False
        decrease = None
        increase = None
        purge = False
        stat = False
        directory = ['000_play__']

    printed = []
    monkeypatch.setattr(aj, 'print_local', lambda p: printed.append(p))
    rc = aj.main(Args())
    assert rc == 0
    assert printed == [str(target)]
