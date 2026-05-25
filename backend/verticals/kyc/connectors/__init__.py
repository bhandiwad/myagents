"""India-flavoured KYC connectors (mock implementations for the demo).

Every connector here implements blueprint.connectors.ConnectorProtocol, so swapping
the mock for a real API is a one-file change. The vertical workflow never knows or
cares which is wired up.

Mock data lives in seeds/kyc/connector_fixtures.json and is loaded lazily.
"""

from .adverse_media import AdverseMediaConnector
from .mca import MCADirectorshipsConnector
from .pep import PEPConnector
from .sanctions import SanctionsConnector
from .cibil import CIBILSignalConnector
from .gst import GSTStatusConnector
from .offshore import OffshoreLeaksConnector

__all__ = [
    "AdverseMediaConnector",
    "MCADirectorshipsConnector",
    "PEPConnector",
    "SanctionsConnector",
    "CIBILSignalConnector",
    "GSTStatusConnector",
    "OffshoreLeaksConnector",
]
