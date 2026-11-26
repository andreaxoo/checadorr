#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# Cargar automáticamente los binarios y DLLs de PostgreSQL en Windows
for pg_path in [r"C:\Program Files\PostgreSQL\16\bin", r"C:\Program Files\PostgreSQL\15\bin", r"C:\Program Files\PostgreSQL\17\bin"]:
    if os.path.exists(pg_path):
        if pg_path not in os.environ.get("PATH", ""):
            os.environ["PATH"] = pg_path + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(pg_path)
            except Exception:
                pass
        break


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'checador.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
