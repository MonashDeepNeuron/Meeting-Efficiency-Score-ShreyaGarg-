"""
Meeting Efficiency Score Demo

This script demonstrates the complete functionality of the Meeting Efficiency Score system.
Run this to see all features in action.
"""

from main import MeetingEfficiencyApp


def main():
    """Shows how the meeting scorer works with different examples"""
    
    print("Meeting Efficiency Score System Demo")
    print("=" * 50)
    print()
    
    app = MeetingEfficiencyApp()
    
    print("Demo 1: Scoring a meeting from text")
    print("-" * 35)
    
    sample_meeting = """
    MDN Research Project Meeting - August 22, 2025
    
    Attendees: Ted Lo, Shreya Garg, Gina Yem, Jaemin
    
    Agenda:
    - Review current project status
    - Discuss issues with the frame generation
    - Plan tasks for next week
    - Check on demo preparation
    
    Discussion:
    Ted talked about the progress on the diffusion model and showed some sample outputs. 
    The team discussed some flickering issues and potential solutions.
    
    Decisions Made:
    - Decided to implement temporal smoothing in the post-processing
    - Agreed to focus on getting 5 solid demo cases ready
    - Approved the current UI design for the showcase
    
    Action Items:
    - Fix the frame flickering issue (Ted) - Due: August 25  
    - Prepare demo scenarios and test data (Shreya) - Due: August 26
    - Polish the user interface (Gina) - Due: August 27
    - Write documentation for the demo (Jaemin) - Due: August 28
    
    Next Steps:
    - Full system test on Friday
    - Practice presentation next week
    - Final demo on September 1st
    """
    
    result = app.score_meeting_text(
        meeting_text=sample_meeting,
        title="MDN Research Project Meeting",
        expected_attendees=4,
        duration_minutes=30
    )
    
    print(f"Meeting Grade: {result.letter_grade}")
    print(f"Score: {result.total_score}/100")
    
    print("\nWhat worked well:")
    criterion_scores = {}
    for criterion, score in result.criteria_scores.items():
        max_score = app.scorer.max_points[criterion]
        criterion_scores[criterion] = (score / max_score) * 100 if max_score > 0 else 0
    
    top_3 = sorted(criterion_scores.items(), key=lambda x: x[1], reverse=True)[:3]
    for criterion, percentage in top_3:
        name = criterion.replace('_', ' ').title()
        print(f"  - {name}: {percentage:.0f}%")
    
    print()
    print("Demo 2: Comparing different meeting types")
    print("-" * 40)
    
    meetings = [
        ("Excellent Meeting", "sample_data/excellent_meeting.txt", 45, 5),
        ("Average Meeting", "sample_data/average_meeting.txt", 60, 4), 
        ("Poor Meeting", "sample_data/poor_meeting.txt", 90, 3)
    ]
    
    comparison_results = []
    
    for name, filepath, duration, attendees in meetings:
        try:
            result = app.score_meeting_file(
                file_path=filepath,
                title=name,
                expected_attendees=attendees,
                duration_minutes=duration
            )
            comparison_results.append((name, result.letter_grade, result.total_score))
            print(f"{name:<20}: {result.letter_grade} grade ({result.total_score}/100)")
        except FileNotFoundError:
            print(f"{name:<20}: File not found")
    
    print()
    
    print("Demo 3: Detailed breakdown of a good meeting")
    print("-" * 45)
    
    if comparison_results:
        # Use the first successful result for detailed analysis
        best_meeting = max(comparison_results, key=lambda x: x[2])
        print(f"Analyzing: {best_meeting[0]}")
        
        try:
            result = app.score_meeting_file(
                file_path="sample_data/excellent_meeting.txt",
                title=best_meeting[0],
                expected_attendees=5,
                duration_minutes=45
            )
            
            print("How each area scored:")
            for criterion, score in result.criteria_scores.items():
                max_score = app.scorer.max_points[criterion]
                percentage = (score / max_score) * 100 if max_score > 0 else 0
                name = criterion.replace('_', ' ').title()
                
                status = "Good" if percentage >= 80 else "OK" if percentage >= 60 else "Needs work"
                print(f"  {name:<22}: {score:>2}/{max_score} ({percentage:>3.0f}%) - {status}")
            
            # Show improvement suggestions if any
            if result.areas_for_improvement:
                print("\nSuggested Improvements:")
                for improvement in result.areas_for_improvement:
                    print(f"  • {improvement}")
        
        except FileNotFoundError:
            print("Could not perform detailed analysis - example file not found")
    
    print()
    
    print("Demo 4: What the system looks for")
    print("-" * 35)
    
    criteria_info = [
        ("Clear Agenda", 10, "Whether there were organized topics to discuss"),
        ("Decisions Made", 25, "Actual decisions and approvals that happened"),  
        ("Action Items", 25, "Tasks assigned to specific people with deadlines"),
        ("Follow-up Items", 15, "Checking on progress from previous meetings"),
        ("Clear Outcomes", 15, "Next steps and summary of what was decided"),
        ("Good Attendance", 10, "How many people showed up vs expected")
    ]
    
    total_points = sum(points for _, points, _ in criteria_info)
    
    print("The system checks 6 different things:")
    for name, points, description in criteria_info:
        percentage = (points / total_points) * 100
        print(f"  - {name} ({points} pts): {description}")
    
    print(f"\nMaximum possible score: {total_points} points")
    print("Note: Meeting duration is tracked for information but doesn't affect the score")
    print("\nThis system helps you figure out if your meetings are actually getting things done.")
    print("You can use it to see what's working and what needs to be fixed.")
    print("\nTo try it: python main.py your_meeting_notes.txt --duration 45 --attendees 6")
    print()
    print("NEW: Notion Integration Available!")
    print("-" * 35)
    print("Turn your meeting scores into a Notion dashboard:")
    print("  - Automatic meeting scoring and tracking")
    print("  - Action item management with due dates")
    print("  - Visual analytics and improvement insights")
    print()
    print("Get started:")
    print("  cd 'Notion Integration'")
    print("  pip install -r requirements.txt")
    print("  python notion_integration.py --api-token YOUR_TOKEN --setup --parent-page-id YOUR_PAGE_ID")
    print()
    print("Documentation: See 'Notion Integration/README.md'")


if __name__ == "__main__":
    main()