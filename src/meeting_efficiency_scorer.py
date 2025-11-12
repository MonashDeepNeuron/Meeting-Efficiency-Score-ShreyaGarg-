"""
Meeting Efficiency Score Calculator

This module takes meeting notes or transcripts and gives them a letter grade from A to F.
It looks at things like whether there was a clear agenda, if decisions got made, 
and if people actually assigned tasks with deadlines.
"""

import re  # for finding text patterns like "agenda", bullet points, decision words
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ActionItem:
    """Holds info about a task someone needs to do"""
    task: str
    owner: str = "Unassigned"
    deadline: Optional[str] = None


@dataclass
class MeetingData:
    """All the meeting info we need to calculate a score"""
    title: str
    content: str
    attendees: List[str]
    expected_attendees: int
    action_items: List[ActionItem]
    duration_minutes: Optional[int] = None
    date: Optional[datetime] = None


@dataclass
class ScoringResult:
    """The final score and feedback for a meeting"""
    total_score: int
    letter_grade: str
    criteria_scores: Dict[str, int]
    feedback: List[str]
    areas_for_improvement: List[str]


class MeetingEfficiencyScorer:
    """
    Takes meeting notes and figures out if the meeting was actually productive.
    Looks for things like agendas, decisions, and action items.
    
    Note: The \b symbols in patterns below mean "word boundary" - they make sure 
    we match whole words only (so "agenda" matches but "propaganda" doesn't).
    """
    
    # Patterns to look for when checking if there was an agenda
    AGENDA_KEYWORDS = [
        r'\bagenda\b',           # the word "agenda"
        r'\btopics to cover\b',  # phrase "topics to cover" 
        r'\bitems to discuss\b', # phrase "items to discuss"
        r'^\s*[-•*]\s+',         # bullet points like "• item" or "- item"
        r'^\s*\d+\.\s+',         # numbered lists like "1. item" or "2. item"
        r'\bschedule\b',         # the word "schedule"
        r'\bplan\b'              # the word "plan"
    ]
    
    # Words that indicate decisions were made
    DECISION_KEYWORDS = [
        r'\bdecided\b', r'\bapproved\b', r'\bagreed\b', r'\bfinalized\b',
        r'\bresolved\b', r'\bconcluded\b', r'\bdetermined\b', r'\bconfirmed\b'
    ]
    
    # Words that show people talked about previous meeting progress
    FOLLOWUP_KEYWORDS = [
        r'\bupdate on\b', r'\bprogress\b', r'\bcompleted\b', r'\bstatus\b',
        r'\bfollow.?up\b', r'\bcontinue\b', r'\breviewed\b'
    ]
    
    # Words that indicate clear outcomes and next steps
    OUTCOME_KEYWORDS = [
        r'\bnext steps\b', r'\baction items\b', r'\bconclusion\b', 
        r'\bsummary\b', r'\boutcomes\b', r'\bresults\b', r'\bdeliverables\b'
    ]
    
    # Grade boundaries
    GRADE_BOUNDARIES = {
        'A': 80,
        'B': 65,
        'C': 50,
        'D': 35,
        'F': 0
    }
    
    def __init__(self):
        self.max_points = {
            'clear_agenda': 10,
            'decisions_made': 25,
            'action_items': 25,
            'followup_items': 15,
            'clear_outcomes': 15,
            'good_attendance': 10,
            # Note: duration is tracked but not scored - just for information
        }
    
    def score_meeting(self, meeting: MeetingData) -> ScoringResult:
        """
        Calculate the complete efficiency score for a meeting
        
        Args:
            meeting: MeetingData object containing all meeting information
            
        Returns:
            ScoringResult with scores, grade, and feedback
        """
        criteria_scores = {}
        feedback = []
        areas_for_improvement = []
        
        # Score each criterion
        agenda_score, agenda_feedback = self._score_clear_agenda(meeting.content)
        criteria_scores['clear_agenda'] = agenda_score
        
        decision_score, decision_feedback = self._score_decisions_made(meeting.content)
        criteria_scores['decisions_made'] = decision_score
        
        action_score, action_feedback = self._score_action_items(meeting.action_items)
        criteria_scores['action_items'] = action_score
        
        followup_score, followup_feedback = self._score_followup_items(meeting.content)
        criteria_scores['followup_items'] = followup_score
        
        outcome_score, outcome_feedback = self._score_clear_outcomes(meeting.content)
        criteria_scores['clear_outcomes'] = outcome_score
        
        attendance_score, attendance_feedback = self._score_good_attendance(
            len(meeting.attendees), meeting.expected_attendees
        )
        criteria_scores['good_attendance'] = attendance_score
        
        # Collect feedback (duration is mentioned but not scored)
        duration_info = f"Meeting duration: {meeting.duration_minutes} minutes" if meeting.duration_minutes else "Duration not specified"
        feedback.extend([agenda_feedback, decision_feedback, action_feedback, 
                        followup_feedback, outcome_feedback, attendance_feedback, 
                        duration_info])
        
        # Calculate total score
        total_score = sum(criteria_scores.values())
        
        # Determine letter grade
        letter_grade = self._calculate_letter_grade(total_score)
        
        # Generate improvement areas
        areas_for_improvement = self._generate_improvement_areas(criteria_scores)
        
        return ScoringResult(
            total_score=total_score,
            letter_grade=letter_grade,
            criteria_scores=criteria_scores,
            feedback=[f for f in feedback if f],
            areas_for_improvement=areas_for_improvement
        )
    
    def _score_clear_agenda(self, content: str) -> Tuple[int, str]:
        """Score based on presence of clear agenda items"""
        content_lower = content.lower()
        
        # Check for agenda keywords
        agenda_matches = sum(1 for pattern in self.AGENDA_KEYWORDS 
                           if re.search(pattern, content_lower, re.IGNORECASE | re.MULTILINE))
        
        # Look for structured lists (bullet points, numbered items)
        bullet_matches = len(re.findall(r'^\s*[-•*]\s+.+', content, re.MULTILINE))
        numbered_matches = len(re.findall(r'^\s*\d+\.\s+.+', content, re.MULTILINE))
        
        structure_score = min(bullet_matches + numbered_matches, 3)
        
        if agenda_matches >= 2 or structure_score >= 3:
            return self.max_points['clear_agenda'], "Clear agenda with structured topics identified"
        elif agenda_matches >= 1 or structure_score >= 1:
            return self.max_points['clear_agenda'] // 2, "Some agenda structure present"
        else:
            return 0, "No clear agenda structure found"
    
    def _score_decisions_made(self, content: str) -> Tuple[int, str]:
        """Score based on number of decisions made"""
        content_lower = content.lower()
        
        decision_count = sum(len(re.findall(pattern, content_lower, re.IGNORECASE)) 
                           for pattern in self.DECISION_KEYWORDS)
        
        if decision_count >= 4:
            return self.max_points['decisions_made'], f"Excellent decision-making ({decision_count} decisions recorded)"
        elif decision_count >= 2:
            return int(self.max_points['decisions_made'] * 0.75), f"Good decision-making ({decision_count} decisions recorded)"
        elif decision_count >= 1:
            return int(self.max_points['decisions_made'] * 0.5), f"Some decisions made ({decision_count} decisions recorded)"
        else:
            return 0, "No clear decisions identified"
    
    def _score_action_items(self, action_items: List[ActionItem]) -> Tuple[int, str]:
        """Score based on quality and completeness of action items"""
        if not action_items:
            return 0, "No action items assigned"
        
        # Score based on completeness (owner + deadline)
        complete_items = sum(1 for item in action_items 
                           if item.owner and item.deadline)
        partial_items = len(action_items) - complete_items
        
        if complete_items >= 3:
            return self.max_points['action_items'], f"Excellent action items ({complete_items} with owners and deadlines)"
        elif complete_items >= 1 or len(action_items) >= 3:
            return int(self.max_points['action_items'] * 0.75), f"Good action items ({complete_items} complete, {partial_items} partial)"
        elif len(action_items) >= 1:
            return int(self.max_points['action_items'] * 0.5), f"Some action items present ({len(action_items)} total)"
        else:
            return 0, "No action items assigned"
    
    def _score_followup_items(self, content: str) -> Tuple[int, str]:
        """Score based on follow-up on previous items"""
        content_lower = content.lower()
        
        followup_count = sum(len(re.findall(pattern, content_lower, re.IGNORECASE)) 
                           for pattern in self.FOLLOWUP_KEYWORDS)
        
        if followup_count >= 3:
            return self.max_points['followup_items'], "Excellent follow-up on previous items"
        elif followup_count >= 1:
            return int(self.max_points['followup_items'] * 0.7), "Some follow-up on previous items"
        else:
            return 0, "No follow-up on previous items identified"
    
    def _score_clear_outcomes(self, content: str) -> Tuple[int, str]:
        """Score based on clear outcomes and next steps"""
        content_lower = content.lower()
        
        outcome_count = sum(len(re.findall(pattern, content_lower, re.IGNORECASE)) 
                          for pattern in self.OUTCOME_KEYWORDS)
        
        # Check for summary sections
        has_summary = bool(re.search(r'(summary|conclusion|wrap.?up):', content_lower))
        
        if outcome_count >= 2 or has_summary:
            return self.max_points['clear_outcomes'], "Clear outcomes and next steps documented"
        elif outcome_count >= 1:
            return int(self.max_points['clear_outcomes'] * 0.6), "Some outcomes documented"
        else:
            return 0, "No clear outcomes or next steps identified"
    
    def _score_good_attendance(self, actual_attendees: int, expected_attendees: int) -> Tuple[int, str]:
        """Score based on attendance percentage"""
        if expected_attendees <= 0:
            return self.max_points['good_attendance'], "Attendance data not available"
        
        attendance_rate = actual_attendees / expected_attendees
        
        if attendance_rate >= 0.8:
            return self.max_points['good_attendance'], f"Excellent attendance ({actual_attendees}/{expected_attendees} - {attendance_rate:.1%})"
        elif attendance_rate >= 0.6:
            return int(self.max_points['good_attendance'] * 0.7), f"Good attendance ({actual_attendees}/{expected_attendees} - {attendance_rate:.1%})"
        elif attendance_rate >= 0.4:
            return int(self.max_points['good_attendance'] * 0.4), f"Moderate attendance ({actual_attendees}/{expected_attendees} - {attendance_rate:.1%})"
        else:
            return 0, f"Poor attendance ({actual_attendees}/{expected_attendees} - {attendance_rate:.1%})"
    

    
    def _calculate_letter_grade(self, total_score: int) -> str:
        """Convert numerical score to letter grade"""
        percentage = (total_score / sum(self.max_points.values())) * 100
        
        for grade, min_score in self.GRADE_BOUNDARIES.items():
            if percentage >= min_score:
                return grade
        return 'F'
    
    def _generate_improvement_areas(self, criteria_scores: Dict[str, int]) -> List[str]:
        """Generate specific improvement recommendations"""
        improvements = []
        
        for criterion, score in criteria_scores.items():
            max_score = self.max_points[criterion]
            if score < max_score * 0.6:  # Less than 60% of max score
                if criterion == 'clear_agenda':
                    improvements.append("Create and share a clear agenda before the meeting")
                elif criterion == 'decisions_made':
                    improvements.append("Focus on making concrete decisions during discussions")
                elif criterion == 'action_items':
                    improvements.append("Assign specific action items with owners and deadlines")
                elif criterion == 'followup_items':
                    improvements.append("Start meetings by reviewing progress on previous action items")
                elif criterion == 'clear_outcomes':
                    improvements.append("End meetings with a clear summary of outcomes and next steps")
                elif criterion == 'good_attendance':
                    improvements.append("Improve meeting attendance by confirming availability beforehand")
        
        return improvements


