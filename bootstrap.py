
import os
from pathlib import Path

import django
from django.apps import apps

def initialize():
    """Initialize Django for standalone API execution."""

    base_dir = Path(__file__).resolve().parent

    (base_dir / "db").mkdir(exist_ok=True)
    (base_dir / "out").mkdir(exist_ok=True)

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "config.settings"
    )

    if not apps.ready:
        django.setup()