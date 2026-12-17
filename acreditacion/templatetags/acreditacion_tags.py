from django import template

from ..bcra import enmascarar_cuil

register = template.Library()


@register.filter
def cuil_mask(value):
    return enmascarar_cuil(value)
