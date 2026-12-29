"""EverGuide hosting connectivity test. No private data."""

def app(environ, start_response):
    path = environ.get("PATH_INFO", "")
    method = environ.get("REQUEST_METHOD", "GET")

    if method not in ("GET", "HEAD"):
        status = "405 Method Not Allowed"
        body = b"Method not allowed"
    elif path == "/healthz":
        status = "200 OK"
        body = b"Staging server healthy"
    elif path == "/":
        status = "200 OK"
        body = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Our EverGuide - Staging</title></head>
<body>
<h1>Our EverGuide</h1>
<h2>Staging server successfully connected!</h2>
<p>Hosting test only. Account and planning features are disabled.</p>
</body>
</html>"""
    else:
        status = "404 Not Found"
        body = b"Not found"

    start_response(status, [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Robots-Tag", "noindex, nofollow"),
        ("Content-Security-Policy",
         "default-src 'none'; frame-ancestors 'none'; form-action 'none'")
    ])

    return [body if method != "HEAD" else b""]
