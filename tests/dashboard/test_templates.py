from pathlib import Path

import pytest
from django.template import TemplateSyntaxError
from django.template.loader import get_template

TEMPLATES = Path(__file__).parents[2] / "readthedocsext" / "theme" / "templates"


@pytest.mark.parametrize(
    "name",
    sorted(str(path.relative_to(TEMPLATES)) for path in TEMPLATES.rglob("*.html")),
)
def test_template_compiles(name):
    try:
        get_template(name)
    except TemplateSyntaxError as error:
        # Templates only rendered by the commercial site use its tag libraries
        if "is not a registered tag library" in str(error):
            pytest.skip(str(error))
        raise
