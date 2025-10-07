class DevelopmentSecurityMiddleware:
    """
    Middleware to remove security headers that cause browser warnings in development
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Remove security headers that cause browser warnings in development
        from django.conf import settings
        if settings.DEBUG:
            # Remove headers that cause Cross-Origin-Opener-Policy warnings
            response.headers.pop('Cross-Origin-Opener-Policy', None)
            response.headers.pop('Cross-Origin-Embedder-Policy', None)
            response.headers.pop('Cross-Origin-Resource-Policy', None)
            response.headers.pop('Referrer-Policy', None)
        
        return response
