"""Render Markdown from clinical notes with a small, safe HTML vocabulary."""
from html import escape

import markdown
import nh3
from django.utils.safestring import mark_safe


ALLOWED_TAGS = {"p", "br", "strong", "em", "ul", "ol", "li", "h2", "h3", "h4", "blockquote", "code", "pre", "a", "hr"}


def render_clinical_markdown(value):
    # Escaping first makes handwritten HTML visible as text, not executable markup.
    html = markdown.markdown(escape(value or ""), extensions=["nl2br", "sane_lists"])
    safe_html = nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes={"a": {"href", "title"}},
        url_schemes={"http", "https"},
        clean_content_tags={"script", "style", "iframe", "svg", "math", "object", "embed"},
        link_rel="noopener noreferrer",
    )
    return mark_safe(safe_html)
