"""The production settings must keep what oldp's ProdConfiguration sets.

Secret key, admins and log levels: each was lost once, because
BaseDEConfiguration comes first in the bases of ProdDEConfiguration.

Each case starts a new interpreter, because django-configurations sets the
settings up once per process.
"""

import os
import subprocess
import sys

import pytest

pytest.importorskip("oldp")

KEY = "test-key-that-is-not-used-anywhere-0123456789"
DEFAULT_KEY = "something_secret"

BOOT = (
    "import configurations; configurations.setup(); "
    "from django.conf import settings; print('KEY=' + settings.SECRET_KEY); "
    "print('ADMINS=' + repr(list(settings.ADMINS))); "
    "print('LEVELS=' + ','.join(settings.LOGGING['loggers'][n]['level'] "
    "for n in ('oldp', 'refex'))); "
    "print('REPORTER=' + settings.DEFAULT_EXCEPTION_REPORTER)"
)


def boot(configuration, secret_key=None, **extra_env):
    env = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    env["DJANGO_SETTINGS_MODULE"] = "oldp_de.settings"
    env["DJANGO_CONFIGURATION"] = configuration
    env.update(extra_env)
    if secret_key is not None:
        env["DJANGO_SECRET_KEY"] = secret_key
    return subprocess.run(
        [sys.executable, "-c", BOOT], env=env, capture_output=True, text=True
    )


def test_prod_uses_the_key_from_the_environment():
    result = boot("ProdDEConfiguration", KEY)
    assert result.returncode == 0, result.stderr
    assert "KEY=" + KEY in result.stdout


def test_prod_does_not_start_without_a_key():
    result = boot("ProdDEConfiguration")
    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_prod_does_not_start_with_the_public_default_key():
    result = boot("ProdDEConfiguration", DEFAULT_KEY)
    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in result.stderr


def test_dev_still_starts_without_a_key():
    result = boot("DevDEConfiguration")
    assert result.returncode == 0, result.stderr
    assert "KEY=" + DEFAULT_KEY in result.stdout


def test_prod_reads_the_admins_from_the_environment():
    result = boot(
        "ProdDEConfiguration",
        KEY,
        DJANGO_ADMINS="Ada,ada@example.invalid;Bob,bob@example.invalid",
    )
    assert result.returncode == 0, result.stderr
    assert (
        "ADMINS=[('Ada', 'ada@example.invalid'), ('Bob', 'bob@example.invalid')]"
        in result.stdout
    )


def test_prod_has_no_admins_by_default():
    result = boot("ProdDEConfiguration", KEY)
    assert result.returncode == 0, result.stderr
    assert "ADMINS=[]" in result.stdout


def test_prod_logs_at_info_and_dev_at_debug():
    prod = boot("ProdDEConfiguration", KEY)
    assert prod.returncode == 0, prod.stderr
    assert "LEVELS=INFO,INFO" in prod.stdout

    dev = boot("DevDEConfiguration")
    assert dev.returncode == 0, dev.stderr
    assert "LEVELS=DEBUG,DEBUG" in dev.stdout


def test_prod_error_reports_leave_out_the_request():
    result = boot("ProdDEConfiguration", KEY)
    assert result.returncode == 0, result.stderr
    assert "RequestFreeExceptionReporter" in result.stdout
