"""fdtool — functional dependencies, normal forms and relational schema decomposition."""
from .closure import closure, equivalent, implies, is_superkey
from .cover import minimal_cover
from .keys import candidate_keys, classify_attributes
from .model import FD, Schema, attrs
from .normal_forms import check_2nf, check_3nf, check_bcnf, highest_normal_form
from .projection import project_fds

__version__ = "0.1.0"
