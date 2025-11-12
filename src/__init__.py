"""
Meeting Efficiency Score System

A Python package for analyzing and scoring meeting effectiveness based on
productivity criteria like agenda presence, decisions made, and action items.
"""

from .meeting_efficiency_scorer import MeetingEfficiencyScorer, ScoringResult, ActionItem, MeetingData
from .meeting_parser import MeetingContentParser

__version__ = "1.0.0"
__all__ = [
    "MeetingEfficiencyScorer", 
    "ScoringResult", 
    "MeetingContentParser", 
    "ActionItem", 
    "MeetingData"
]