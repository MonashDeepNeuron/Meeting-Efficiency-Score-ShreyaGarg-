"""
Simple Notion API Client for Meeting Efficiency Score System
"""

import os
import sys
from typing import Dict, List
from datetime import datetime

try:
    from notion_client import Client
except ImportError:
    print("Required package not installed. Run: pip install notion-client")
    raise

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from src.meeting_efficiency_scorer import ScoringResult, MeetingData, ActionItem


class NotionIntegrationError(Exception):
    """Custom exception for Notion integration errors"""
    pass


class NotionMeetingClient:
    """Simple client for integrating Meeting Efficiency Score system with Notion"""
    
    def __init__(self, api_token: str):
        """Initialize Notion client with API token"""
        if not api_token:
            raise NotionIntegrationError("Notion API token is required")
        
        self.client = Client(auth=api_token)
        self.meetings_db_id = "2969623f-dc53-81ac-afad-f300eed2bd21"  # From latest setup
        self.action_items_db_id = "2969623f-dc53-819e-bbf1-cd1fc774fb8f"  # From latest setup
    
    def setup_workspace(self, parent_page_id: str) -> Dict[str, str]:
        """Set up the Notion workspace for meeting tracking"""
        try:
            # Create main dashboard page
            dashboard_page = self.client.pages.create(
                parent={"type": "page_id", "page_id": parent_page_id},
                properties={
                    "title": {
                        "title": [{"text": {"content": "Meeting Efficiency Dashboard"}}]
                    }
                }
            )
            
            # Create meetings database
            meetings_db = self.client.databases.create(
                parent={"type": "page_id", "page_id": dashboard_page['id']},
                title=[{"type": "text", "text": {"content": "Meetings"}}],
                properties={
                    "Name": {"title": {}},
                    "Date": {"date": {}},
                    "Score": {"number": {"format": "number"}},
                    "Grade": {
                        "select": {
                            "options": [
                                {"name": "A", "color": "green"},
                                {"name": "B", "color": "yellow"},
                                {"name": "C", "color": "orange"},
                                {"name": "D", "color": "red"},
                                {"name": "F", "color": "gray"}
                            ]
                        }
                    },
                    "Duration": {"number": {"format": "number"}},
                    "Attendees": {"multi_select": {}}
                }
            )
            
            # Create action items database
            action_items_db = self.client.databases.create(
                parent={"type": "page_id", "page_id": dashboard_page['id']},
                title=[{"type": "text", "text": {"content": "Action Items"}}],
                properties={
                    "Task": {"title": {}},
                    "Owner": {"select": {}},
                    "Status": {
                        "select": {
                            "options": [
                                {"name": "To Do", "color": "gray"},
                                {"name": "In Progress", "color": "yellow"},
                                {"name": "Done", "color": "green"}
                            ]
                        }
                    },
                    "Due Date": {"date": {}},
                    "Priority": {
                        "select": {
                            "options": [
                                {"name": "High", "color": "red"},
                                {"name": "Medium", "color": "yellow"},
                                {"name": "Low", "color": "gray"}
                            ]
                        }
                    }
                }
            )
            
            # Store database IDs
            self.meetings_db_id = meetings_db['id']
            self.action_items_db_id = action_items_db['id']
            
            return {
                'dashboard_page_id': dashboard_page['id'],
                'meetings_database_id': self.meetings_db_id,
                'action_items_database_id': self.action_items_db_id
            }
            
        except Exception as e:
            raise NotionIntegrationError(f"Failed to set up workspace: {str(e)}")
    
    def add_meeting_score(self, meeting_data: MeetingData, scoring_result: ScoringResult) -> str:
        """Add a meeting and its scores to the Notion database"""
        if not self.meetings_db_id:
            raise NotionIntegrationError("Meetings database not set up. Call setup_workspace() first.")
        
        # Create the meeting page
        meeting_page = self.client.pages.create(
            parent={"database_id": self.meetings_db_id},
            properties={
                "Name": {"title": [{"text": {"content": meeting_data.title}}]},
                "Date": {
                    "date": {
                        "start": meeting_data.date.isoformat() if meeting_data.date else datetime.now().isoformat()
                    }
                },
                "Score": {"number": scoring_result.total_score},
                "Grade": {"select": {"name": scoring_result.letter_grade}},
                "Duration": {"number": meeting_data.duration_minutes} if meeting_data.duration_minutes else None,
                "Attendees": {"multi_select": [{"name": name} for name in meeting_data.attendees]}
            }
        )
        
        # Add action items
        self._add_action_items(meeting_data.action_items)
        
        return meeting_page['id']
    
    def _add_action_items(self, action_items: List[ActionItem]):
        """Add action items to the action items database"""
        if not self.action_items_db_id or not action_items:
            return
        
        for item in action_items:
            # Skip empty or invalid tasks
            if not item.task or item.task.strip() in ["", "Action Items:", "Due:", "Due: next"]:
                continue
                
            # Clean up the task text
            task_text = item.task.strip()
            if len(task_text) > 200:  # Limit task length
                task_text = task_text[:200] + "..."
            
            try:
                properties = {
                    "Task": {"title": [{"text": {"content": task_text}}]},
                    "Status": {"select": {"name": "To Do"}},
                    "Priority": {"select": {"name": "Medium"}}
                }
                
                # Add owner if available
                if item.owner and item.owner.strip():
                    properties["Owner"] = {"select": {"name": item.owner.strip()}}
                
                # Add due date if valid
                if item.deadline and self._is_valid_date(item.deadline):
                    properties["Due Date"] = {"date": {"start": item.deadline}}
                
                self.client.pages.create(
                    parent={"database_id": self.action_items_db_id},
                    properties=properties
                )
            except Exception as e:
                print(f"Warning: Failed to add action item '{item.task}': {str(e)}")
    
    def _is_valid_date(self, date_str: str) -> bool:
        """Check if a date string is valid for Notion"""
        try:
            datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return True
        except Exception:
            return False
    
    def get_meeting_analytics(self) -> Dict:
        """Get analytics from meeting data"""
        if not self.meetings_db_id:
            return {"error": "Meetings database not set up"}
        
        try:
            response = self.client.databases.query(
                database_id=self.meetings_db_id,
                sorts=[{"property": "Date", "direction": "descending"}],
                page_size=50
            )
            
            meetings = response.get('results', [])
            if not meetings:
                return {"total_meetings": 0, "message": "No meetings found"}
            
            total_meetings = len(meetings)
            total_score = sum(
                meeting['properties']['Score']['number'] or 0 
                for meeting in meetings
            )
            avg_score = total_score / total_meetings if total_meetings > 0 else 0
            
            grade_counts = {}
            for meeting in meetings:
                grade = meeting['properties']['Grade']['select']
                if grade:
                    grade_name = grade['name']
                    grade_counts[grade_name] = grade_counts.get(grade_name, 0) + 1
            
            return {
                "total_meetings": total_meetings,
                "average_score": round(avg_score, 1),
                "grade_distribution": grade_counts
            }
            
        except Exception as e:
            return {"error": f"Failed to get analytics: {str(e)}"}


if __name__ == "__main__":
    print("Notion Meeting Integration Client")
    print("Use this module to integrate Meeting Efficiency Score with Notion.")