# -*- coding: utf-8 -*-
# ============================================================================
#                         app/routes/__init__.py
#                      Routes Package Initialization
# ============================================================================
"""
Application routes package.

This package contains all non-API routes organized by feature/module.
Routes are auto-discovered and registered by app.registries.routes.routes_registry.

Structure:
    app/routes/
    ├── __init__.py              # This file
    ├── main/                    # Main routes (landing page, health checks)
    │   ├── __init__.py
    │   ├── main_routes.py       # Auto-discovered
    │   └── README.md
    └── [future-feature]/        # Additional route modules
        ├── __init__.py
        ├── feature_routes.py    # Auto-discovered (must end with _routes.py)
        └── README.md

Auto-Discovery:
    The routes registry automatically discovers and registers any module
    in this package tree that ends with '_routes.py'.

    Requirements for auto-discovery:
    1. Module name must end with '_routes.py'
    2. Module must export a Blueprint via:
       - get_blueprint() function, OR
       - Variable named 'bp', 'blueprint', or ending with '_bp'
    3. Module should include metadata attributes (optional):
       - __bpname__: Blueprint name
       - __bpprefix__: URL prefix
       - __bptag__: Category tag
       - __bpdescription__: Description
       - __version__: Version string

Example Module Structure:
    ```python
    # app/routes/example/example_routes.py
    from flask import Blueprint

    __bpname__ = "example"
    __bpprefix__ = "/example"
    __version__ = "1.0.0"

    example_bp = Blueprint('example', __name__, url_prefix='/example')

    @example_bp.route('/')
    def index():
        return "Example route"

    def get_blueprint():
        return example_bp
    ```

Current Route Modules:
    - main: Landing page, health checks, ping
    - [Add more modules as they are created]
"""

__all__ = []  # Routes are auto-discovered, not manually exported
