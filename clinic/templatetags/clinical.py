from django import template
from clinic.clinical_text import render_clinical_markdown

register = template.Library()


@register.filter
def clinical_markdown(value):
    return render_clinical_markdown(value)
