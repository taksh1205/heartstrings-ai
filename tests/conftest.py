import os

# The suite registers many accounts from one client; rate limiting has its own test.
os.environ.setdefault('HEARTSTRINGS_RATE_LIMIT', '0')
