"""
Meeting Efficiency Score - Notion Database Integration
Automatically populates your demo Notion database with meeting analysis results.
"""

import os
import sys
from typing import Dict, List, Optional
from datetime import datetime

# Notion client
try:
    from notion_client import Client
except ImportError:
    print("Install required package: pip install notion-client")
    raise

# Meeting efficiency components
from src.meeting_efficiency_scorer import MeetingEfficiencyScorer, ScoringResult, MeetingData, ActionItem
from src.meeting_parser import parse_meeting_from_text


class MeetingEfficiencyNotion:
    """Single integration that populates your demo Notion database with meeting scores"""
    
    def __init__(self, notion_token: str):
        """Initialize with your Notion API token"""
        self.client = Client(auth=notion_token)
        self.scorer = MeetingEfficiencyScorer()
        
        # Use working database IDs from previous setup
        self.meetings_db_id = "2969623f-dc53-81ac-afad-f300eed2bd21"  # Working DB
        self.action_items_db_id = "2969623f-dc53-819e-bbf1-cd1fc774fb8f"  # Working DB
    
    def add_meeting_to_database(self, meeting_content: str, title: Optional[str] = None, 
                               attendees: int = 0, duration: Optional[int] = None) -> Dict:
        """Score meeting and add to your demo database"""
        try:
            # Parse and score meeting
            meeting_data = parse_meeting_from_text(
                meeting_content, 
                title or "Meeting Analysis",
                attendees,
                duration
            )
            scoring_result = self.scorer.score_meeting(meeting_data)
            
            # Add to Notion database
            page_id = self._create_meeting_entry(meeting_data, scoring_result)
            self._add_action_items(meeting_data.action_items)
            
            return {
                'success': True,
                'title': meeting_data.title,
                'score': scoring_result.total_score,
                'grade': scoring_result.letter_grade,
                'page_id': page_id,
                'action_items': len(meeting_data.action_items)
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def add_meeting_file_to_database(self, file_path: str, title: Optional[str] = None,
                                    attendees: int = 0, duration: Optional[int] = None) -> Dict:
        """Score meeting file and add to database"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if not title:
                title = os.path.splitext(os.path.basename(file_path))[0]
            
            return self.add_meeting_to_database(content, title, attendees, duration)
            
        except FileNotFoundError:
            return {'success': False, 'error': f'File not found: {file_path}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _create_meeting_entry(self, meeting_data: MeetingData, scoring_result: ScoringResult) -> str:
        """Create meeting entry in demo database"""
        # Simple properties that should work with most database schemas
        properties = {}
        
        # Try different common title property names
        for title_prop in ["Name", "Meeting", "Title"]:
            properties[title_prop] = {"title": [{"text": {"content": meeting_data.title}}]}
            break
        
        # Add other properties if they exist
        try:
            page = self.client.pages.create(
                parent={"database_id": self.meetings_db_id},
                properties=properties
            )
            return page['id']
        except Exception as e:
            # Fallback: create minimal entry
            page = self.client.pages.create(
                parent={"database_id": self.meetings_db_id},
                properties={
                    "Name": {"title": [{"text": {"content": f"{meeting_data.title} - Score: {scoring_result.total_score}/100 ({scoring_result.letter_grade})"}}]}
                }
            )
            return page['id']
    
    def _add_action_items(self, action_items: List[ActionItem]):
        """Add action items to database"""
        if not self.action_items_db_id:
            return  # Skip if no action items database
            
        for item in action_items:
            if not item.task or len(item.task.strip()) < 3:
                continue
                
            task_text = item.task.strip()[:200]  # Limit length
            
            try:
                self.client.pages.create(
                    parent={"database_id": self.action_items_db_id},
                    properties={
                        "Task": {"title": [{"text": {"content": task_text}}]},
                        "Owner": {"select": {"name": item.owner or "Unassigned"}},
                        "Status": {"select": {"name": "To Do"}},
                        "Priority": {"select": {"name": "Medium"}}
                    }
                )
            except Exception:
                continue  # Skip problematic items


# Simple backend functions
def analyze_meeting_file(file_path: str, notion_token: str) -> Dict:
    """Analyze meeting file and store in Notion database"""
    integration = MeetingEfficiencyNotion(notion_token)
    return integration.add_meeting_file_to_database(file_path)


def analyze_meeting_content(content: str, notion_token: str, title: str = "Meeting") -> Dict:
    """Analyze meeting content and store in Notion database"""
    integration = MeetingEfficiencyNotion(notion_token)
    return integration.add_meeting_to_database(content, title)


# CLI for testing
def main():
    if len(sys.argv) < 3:
        print("Usage: python meeting_efficiency_notion.py TOKEN file path/to/meeting.txt")
        print("       python meeting_efficiency_notion.py TOKEN samples")
        return
    
    token = sys.argv[1]
    command = sys.argv[2]
    
    integration = MeetingEfficiencyNotion(token)
    
    if command == "file" and len(sys.argv) > 3:
        file_path = sys.argv[3]
        result = integration.add_meeting_file_to_database(file_path)
        
        if result['success']:
            print(f"✅ Added: {result['title']}")
            print(f"   Score: {result['score']}/100 ({result['grade']})")
            print(f"   Action items: {result['action_items']}")
        else:
            print(f"❌ Error: {result['error']}")
    
    elif command == "samples":
        sample_files = [
            "sample_data/excellent_meeting.txt",
            "sample_data/average_meeting.txt", 
            "sample_data/poor_meeting.txt"
        ]
        
        for file_path in sample_files:
            if os.path.exists(file_path):
                result = integration.add_meeting_file_to_database(file_path)
                if result['success']:
                    print(f"✅ {result['title']}: {result['score']}/100 ({result['grade']})")
                else:
                    print(f"❌ {result['error']}")


if __name__ == "__main__":
    main()