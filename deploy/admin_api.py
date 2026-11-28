#!/usr/bin/env python3
"""Start the regulation API from a complete repository checkout."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from backend.admin_api import main

    main()
