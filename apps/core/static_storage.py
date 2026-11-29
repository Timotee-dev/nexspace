"""Static files storage: compressed, with cache-busting file names (app.3e0f4ed77f31.js).

The page loads app.<hash>.js, and feed.js, composer.js and push.js do `import ... from "./app.js"`. Without
rewriting those imports, the browser fetched the plain app.js as well, and since it's a different address it
ran the whole script a second time: every button got two handlers, and the profile photo opened two croppers
(the hidden one then cleared the chosen photo). Rewriting imports to the hashed names means one copy.
"""
from whitenoise.storage import CompressedManifestStaticFilesStorage


class StaticStorage(CompressedManifestStaticFilesStorage):
    support_js_module_import_aggregation = True
