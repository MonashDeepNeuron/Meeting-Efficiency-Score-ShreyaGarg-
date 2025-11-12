"""
Meeting Efficiency Score Application

Main application that integrates the meeting parser and scorer to provide
a complete meeting efficiency scoring system.
"""

import sys
import json
from pathlib import Path
from typing import Optional

from src.meeting_efficiency_scorer import MeetingEfficiencyScorer, ScoringResult
from src.meeting_parser import MeetingContentParser


class MeetingEfficiencyApp:
    """
    Main application class for meeting efficiency scoring
    """
    
    def __init__(self):
        self.scorer = MeetingEfficiencyScorer()
        self.parser = MeetingContentParser()
    
    def score_meeting_text(self, meeting_text: str, title: str = "Meeting",
                          expected_attendees: int = 0,
                          duration_minutes: Optional[int] = None) -> ScoringResult:
        """
        Score a meeting from raw text content
        
        Args:
            meeting_text: Raw meeting content (transcript, notes, etc.)
            title: Meeting title
            expected_attendees: Expected number of attendees
            duration_minutes: Meeting duration in minutes
            
        Returns:
            ScoringResult with complete scoring information
        """
        # Parse the meeting content
        meeting_data = self.parser.parse_meeting_content(
            content=meeting_text,
            title=title,
            expected_attendees=expected_attendees,
            duration_minutes=duration_minutes
        )
        
        # Score the meeting
        return self.scorer.score_meeting(meeting_data)
    
    def score_meeting_file(self, file_path: str, title: Optional[str] = None,
                          expected_attendees: int = 0,
                          duration_minutes: Optional[int] = None) -> ScoringResult:
        """
        Score a meeting from a text file
        
        Args:
            file_path: Path to the meeting file
            title: Meeting title (defaults to filename)
            expected_attendees: Expected number of attendees
            duration_minutes: Meeting duration in minutes
            
        Returns:
            ScoringResult with complete scoring information
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Meeting file not found: {file_path}")
        
        meeting_text = path.read_text(encoding='utf-8')
        meeting_title = title or path.stem
        
        return self.score_meeting_text(
            meeting_text=meeting_text,
            title=meeting_title,
            expected_attendees=expected_attendees,
            duration_minutes=duration_minutes
        )
    
    def generate_report(self, result: ScoringResult, detailed: bool = True) -> str:
        """
        Generate a formatted report from scoring results
        
        Args:
            result: ScoringResult object
            detailed: Whether to include detailed feedback
            
        Returns:
            Formatted report string
        """
        max_total = sum(self.scorer.max_points.values())
        percentage = (result.total_score / max_total) * 100
        
        report = []
        report.append("=" * 60)
        report.append("MEETING EFFICIENCY SCORE REPORT")
        report.append("=" * 60)
        report.append("")
        report.append(f"Overall Grade: {result.letter_grade}")
        report.append(f"Total Score: {result.total_score}/{max_total} ({percentage:.1f}%)")
        report.append("")
        
        # Grade interpretation
        grade_descriptions = {
            'A': "Excellent - This was a really productive meeting",
            'B': "Good - Effective meeting with a few things to improve", 
            'C': "Adequate - Some good stuff but needs better structure",
            'D': "Needs Work - There were some issues with how this went",
            'F': "Poor - This meeting had major problems and wasted time"
        }
        report.append(f"Grade Meaning: {grade_descriptions.get(result.letter_grade, 'Unknown')}")
        report.append("")
        
        if detailed:
            # Detailed criterion scores
            report.append("DETAILED SCORES:")
            report.append("-" * 40)
            for criterion, score in result.criteria_scores.items():
                max_score = self.scorer.max_points[criterion]
                criterion_name = criterion.replace('_', ' ').title()
                percentage = (score / max_score) * 100 if max_score > 0 else 0
                status = "✓" if percentage >= 80 else "⚠" if percentage >= 60 else "✗"
                report.append(f"{status} {criterion_name:<25}: {score:>2}/{max_score:<2} ({percentage:>4.0f}%)")
            report.append("")
            
            # Feedback
            if result.feedback:
                report.append("FEEDBACK:")
                report.append("-" * 40)
                for feedback in result.feedback:
                    if feedback:  # Only show non-empty feedback
                        report.append(f"• {feedback}")
                report.append("")
            
            # Improvement areas
            if result.areas_for_improvement:
                report.append("AREAS FOR IMPROVEMENT:")
                report.append("-" * 40)
                for improvement in result.areas_for_improvement:
                    report.append(f"• {improvement}")
                report.append("")
        
        # Quick tips based on grade
        tips = self._get_grade_specific_tips(result.letter_grade)
        if tips:
            report.append("QUICK TIPS:")
            report.append("-" * 40)
            for tip in tips:
                report.append(f"• {tip}")
            report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def _get_grade_specific_tips(self, grade: str) -> list:
        """Gives helpful suggestions based on how well the meeting went"""
        tips = {
            'A': [
                "Nice work! You could share this meeting style with other teams",
                "Maybe write down what you did so you can do it again"
            ],
            'B': [
                "Pretty good! A few small changes could make this even better",
                "Try adding time limits to each agenda item"
            ],
            'C': [
                "Decent start. Focus more on making clear decisions and assigning tasks",
                "A simple meeting template might help keep things organized"
            ],
            'D': [
                "This needs some work. Start by making a clear agenda before you meet",
                "Pick someone to keep the conversation on track"
            ],
            'F': [
                "This meeting had serious problems and probably wasted everyone's time",
                "Think about whether you really need to meet or if an email would work",
                "Start with basics like an agenda and clear goals"
            ]
        }
        return tips.get(grade, [])
    
    def export_results(self, result: ScoringResult, output_path: str, format: str = 'json'):
        """
        Export results to a file
        
        Args:
            result: ScoringResult object
            output_path: Output file path
            format: Export format ('json', 'txt', 'csv')
        """
        path = Path(output_path)
        
        if format.lower() == 'json':
            data = {
                'total_score': result.total_score,
                'letter_grade': result.letter_grade,
                'criteria_scores': result.criteria_scores,
                'feedback': result.feedback,
                'areas_for_improvement': result.areas_for_improvement,
                'timestamp': str(path.stat().st_mtime) if path.exists() else None
            }
            path.write_text(json.dumps(data, indent=2), encoding='utf-8')
        
        elif format.lower() == 'txt':
            report = self.generate_report(result, detailed=True)
            path.write_text(report, encoding='utf-8')
        
        elif format.lower() == 'csv':
            import csv
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Criterion', 'Score', 'Max_Score', 'Percentage'])
                for criterion, score in result.criteria_scores.items():
                    max_score = self.scorer.max_points[criterion]
                    percentage = (score / max_score) * 100 if max_score > 0 else 0
                    writer.writerow([criterion, score, max_score, f"{percentage:.1f}%"])
        
        else:
            raise ValueError(f"Unsupported export format: {format}")


def main():
    """Command line interface for the meeting efficiency scorer"""
    if len(sys.argv) < 2:
        print("Usage: python main.py <meeting_file> [options]")
        print("Options:")
        print("  --title <title>           Meeting title")
        print("  --attendees <number>      Expected number of attendees")  
        print("  --duration <minutes>      Meeting duration in minutes")
        print("  --output <file>           Output file path")
        print("  --format <format>         Output format (json, txt, csv)")
        return
    
    # Parse command line arguments
    meeting_file = sys.argv[1]
    title = None
    expected_attendees = 0
    duration_minutes = None
    output_file = None
    output_format = 'txt'
    
    i = 2  # Start parsing from third argument (skip script name and meeting file)
    while i < len(sys.argv):
        if sys.argv[i] == '--title' and i + 1 < len(sys.argv):
            title = sys.argv[i + 1]  # Get meeting title from next argument
            i += 2  # Skip both flag (--title) and value
        elif sys.argv[i] == '--attendees' and i + 1 < len(sys.argv):
            expected_attendees = int(sys.argv[i + 1])  # Parse attendee count as integer
            i += 2  # Skip both flag (--attendees) and value
        elif sys.argv[i] == '--duration' and i + 1 < len(sys.argv):
            duration_minutes = int(sys.argv[i + 1])  # Parse duration as integer minutes
            i += 2  # Skip both flag (--duration) and value
        elif sys.argv[i] == '--output' and i + 1 < len(sys.argv):
            output_file = sys.argv[i + 1]  # Set output file path
            i += 2  # Skip both flag (--output) and value
        elif sys.argv[i] == '--format' and i + 1 < len(sys.argv):
            output_format = sys.argv[i + 1]  # Set export format (json/txt/csv)
            i += 2  # Skip both flag (--format) and value
        else:
            i += 1  # Skip unrecognized arguments
    
    # Create app and score meeting
    app = MeetingEfficiencyApp()
    
    try:
        result = app.score_meeting_file(
            file_path=meeting_file,
            title=title if title is not None else "Meeting",
            expected_attendees=expected_attendees,
            duration_minutes=duration_minutes
        )
        
        # Generate and display report
        report = app.generate_report(result, detailed=True)
        print(report)
        
        # Export if requested
        if output_file:
            app.export_results(result, output_file, output_format)
            print(f"\nResults exported to: {output_file}")
            
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()