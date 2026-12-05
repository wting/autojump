# -*- coding: utf-8 -*-
import errno
import os
import subprocess

import pytest


@pytest.mark.skipif(os.name != 'posix', reason='requires POSIX shell wrappers')
@pytest.mark.parametrize('shell', ['bash', 'zsh', 'fish'])
def test_jo_opens_freebsd_directory(shell, tmpdir):
    target = tmpdir.mkdir('directory with spaces')
    bindir = tmpdir.mkdir('bin')
    data = tmpdir.mkdir('data')
    data.mkdir('autojump')
    for name, command in [('autojump', 'echo "$TARGET"'),
                          ('xdg-open', 'printf "<%s>\\n" "$@"')]:
        script = bindir.join(name)
        script.write('#!/bin/sh\n' + command + '\n')
        script.chmod(0o755)

    env = dict(os.environ, HOME=str(tmpdir), XDG_CONFIG_HOME=str(tmpdir),
               XDG_DATA_HOME=str(data),
               TARGET=str(target), PATH=str(bindir) + os.pathsep + os.environ['PATH'])
    set_os = 'set -gx OSTYPE freebsd15.0' if shell == 'fish' else 'OSTYPE=freebsd15.0'
    command = 'source bin/autojump.%s; %s; jo target' % (shell, set_os)
    try:
        proc = subprocess.Popen([shell, '-c', command], env=env,
                                stdout=subprocess.PIPE)
    except OSError as err:
        if err.errno == errno.ENOENT:
            pytest.skip('%s is unavailable' % shell)
        raise
    stdout, _ = proc.communicate()
    assert proc.returncode == 0
    assert stdout.decode().splitlines() == ['<%s>' % target]
