"""fdtool — анализ функциональных зависимостей, нормальных форм и декомпозиции схем БД."""
from .bcnf import STRATEGIES, bcnf_decompose, bcnf_decompose_fast, bcnf_plus_preserve
from .bernstein import DecompResult, synthesize_3nf
from .closure import closure, closure_steps, equivalent, implies, is_superkey
from .cover import minimal_cover
from .keys import candidate_keys, classify_attributes
from .lossless import chase_lossless, heath_binary, is_lossless
from .model import FD, Schema, attrs
from .normal_forms import check_2nf, check_3nf, check_bcnf, highest_normal_form
from .preserve import fd_preserved, lost_fds, preserves_dependencies, preserves_naive
from .projection import project_fds

__version__ = "0.1.0"
