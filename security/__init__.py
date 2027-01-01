"""SnowPiercer Security v0.2.0: simulation-only admission and audit reference.

This package NEVER grants production actuation authority.
"""
from .admission import (LocalSimulation, AdmissionUnavailable, ProductionBlocked,
                        RequestRejected, parse_request_json)

__version__ = '0.2.0'
__all__ = ['LocalSimulation', 'AdmissionUnavailable', 'ProductionBlocked',
           'RequestRejected', 'parse_request_json']
