"""
Quick test of the meeting efficiency scorer

This shows how to use the system to score different types of meetings
and get feedback on what's working and what needs improvement.
"""

from main import MeetingEfficiencyApp

def test_all_examples():
    """Tests all three example meetings and shows the results"""
    
    app = MeetingEfficiencyApp()
    
    print("Meeting Efficiency Scorer Test Results")
    print("=" * 45)
    
    # Test data: (filename, expected attendees, duration, description)
    test_cases = [
        ("sample_data/excellent_meeting.txt", 4, 25, "Well-organized MDN project meeting"),
        ("sample_data/average_meeting.txt", 3, 60, "OK planning meeting with some issues"),
        ("sample_data/poor_meeting.txt", 3, 90, "Disorganized check-in that went nowhere")
    ]
    
    for filename, attendees, duration, description in test_cases:
        print(f"\nTesting: {description}")
        print("-" * len(f"Testing: {description}"))
        
        try:
            result = app.score_meeting_file(
                file_path=filename,
                expected_attendees=attendees,
                duration_minutes=duration
            )
            
            print(f"Grade: {result.letter_grade}")
            print(f"Score: {result.total_score}/100")
            
            # Show the biggest problem areas
            weak_areas = []
            for criterion, score in result.criteria_scores.items():
                max_score = app.scorer.max_points[criterion]
                percentage = (score / max_score) * 100 if max_score > 0 else 0
                if percentage < 50:
                    name = criterion.replace('_', ' ').title()
                    weak_areas.append(f"{name} ({percentage:.0f}%)")
            
            if weak_areas:
                print(f"Needs work: {', '.join(weak_areas)}")
            else:
                print("All areas look good!")
                
        except FileNotFoundError:
            print(f"Could not find file: {filename}")
        except Exception as e:
            print(f"Error: {e}")

    print("\n" + "=" * 45)
    print("All tests completed!")
    print("Try scoring your own meeting notes with:")
    print("python main.py your_notes.txt --duration 45 --attendees 5")

if __name__ == "__main__":
    test_all_examples()