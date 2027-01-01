import httpx

# Loading the certificate store takes up to half a second and blocks the
# server, so it is done once here instead of for every request.
SSL_CONTEXT = httpx.create_ssl_context()
