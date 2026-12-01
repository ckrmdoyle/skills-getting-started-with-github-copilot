import pytest
import copy
from fastapi.testclient import TestClient
from src import app as app_module


@pytest.fixture
def client():
    """Create a fresh TestClient with isolated activities data for each test."""
    # Save original activities dictionary
    original_activities = copy.deepcopy(app_module.activities)
    
    # Create test client
    test_client = TestClient(app_module.app)
    
    # Yield the client for the test
    yield test_client
    
    # Restore original activities after test completes
    app_module.activities.clear()
    app_module.activities.update(copy.deepcopy(original_activities))


class TestGetActivities:
    """Tests for GET /activities endpoint."""

    def test_get_activities_returns_all_activities(self, client):
        # ARRANGE
        # (app initialized with default activities)

        # ACT
        response = client.get("/activities")

        # ASSERT
        assert response.status_code == 200
        activities = response.json()
        assert isinstance(activities, dict)
        assert "Chess Club" in activities
        assert "Programming Class" in activities
        assert "Gym Class" in activities
        assert "Basketball Team" in activities
        assert "Tennis Club" in activities

    def test_get_activities_returns_correct_structure(self, client):
        # ARRANGE
        # (app initialized)

        # ACT
        response = client.get("/activities")
        activities = response.json()

        # ASSERT
        for activity_name, details in activities.items():
            assert "description" in details
            assert "schedule" in details
            assert "max_participants" in details
            assert "participants" in details
            assert isinstance(details["participants"], list)

    def test_get_activities_includes_participants(self, client):
        # ARRANGE
        # (Chess Club has participants in default data)

        # ACT
        response = client.get("/activities")
        activities = response.json()

        # ASSERT
        chess_club = activities["Chess Club"]
        assert len(chess_club["participants"]) > 0
        assert "michael@mergington.edu" in chess_club["participants"]


class TestRootRedirect:
    """Tests for GET / endpoint."""

    def test_root_redirects_to_static_index(self, client):
        # ARRANGE
        # (app initialized)

        # ACT
        response = client.get("/", follow_redirects=False)

        # ASSERT
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"

    def test_root_with_follow_redirects(self, client):
        # ARRANGE
        # (app initialized)

        # ACT
        response = client.get("/", follow_redirects=True)

        # ASSERT
        assert response.status_code == 200


class TestSignupEndpoint:
    """Tests for POST /activities/{activity_name}/signup endpoint."""

    def test_signup_valid_participant(self, client):
        # ARRANGE
        activity_name = "Chess Club"
        email = "newstudent@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 200
        result = response.json()
        assert "message" in result
        assert email in result["message"]
        assert activity_name in result["message"]

    def test_signup_participant_added_to_activity(self, client):
        # ARRANGE
        activity_name = "Drama Club"
        email = "newstudent@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 200
        
        # Verify participant was added
        activities_response = client.get("/activities")
        activities = activities_response.json()
        assert email in activities[activity_name]["participants"]

    def test_signup_duplicate_participant_fails(self, client):
        # ARRANGE
        activity_name = "Chess Club"
        email = "michael@mergington.edu"  # Already signed up

        # ACT
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 400
        result = response.json()
        assert "Already signed up" in result["detail"]

    def test_signup_invalid_activity_fails(self, client):
        # ARRANGE
        activity_name = "NonexistentClub"
        email = "newstudent@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 404
        result = response.json()
        assert "Activity not found" in result["detail"]

    def test_signup_at_capacity_fails(self, client):
        # ARRANGE
        # Tennis Club has max 10, currently has 2 (jordan, casey)
        activity_name = "Tennis Club"
        # Fill up the activity
        for i in range(8):
            email = f"student{i}@mergington.edu"
            client.post(
                f"/activities/{activity_name}/signup",
                params={"email": email}
            )

        # Try to exceed capacity
        overflow_email = "overflow@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": overflow_email}
        )

        # ASSERT
        assert response.status_code == 400
        result = response.json()
        assert "full capacity" in result["detail"]

    def test_signup_multiple_activities(self, client):
        # ARRANGE
        email = "versatile@mergington.edu"
        activity1 = "Chess Club"
        activity2 = "Programming Class"

        # ACT
        response1 = client.post(
            f"/activities/{activity1}/signup",
            params={"email": email}
        )
        response2 = client.post(
            f"/activities/{activity2}/signup",
            params={"email": email}
        )

        # ASSERT
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        activities = client.get("/activities").json()
        assert email in activities[activity1]["participants"]
        assert email in activities[activity2]["participants"]


class TestUnregisterEndpoint:
    """Tests for POST /activities/{activity_name}/unregister endpoint."""

    def test_unregister_valid_participant(self, client):
        # ARRANGE
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 200
        result = response.json()
        assert "message" in result
        assert email in result["message"]

    def test_unregister_removes_participant(self, client):
        # ARRANGE
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 200
        
        # Verify participant was removed
        activities = client.get("/activities").json()
        assert email not in activities[activity_name]["participants"]

    def test_unregister_nonexistent_participant_fails(self, client):
        # ARRANGE
        activity_name = "Chess Club"
        email = "doesnotexist@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 400
        result = response.json()
        assert "Participant not found" in result["detail"]

    def test_unregister_invalid_activity_fails(self, client):
        # ARRANGE
        activity_name = "NonexistentClub"
        email = "anyemail@mergington.edu"

        # ACT
        response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # ASSERT
        assert response.status_code == 404
        result = response.json()
        assert "Activity not found" in result["detail"]

    def test_unregister_then_signup_again(self, client):
        # ARRANGE
        activity_name = "Drama Club"
        email = "maya@mergington.edu"

        # First signup
        client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ACT - Unregister
        unregister_response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # ACT - Sign up again
        signup_response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # ASSERT
        assert unregister_response.status_code == 200
        assert signup_response.status_code == 200
        
        activities = client.get("/activities").json()
        assert email in activities[activity_name]["participants"]


class TestIntegration:
    """Integration tests for complete workflows."""

    def test_complete_signup_and_unregister_workflow(self, client):
        # ARRANGE
        activity_name = "Debate Team"
        email = "debater@mergington.edu"

        # ACT - Initial signup
        signup_response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        activities_after_signup = client.get("/activities").json()

        # ACT - Unregister
        unregister_response = client.post(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )
        activities_after_unregister = client.get("/activities").json()

        # ASSERT
        assert signup_response.status_code == 200
        assert email in activities_after_signup[activity_name]["participants"]
        
        assert unregister_response.status_code == 200
        assert email not in activities_after_unregister[activity_name]["participants"]

    def test_participant_count_updates_correctly(self, client):
        # ARRANGE
        activity_name = "Science Club"
        initial_activities = client.get("/activities").json()
        initial_count = len(initial_activities[activity_name]["participants"])

        email1 = "scientist1@mergington.edu"
        email2 = "scientist2@mergington.edu"

        # ACT - Add participants
        client.post(f"/activities/{activity_name}/signup", params={"email": email1})
        after_first = client.get("/activities").json()
        count_after_first = len(after_first[activity_name]["participants"])

        client.post(f"/activities/{activity_name}/signup", params={"email": email2})
        after_second = client.get("/activities").json()
        count_after_second = len(after_second[activity_name]["participants"])

        # ASSERT
        assert count_after_first == initial_count + 1
        assert count_after_second == initial_count + 2
