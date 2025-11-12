"""
Test script to demonstrate the Meeting Efficiency Scoring system

This script shows how to use the meeting efficiency scorer with different
types of meetings and displays the results.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import MeetingEfficiencyApp


def test_sample_meetings():
    """Test the scoring system with sample meetings"""
    
    app = MeetingEfficiencyApp()
    
    # Test files
    test_files = [
        {
            'file': '../sample_data/excellent_meeting.txt',
            'title': 'Excellent Team Meeting',
            'attendees': 5,
            'duration': 45,
            'expected_grade': 'A'
        },
        {
            'file': '../sample_data/average_meeting.txt',
            'title': 'Average Project Planning Meeting',
            'attendees': 3,
            'duration': 60,
            'expected_grade': 'C'
        },
        {
            'file': '../sample_data/poor_meeting.txt',
            'title': 'Poor Team Meeting',
            'attendees': 3,
            'duration': 90,
            'expected_grade': 'F'
        }
    ]
    
    print("=" * 80)
    print("MEETING EFFICIENCY SCORING SYSTEM - TEST RESULTS")
    print("=" * 80)
    print()
    
    for i, test_case in enumerate(test_files, 1):
        print(f"TEST {i}: {test_case['title']}")
        print("-" * 50)
        
        try:
            # Score the meeting
            result = app.score_meeting_file(
                file_path=test_case['file'],
                title=test_case['title'],
                expected_attendees=test_case['attendees'],
                duration_minutes=test_case['duration']
            )
            
            # Quick summary
            total_points = sum(app.scorer.max_points.values())
            percentage = (result.total_score / total_points) * 100
            
            print(f"Grade: {result.letter_grade} (Expected: {test_case['expected_grade']})")
            print(f"Score: {result.total_score}/{total_points} ({percentage:.1f}%)")
            print(f"Duration: {test_case['duration']} minutes")
            print(f"Attendees: {test_case['attendees']}")
            
            # Show top strengths and weaknesses
            criterion_percentages = {}
            for criterion, score in result.criteria_scores.items():
                max_score = app.scorer.max_points[criterion]
                criterion_percentages[criterion] = (score / max_score) * 100 if max_score > 0 else 0
            
            # Top 2 strengths
            strengths = sorted(criterion_percentages.items(), key=lambda x: x[1], reverse=True)[:2]
            print("Top Strengths:")
            for criterion, percentage in strengths:
                name = criterion.replace('_', ' ').title()
                print(f"  • {name}: {percentage:.0f}%")
            
            # Top 2 weaknesses  
            weaknesses = [item for item in sorted(criterion_percentages.items(), key=lambda x: x[1]) if item[1] < 60][:2]
            if weaknesses:
                print("Areas for Improvement:")
                for criterion, percentage in weaknesses:
                    name = criterion.replace('_', ' ').title()
                    print(f"  • {name}: {percentage:.0f}%")
            
            print()
            
        except FileNotFoundError:
            print(f"Error: Could not find test file {test_case['file']}")
            print("Make sure you're running this from the examples directory")
            print()
        except Exception as e:
            print(f"Error processing {test_case['title']}: {e}")
            print()
    
    # Show detailed report for one example
    print("DETAILED REPORT EXAMPLE (Excellent Meeting):")
    print("=" * 80)
    
    try:
        result = app.score_meeting_file(
            file_path='../sample_data/excellent_meeting.txt',
            title='MDN Project Team Meeting',
            expected_attendees=5,
            duration_minutes=45
        )
        
        detailed_report = app.generate_report(result, detailed=True)
        print(detailed_report)
        
    except FileNotFoundError:
        print("Could not generate detailed report - file not found")
    except Exception as e:
        print(f"Error generating detailed report: {e}")


def test_api_usage():
    """Demonstrate API usage with inline meeting content"""
    
    print("\n" + "=" * 80)
    print("API USAGE EXAMPLE")
    print("=" * 80)
    
    app = MeetingEfficiencyApp()
    
    # Sample meeting content
    meeting_text = """
    Product Review Meeting - March 20, 2024
    
    Attendees: Product Manager, Lead Developer, Designer, QA Lead
    
    Agenda:
    1. Review current project progress
    2. Discuss user feedback from beta testing
    3. Plan features for next release
    
    Updates:
    - Development team completed 8 out of 10 planned features
    - Beta users provided positive feedback on new UI design  
    - QA identified 3 minor bugs that need fixing
    
    Decisions Made:
    - Decided to postpone advanced analytics feature to next quarter
    - Agreed to prioritize bug fixes over new features
    - Approved the new onboarding flow design
    
    Action Items:
    - Fix reported bugs in user profile page (Lead Developer) - Due: March 25
    - Conduct additional user testing on mobile app (Designer) - Due: March 27  
    - Update release documentation (Product Manager) - Due: March 24
    - Prepare regression testing plan (QA Lead) - Due: March 26
    
    Next Steps:
    - Schedule code review session for bug fixes
    - Plan user testing sessions for next week
    - Coordinate with marketing team on release timeline
    """
    
    # Score the meeting
    result = app.score_meeting_text(
        meeting_text=meeting_text,
        title="Product Review Meeting",
        expected_attendees=4,
        duration_minutes=60
    )
    
    print("Meeting: Product Review Meeting")
    print(f"Grade: {result.letter_grade}")
    print(f"Score: {result.total_score}/100")
    
    print("\nCriteria Breakdown:")
    for criterion, score in result.criteria_scores.items():
        max_score = app.scorer.max_points[criterion]
        name = criterion.replace('_', ' ').title()
        print(f"  {name}: {score}/{max_score}")
    
    print("\nKey Feedback:")
    for feedback in result.feedback[:3]:  # Show first 3 feedback items
        if feedback:
            print(f"  • {feedback}")


if __name__ == "__main__":
    # Run the tests
    test_sample_meetings()
    test_api_usage()
    
    print("\n" + "=" * 80)
    print("Testing complete! Try running individual examples:")
    print("python ../main.py ../sample_data/excellent_meeting.txt --duration 45 --attendees 5")
    print("python ../main.py ../sample_data/poor_meeting.txt --duration 90 --attendees 3")
    print("=" * 80)