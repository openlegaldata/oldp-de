"""The production settings must take the secret key from the environment.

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
    "from django.conf import settings; print('KEY=' + settings.SECRET_KEY)"
)


def boot(configuration, secret_key=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    env["DJANGO_SETTINGS_MODULE"] = "oldp_de.settings"
    env["DJANGO_CONFIGURATION"] = configuration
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
