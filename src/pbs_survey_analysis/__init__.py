"""PBS Survey Analysis: reusable tools for Pakistan Bureau of Statistics household survey data.

An independent, community project. It is not an official PBS product and is not endorsed by PBS.
"""
from pbs_survey_analysis.consumption import QuintileResult, weighted_quintiles

__version__ = "0.1.1"
__all__ = ["weighted_quintiles", "QuintileResult", "__version__"]
