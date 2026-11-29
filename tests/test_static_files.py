"""The main script must load once: helper scripts import the same hashed app.js the page loads.
(Before v0.22 they imported plain app.js, so it ran twice: double buttons, two croppers, lost photos.)"""
import json
import re

from django.core.management import call_command


def test_js_imports_point_to_the_hashed_app_js(settings, tmp_path):
    settings.DEBUG = False
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {**settings.STORAGES, "staticfiles": {"BACKEND": "apps.core.static_storage.StaticStorage"}}
    from django.contrib.staticfiles.storage import staticfiles_storage
    from django.utils.functional import empty

    staticfiles_storage._wrapped = empty  # pick up the settings above
    try:
        call_command("collectstatic", interactive=False, verbosity=0)
        paths = json.loads((tmp_path / "staticfiles.json").read_text())["paths"]
        app = paths["js/app.js"].split("/")[-1]
        assert app != "app.js"
        for helper in ("js/feed.js", "js/composer.js", "js/push.js"):
            imports = re.findall(r'from\s+"([^"]+)"', (tmp_path / paths[helper]).read_text())
            assert imports and all(i == f"./{app}" for i in imports if "app" in i), (helper, imports)
    finally:
        staticfiles_storage._wrapped = empty
