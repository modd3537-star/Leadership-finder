"""Leadership lookups: user-facing, mounted at ``/api/lookups``.

The apps gateway authenticates the caller before the request reaches the API, so the
subtree declares no additional dependency.
"""

from fastapi import params

dependencies: tuple[params.Depends, ...] = ()
