# SPDX-License-Identifier: MIT
"""Fail-closed checks and transactional output for manual driver preparation."""
from contextlib import contextmanager
from functools import wraps
import argparse
import json
from pathlib import Path
import uuid


class BuildInputError(ValueError):
    """The declared inputs or completed output do not satisfy the contract."""


def require(condition, message='Driver preparation invariant failed'):
    if not condition:
        raise BuildInputError(str(message))


def fresh_output(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    require(path != root and path.is_relative_to(root), 'Output must stay below the repository')
    require(not path.exists(), 'Output already exists; choose a fresh path')
    return path


@contextmanager
def output_directory(path, root):
    """Publish only a completed directory; preserve failed private work for review."""
    final = fresh_output(path, root)
    final.parent.mkdir(parents=True, exist_ok=True)
    staging = final.with_name('.'+final.name+'.partial-'+uuid.uuid4().hex)
    fresh_output(staging, root)
    try:
        yield staging
        require(staging.is_dir(), 'Preparation did not create its staging directory')
        require(not final.exists(), 'Output appeared during preparation')
        staging.rename(final)
    except Exception:
        if staging.is_dir():
            (staging/'FAILED.private.json').write_text(json.dumps(dict(
                state='incomplete_not_published', console_execution=False, CI=False))+'\n')
        raise


def atomic_directory_output(function):
    @wraps(function)
    def wrapped(args):
        # Import lazily to avoid a cycle through the archive helpers.
        from build_idle_marker import ROOT
        with output_directory(args.out, ROOT) as staging:
            staged = argparse.Namespace(**vars(args))
            staged.out = staging
            return function(staged)
    return wrapped


def atomic_file_output(function):
    @wraps(function)
    def wrapped(args):
        from build_idle_marker import ROOT
        final = fresh_output(args.out, ROOT)
        require(final.parent.is_dir(), 'Output parent must already exist')
        staging = final.with_name('.'+final.name+'.partial-'+uuid.uuid4().hex)
        fresh_output(staging, ROOT)
        staged = argparse.Namespace(**vars(args))
        staged.out = staging
        result = function(staged)
        require(staging.is_file() and not final.exists(), 'Output cannot be published')
        staging.rename(final)
        return result
    return wrapped
