"""
Staff Directory Services Package

Auto-Discovery Compliance:
- Service module follows *_services.py naming convention
- SERVICE_NAMESPACE and SERVICE_EXPORTS defined in directory_services.py
"""

from .directory_services import DirectoryService

__all__ = ['DirectoryService']
