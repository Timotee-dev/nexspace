"""The main script must run once per page.

The page loads app.<hash>.js. Helper scripts that did `import ... from "./app.js"` made the browser fetch the
plain app.js too and run it a second time (double buttons, two croppers, lost profile photos). So helpers use
window.NexSpace, which app.js fills in, and must never import app.js.
"""
import re
from pathlib import Path

from django.conf import settings

JS = Path(settings.BASE_DIR) / "static" / "js"


def test_no_script_imports_app_js():
    for path in JS.glob("*.js"):
        text = path.read_text()
        assert not re.search(r"""(from|import\()\s*["']\./app\.js["']""", text), f"{path.name} imports app.js"


def test_app_js_shares_what_the_helpers_use():
    app = (JS / "app.js").read_text()
    shared = re.search(r"window\.NexSpace = \{([^}]*)\}", app)
    assert shared, "app.js must set window.NexSpace"
    names = {n.strip() for n in shared.group(1).split(",")}
    for helper in ("feed.js", "composer.js", "push.js"):
        used = re.search(r"const \{([^}]*)\} = window\.NexSpace", (JS / helper).read_text())
        assert used, helper
        assert {n.strip() for n in used.group(1).split(",")} <= names, helper


def test_storage_is_the_one_vercel_understands():
    """Vercel's build only bundles the manifest for whitenoise's own storage class (v0.22 broke every page)."""
    import subprocess
    import sys

    code = ("import os; os.environ['DEBUG']='0'; os.environ.setdefault('SECRET_KEY','x'*50); "
            "from django.conf import settings as s; print(s.STORAGES['staticfiles']['BACKEND'])")
    out = subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, capture_output=True, text=True,
                         env={**__import__("os").environ, "DJANGO_SETTINGS_MODULE": "config.settings", "DEBUG": "0"})
    assert out.stdout.strip().splitlines()[-1] == "whitenoise.storage.CompressedManifestStaticFilesStorage"
