"""A custom DRF exception handler.

By default DRF returns errors in a few different shapes — a bare
`{"detail": "..."}` for a 404, a `{"field": ["msg"]}` dict for validation,
a list for some cases. That inconsistency is painful for API clients.

`custom_exception_handler` wraps DRF's default and normalises EVERY error into
one predictable envelope:

    {
      "error": {
        "status": 400,
        "type": "ValidationError",
        "message": "The request could not be validated.",
        "fields": {"sku": ["product with this SKU already exists."]},
        "version": "v2"
      }
    }

Wired in via REST_FRAMEWORK['EXCEPTION_HANDLER'] in settings.
"""
from rest_framework.views import exception_handler

# Human summaries keyed by HTTP status — clients get a stable message even when
# the raw detail changes.
_SUMMARIES = {
    400: 'The request could not be validated.',
    401: 'Authentication is required.',
    403: 'You do not have permission to do that.',
    404: 'That resource was not found.',
    405: 'That HTTP method is not allowed here.',
    406: 'This API version is not supported.',
    415: 'Unsupported media type.',
    429: 'Too many requests — slow down.',
    500: 'Something went wrong on our end.',
}


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        # Not a DRF-handled exception — let Django's 500 machinery take it.
        return None

    data = response.data
    fields, message = None, _SUMMARIES.get(response.status_code, 'Request failed.')

    if isinstance(data, dict) and set(data.keys()) == {'detail'}:
        message = str(data['detail'])
    elif isinstance(data, dict):
        # Field-level validation errors → keep them under "fields".
        fields = data
    elif isinstance(data, list):
        fields = {'non_field_errors': data}

    request = context.get('request')
    envelope = {
        'error': {
            'status': response.status_code,
            'type': exc.__class__.__name__,
            'message': message,
            'version': getattr(request, 'version', None),
        }
    }
    if fields:
        envelope['error']['fields'] = fields

    response.data = envelope
    return response
