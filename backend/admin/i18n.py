"""Language selection for server-rendered administration pages."""

from jinja2 import pass_context


@pass_context
def translate(context, romanian, english):
    request = context.get('request')
    return english if request and request.cookies.get('creator_hub_language') == 'en' else romanian


@pass_context
def language(context):
    request = context.get('request')
    return 'en' if request and request.cookies.get('creator_hub_language') == 'en' else 'ro'