def create_sample_meeting() -> MeetingData:
    """Creates a sample meeting for testing the scorer"""
    return MeetingData(
        title="MDN Project Team Meeting",
        content="""
        MDN Project Team Meeting - August 20, 2025
        Attendees: Ted Lo, Shreya Garg, Gina Yem, Jaemin
        
        Agenda:
        1. Weekly progress updates
        2. Discuss current issues
        3. Plan next week tasks
        
        Ted: I worked on the game frame prediction module this week. Got the frame conditioning working and did some testing on the diffusion outputs.
        
        Shreya: I handled data preprocessing and integration. Cleaned up the dataset and set up the input pipeline. Also wrote a script to visualize the generated frames.
        
        Gina: I focused on the UI components for our showcase. Created an interface where we can input a frame and see the predicted output.
        
        Decisions made:
        - Agreed to add temporal consistency to reduce frame flickering
        - Decided to implement preprocessing tricks for frame normalization
        - Concluded we need both raw and smoothed output displays
        
        Action Items:
        - Ted: Experiment with temporal consistency loss (Due: next week)
        - Shreya: Work on preprocessing tweaks (Due: next week) 
        - Gina: Update UI for dual output display (Due: next week)
        
        Next steps: Ted will push model weights to repo tonight. Team will test integration with new pipeline.
        """,
        attendees=["Ted Lo", "Shreya Garg", "Gina Yem", "Jaemin"],
        expected_attendees=4,
        action_items=[
            ActionItem("Experiment with temporal consistency loss", "Ted Lo", "next week"),
            ActionItem("Work on preprocessing tweaks", "Shreya Garg", "next week")
        ],
        duration_minutes=25
    )


if __name__ == "__main__":
    # Example usage
    scorer = MeetingEfficiencyScorer()
    sample_meeting = create_sample_meeting()
    
    result = scorer.score_meeting(sample_meeting)
    
    print(f"Meeting: {sample_meeting.title}")
    print(f"Total Score: {result.total_score}/100 ({result.letter_grade})")
    print("\nDetailed Scores:")
    for criterion, score in result.criteria_scores.items():
        max_score = scorer.max_points[criterion]
        print(f"  {criterion.replace('_', ' ').title()}: {score}/{max_score}")
    
    print("\nFeedback:")
    for feedback in result.feedback:
        print(f"  • {feedback}")
    
    if result.areas_for_improvement:
        print("\nAreas for Improvement:")
        for improvement in result.areas_for_improvement:
            print(f"  • {improvement}")