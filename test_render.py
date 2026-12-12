"""Exercise JavaScript discovery with synthetic HTML and a temporary catalogue."""

import os
import tempfile

with tempfile.TemporaryDirectory() as folder:
    os.environ["WALL_HOME"] = folder
    import sync

    sync.fetch = lambda *a, **kw: (
        b'<body><script>document.write("<img src=/proof.jpg>")</script>',
        "",
    )
    assert sync.render("https://example.org/") == ["https://example.org/proof.jpg"]
    print("JavaScript discovery passed")
