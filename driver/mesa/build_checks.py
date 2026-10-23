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
    require(not Path(path).is_symlink(), 'Output must not be a symbolic link')
    path, root = Path(path).resolve(), Path(root).resolve()
    require(path != root and path.is_relative_to(root), 'Output must stay below the repository')
    require(not path.exists(), 'Output already exists; choose a fresh path')
    return path


def record_failed(staging):
    """Failure metadata is best effort; it must never mask the original error."""
    marker=staging/'FAILED.private.json' if staging.is_dir() else staging.with_name(staging.name+'.FAILED.private.json')
    try:
        marker.write_text(json.dumps(dict(state='incomplete_not_published',console_execution=False,CI=False))+'\n')
    except OSError:
        # The original private artifact remains the evidence if metadata storage fails.
        pass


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
    except BaseException:
        if staging.exists():
            record_failed(staging)
        raise


@contextmanager
def output_file(path,root):
    final=fresh_output(path,root)
    require(final.parent.is_dir(),'Output parent must already exist')
    staging=final.with_name('.'+final.name+'.partial-'+uuid.uuid4().hex)
    fresh_output(staging,root)
    try:
        yield staging
        require(staging.is_file() and not final.exists(),'Output cannot be published')
        staging.rename(final)
    except BaseException:
        if staging.exists():
            record_failed(staging)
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
        with output_file(args.out,ROOT) as staging:
            staged = argparse.Namespace(**vars(args))
            staged.out = staging
            return function(staged)
    return wrapped
