"""
Meeting Content Parser

This module provides utilities for parsing meeting transcripts/notes and extracting
structured information like action items, decisions, and attendees.
"""

import re  # for finding patterns in text like names, dates, action items
from typing import List, Optional, Tuple
from datetime import datetime

from .meeting_efficiency_scorer import ActionItem, MeetingData


class MeetingContentParser:
    """
    Parses meeting content to extract structured information
    
    Note: The patterns below use regex (regular expressions) to find text patterns.
    Key symbols: \\b = word boundary, \\s = space, + = one or more, ? = optional,
    [^\\n] = any character except newline, (.+?) = capture group (non-greedy)
    """
    
    # Patterns to find action items in different formats
    ACTION_ITEM_PATTERNS = [
        # Matches: "Task: do something Owner: Ted Due: Friday"
        r'(?:action item|action|todo|task):\s*(.+?)(?:owner|assigned to|responsible):\s*([^\n]+?)(?:due|deadline|by):\s*([^\n]+)',
        # Matches: "Do something - Shreya - Due: Friday"  
        r'([^-\n]+?)\s*-\s*([^-\n]+?)\s*-\s*(?:due|by|deadline):\s*([^\n]+)',
        # Matches: "• Do something (Gina) - Friday"
        r'•\s*(.+?)\s*\(([^)]+?)\)\s*-\s*([^\n]+)',
        # Matches: "- Do something [Jaemin] - Friday"
        r'-\s*([^-\n]+?)\s*\[([^\]]+?)\]\s*-\s*([^\n]+)',
    ]
    
    # Patterns to find decision statements
    DECISION_PATTERNS = [
        # Matches: "Decided: we will use React"
        r'(?:decided|agreed|concluded|determined|resolved):\s*([^\n]+)',
        # Matches: "Decision: use React framework"
        r'decision:\s*([^\n]+)',
        # Matches: "We decided to use React" or "We agreed that React is better"
        r'we (?:decided|agreed|concluded)\s+(?:that|to)?\s*([^\n]+)',
    ]
    
    # Patterns to find who attended the meeting
    ATTENDEE_PATTERNS = [
        # Matches: "Attendees: Ted, Shreya, Gina"
        r'attendees?:\s*([^\n]+)',
        # Matches: "Present: Ted, Shreya, Gina" 
        r'present:\s*([^\n]+)',
        # Matches: "Participants: Ted, Shreya, Gina"
        r'participants?:\s*([^\n]+)',
    ]
    
    # Patterns to find dates and deadlines
    DATE_PATTERNS = [
        # Day names: Monday, Tuesday, etc.
        r'\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
        # Date formats: 3/15/24, 03-15-2024, etc.
        r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
        # Month names: Jan 15th, March 20, etc.
        r'\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\b',
        # Relative dates: today, tomorrow, next week, etc.
        r'\b(?:today|tomorrow|next week|this week)\b',
    ]
    
    def __init__(self):
        pass
    
    def parse_meeting_content(self, content: str, title: str = "Meeting", 
                            expected_attendees: int = 0, 
                            duration_minutes: Optional[int] = None) -> MeetingData:
        """
        Parse meeting content and create a MeetingData object
        
        Args:
            content: Raw meeting content (transcript, notes, etc.)
            title: Meeting title
            expected_attendees: Expected number of attendees
            duration_minutes: Meeting duration in minutes
            
        Returns:
            MeetingData object with parsed information
        """
        
        # Extract action items
        action_items = self.extract_action_items(content)
        
        # Extract attendees
        attendees = self.extract_attendees(content)
        
        # If no attendees found in content, estimate from action items
        if not attendees:
            attendees = list(set(item.owner for item in action_items if item.owner))
        
        return MeetingData(
            title=title,
            content=content,
            attendees=attendees,
            expected_attendees=expected_attendees or len(attendees),
            action_items=action_items,
            duration_minutes=duration_minutes,
            date=datetime.now()
        )
    
    def extract_action_items(self, content: str) -> List[ActionItem]:
        """
        Extract action items from meeting content
        
        Args:
            content: Meeting content text
            
        Returns:
            List of ActionItem objects
        """
        action_items = []
        
        # Try each pattern
        for pattern in self.ACTION_ITEM_PATTERNS:
            matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match) == 3:
                    task, owner, deadline = match
                    action_items.append(ActionItem(
                        task=task.strip(),
                        owner=owner.strip(),
                        deadline=self._normalize_deadline(deadline.strip())
                    ))
        
        # Also look for simple bullet point action items
        action_items.extend(self._extract_bullet_action_items(content))
        
        # Remove duplicates based on task content
        seen_tasks = set()
        unique_items = []
        for item in action_items:
            task_key = item.task.lower().strip()
            if task_key not in seen_tasks:
                seen_tasks.add(task_key)
                unique_items.append(item)
        
        return unique_items
    
    def _extract_bullet_action_items(self, content: str) -> List[ActionItem]:
        """Extract action items from bullet point lists"""
        action_items = []
        
        # Look for sections with "action" in the header
        action_sections = re.findall(
            r'(?:action items?|tasks?|todo|follow.?up):\s*\n((?:\s*[-•*]\s*.+\n?)+)',
            content, re.IGNORECASE | re.MULTILINE
        )
        
        for section in action_sections:
            # Extract individual items
            items = re.findall(r'\s*[-•*]\s*(.+)', section)
            for item in items:
                # Try to parse owner and deadline from the item text
                owner, deadline = self._extract_owner_deadline(item)
                action_items.append(ActionItem(
                    task=self._clean_task_text(item),
                    owner=owner or "Unassigned",
                    deadline=deadline
                ))
        
        return action_items
    
    def _extract_owner_deadline(self, item_text: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract owner and deadline from action item text"""
        owner = None
        deadline = None
        
        # Look for owner patterns
        owner_match = re.search(r'\(([^)]+?)\)', item_text)
        if owner_match:
            owner = owner_match.group(1).strip()
        else:
            # Look for "Name:" or "Name -"
            owner_match = re.search(r'([A-Z][a-z]+)(?:\s*[-:])', item_text)
            if owner_match:
                owner = owner_match.group(1).strip()
        
        # Look for deadline patterns
        for pattern in self.DATE_PATTERNS:
            deadline_match = re.search(pattern, item_text, re.IGNORECASE)
            if deadline_match:
                deadline = self._normalize_deadline(deadline_match.group(0))
                break
        
        return owner, deadline
    
    def _clean_task_text(self, text: str) -> str:
        """Clean task text by removing owner and deadline info"""
        # Remove parenthetical owner info
        text = re.sub(r'\([^)]+\)', '', text)
        # Remove deadline info
        for pattern in self.DATE_PATTERNS:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        # Clean up extra whitespace and dashes
        text = re.sub(r'\s*[-:]\s*$', '', text)
        return text.strip()
    
    def _normalize_deadline(self, deadline_str: str) -> str:
        """Normalize deadline strings to a consistent format"""
        # Simple date normalization without external dependencies
        deadline_str = deadline_str.strip().lower()
        
        # Convert common relative dates
        if 'today' in deadline_str:
            return datetime.now().strftime("%Y-%m-%d")
        elif 'tomorrow' in deadline_str:
            return (datetime.now().replace(day=datetime.now().day + 1)).strftime("%Y-%m-%d")
        elif 'monday' in deadline_str:
            return "Next Monday"
        elif 'tuesday' in deadline_str:
            return "Next Tuesday"
        elif 'wednesday' in deadline_str:
            return "Next Wednesday"
        elif 'thursday' in deadline_str:
            return "Next Thursday"
        elif 'friday' in deadline_str:
            return "Next Friday"
        
        # Return the original string cleaned up
        return deadline_str.strip()
    
    def extract_attendees(self, content: str) -> List[str]:
        """
        Extract attendee names from meeting content
        
        Args:
            content: Meeting content text
            
        Returns:
            List of attendee names
        """
        attendees = []
        
        # Try each attendee pattern
        for pattern in self.ATTENDEE_PATTERNS:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                # Split by commas and clean up names
                names = [name.strip() for name in re.split(r'[,;]', match)]
                attendees.extend(names)
        
        # Also look for names in action items or speaking patterns
        attendees.extend(self._extract_names_from_context(content))
        
        # Clean up and deduplicate
        clean_attendees = []
        for name in attendees:
            # Basic name validation (letters only, reasonable length)
            if re.match(r'^[A-Za-z\s]{2,30}$', name) and name not in clean_attendees:
                clean_attendees.append(name)
        
        return clean_attendees
    
    def _extract_names_from_context(self, content: str) -> List[str]:
        """Extract names from speaking patterns and action assignments"""
        names = []
        
        # Look for speaking patterns like "Ted: said something" or "Shreya said"
        speaking_patterns = re.findall(r'([A-Z][a-z]+):\s', content)
        names.extend(speaking_patterns)
        
        # Look for names before action verbs
        action_patterns = re.findall(r'([A-Z][a-z]+)\s+(?:will|should|needs to|must)', content)
        names.extend(action_patterns)
        
        return names
    
    def extract_decisions(self, content: str) -> List[str]:
        """
        Extract decisions made during the meeting
        
        Args:
            content: Meeting content text
            
        Returns:
            List of decision statements
        """
        decisions = []
        
        for pattern in self.DECISION_PATTERNS:
            matches = re.findall(pattern, content, re.IGNORECASE)
            decisions.extend([decision.strip() for decision in matches])
        
        return decisions
    
    def estimate_meeting_duration(self, content: str) -> Optional[int]:
        """
        Estimate meeting duration based on content length
        
        Args:
            content: Meeting content text
            
        Returns:
            Estimated duration in minutes, or None if cannot estimate
        """
        # Simple heuristic: assume 150-200 words per minute for meeting notes
        word_count = len(content.split())
        
        if word_count < 50:
            return 15  # Very short meeting
        elif word_count < 200:
            return 30  # Short meeting
        elif word_count < 500:
            return 60  # Standard meeting
        elif word_count < 1000:
            return 90  # Long meeting
        else:
            return 120  # Very long meeting


# Helper function for easy integration
def parse_meeting_from_text(text: str, title: str = "Meeting",
                           expected_attendees: int = 0,
                           duration_minutes: Optional[int] = None) -> MeetingData:
    """
    Convenience function to parse meeting data from text
    
    Args:
        text: Meeting content (transcript, notes, etc.)
        title: Meeting title
        expected_attendees: Expected number of attendees
        duration_minutes: Meeting duration in minutes
        
    Returns:
        MeetingData object ready for scoring
    """
    parser = MeetingContentParser()
    return parser.parse_meeting_content(
        content=text,
        title=title,
        expected_attendees=expected_attendees,
        duration_minutes=duration_minutes
    )


if __name__ == "__main__":
    # Example usage
    sample_content = """
    MDN Project Team Meeting - August 20, 2025
    
    Attendees: Ted Lo, Shreya Garg, Gina Yem, Jaemin
    
    Agenda:
    1. Review last week's progress  
    2. Discuss current issues
    3. Plan for next week
    
    Discussion:
    Ted: Worked on the game frame prediction module this week
    Shreya: Made good progress on data preprocessing, about 80% done
    Gina: Decided to focus on UI components for the showcase
    Jaemin: Agreed to handle documentation and testing
    
    Decisions Made:
    - Decided to implement temporal consistency to reduce flickering
    - Agreed to extend the preprocessing deadline by a few days
    - Concluded that we need better testing on different datasets
    
    Action Items:
    - Experiment with temporal consistency loss (Ted) - Due: Wednesday
    - Finalize data preprocessing pipeline (Shreya) - Due: next Monday  
    - Set up demo interface (Gina) - August 25th
    - Write documentation for showcase (Jaemin) - by end of week
    
    Next Steps:
    - Schedule practice presentation for Thursday
    - Plan final demo setup for showcase
    """
    
    parser = MeetingContentParser()
    meeting_data = parser.parse_meeting_content(sample_content, "MDN Project Team Meeting")
    
    print(f"Meeting: {meeting_data.title}")
    print(f"Attendees: {meeting_data.attendees}")
    print(f"Action Items: {len(meeting_data.action_items)}")
    for item in meeting_data.action_items:
        print(f"  • {item.task} ({item.owner}) - {item.deadline}")