"""Catalog fixtures shared by tests."""

from claudechestra_setup.catalog import Catalog, load_catalog

WITH_MODULE = """
[core]
id = "core"
name = "claudechestra-core"
repo = "skvoter/claudechestra-core"
ref = "main"
description = "The daemon"

[monitoring]
id = "monitoring"
name = "claudechestra-monitoring"
repo = "skvoter/claudechestra-monitoring"
ref = "main"
description = "Dashboard"

[[modules]]
id = "audio_mastering"
name = "claudechestra-audio-mastering"
repo = "skvoter/claudechestra-audio-mastering"
ref = "main"
description = "Master bounces"
system_requirements = ["ffmpeg"]
"""


def catalog_with_module() -> Catalog:
    return load_catalog(WITH_MODULE)
