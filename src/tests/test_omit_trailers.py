import pytest
import os
import b4
import b4.ez
import b4.command
from typing import Any, Dict, Generator, List, Optional, Tuple

@pytest.fixture(scope="function")
def prepdir(gitdir: str) -> Generator[str, None, None]:
    b4.MAIN_CONFIG.update({'prep-cover-strategy': 'branch-description'})
    parser = b4.command.setup_parser()
    b4args = ['--no-stdin', '--no-interactive', '--offline-mode', 'prep', '-n', 'pytest']
    cmdargs = parser.parse_args(b4args)
    b4.ez.cmd_prep(cmdargs)
    yield gitdir

def test_omit_trailers(prepdir: str) -> None:
    # 1. Setup a commit with a trailer we want to omit
    # Create a file and commit it
    fname = 'testfile'
    with open(fname, 'w') as fh:
        fh.write('some content\n')

    # We commit it. We need to add the trailer in the commit message.
    # We can use git commit -m directly
    b4.git_run_command(None, ['add', fname])
    msg = """Test commit with unwanted trailer

This is a test commit.

Gerrit-Change-Id: I1234567890abcdef
Signed-off-by: Test User <test@example.com>
"""
    b4.git_run_command(None, ['commit', '-m', msg])

    # 2. Configure b4 to omit Gerrit-Change-Id
    b4.MAIN_CONFIG['omit-trailers'] = 'gerrit-change-id'

    # 3. Run b4 prep --check (which uses get_prep_branch_as_patches)
    # We can also use format-patch to see the output
    parser = b4.command.setup_parser()

    # We'll use format-patch to inspect the output file
    outdir = 'patches'
    b4args = ['--no-stdin', '--no-interactive', '--offline-mode', 'prep', '--format-patch', outdir]
    cmdargs = parser.parse_args(b4args)
    b4.ez.cmd_prep(cmdargs)

    # 4. Verify the output
    assert os.path.exists(outdir)
    # There should be one patch file (excluding cover letter if any, but since we just started series, there is cover letter + 1 patch)
    # Wait, we ran prep -n pytest, so we are on a new branch.
    # The commit we added is on the branch.

    patch_files = [f for f in os.listdir(outdir) if f.endswith('.patch')]
    # We expect at least one patch file for the commit we made.
    # Actually, b4 prep -n creates a branch. Then we committed on it.
    # So we have cover letter + our commit.

    found_commit_patch = False
    for pfile in patch_files:
        with open(os.path.join(outdir, pfile), 'r') as fh:
            content = fh.read()
            if 'Test commit with unwanted trailer' in content:
                found_commit_patch = True
                assert 'Gerrit-Change-Id' not in content
                assert 'Signed-off-by: Test User <test@example.com>' in content

    assert found_commit_patch
