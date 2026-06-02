# app/data/__init__.py
# Purpose: Data access layer package for the Household Energy Advisor Agent.
#          Exposes the CSV loader and peer-filter helper used by benchmark_service.
# Called by: app/services/benchmark_service.py
# Calls: app/data/csv_loader.py

from app.data.csv_loader import load_dataset, get_peers

__all__ = ["load_dataset", "get_peers"]
