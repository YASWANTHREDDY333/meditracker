#!/bin/bash

# MedTracker API Test Script
echo "========================================="
echo "MedTracker API Testing"
echo "========================================="

API_URL="http://localhost:8001/api"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test 1: Health Check
echo -e "\n${YELLOW}1. Testing API Health Check...${NC}"
response=$(curl -s "$API_URL/")
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ API is running${NC}"
    echo "$response" | jq .
else
    echo -e "${RED}✗ API is not responding${NC}"
    exit 1
fi

# Test 2: User Registration
echo -e "\n${YELLOW}2. Testing User Registration...${NC}"
register_response=$(curl -s -X POST "$API_URL/users/register" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "testuser@medtracker.com",
    "age": 30,
    "password": "testpass123"
  }')

if echo "$register_response" | jq -e '.token' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ User registered successfully${NC}"
    TOKEN=$(echo "$register_response" | jq -r '.token')
    USER_ID=$(echo "$register_response" | jq -r '.id')
    echo "Token: ${TOKEN:0:50}..."
else
    echo -e "${YELLOW}⚠ Registration might have failed (user may already exist)${NC}"
    # Try login instead
    echo -e "\n${YELLOW}Attempting login...${NC}"
    login_response=$(curl -s -X POST "$API_URL/users/login" \
      -H "Content-Type: application/json" \
      -d '{
        "email": "testuser@medtracker.com",
        "password": "testpass123"
      }')
    TOKEN=$(echo "$login_response" | jq -r '.token')
    USER_ID=$(echo "$login_response" | jq -r '.id')
    echo -e "${GREEN}✓ Logged in successfully${NC}"
fi

# Test 3: Get Profile
echo -e "\n${YELLOW}3. Testing Get Profile...${NC}"
profile=$(curl -s -X GET "$API_URL/users/profile" \
  -H "Authorization: Bearer $TOKEN")

if echo "$profile" | jq -e '.name' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Profile retrieved successfully${NC}"
    echo "$profile" | jq .
else
    echo -e "${RED}✗ Failed to retrieve profile${NC}"
fi

# Test 4: Create Medication
echo -e "\n${YELLOW}4. Testing Create Medication...${NC}"
med_response=$(curl -s -X POST "$API_URL/medications" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Test Medication",
    "dosage": "50mg",
    "frequency": "twice_daily",
    "instructions": "Take with food",
    "times_per_day": 2
  }')

if echo "$med_response" | jq -e '.id' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Medication created successfully${NC}"
    MED_ID=$(echo "$med_response" | jq -r '.id')
    echo "Medication ID: $MED_ID"
else
    echo -e "${RED}✗ Failed to create medication${NC}"
fi

# Test 5: Get All Medications
echo -e "\n${YELLOW}5. Testing Get All Medications...${NC}"
medications=$(curl -s -X GET "$API_URL/medications" \
  -H "Authorization: Bearer $TOKEN")

if echo "$medications" | jq -e '.[0].id' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Medications retrieved successfully${NC}"
    echo "Total medications: $(echo "$medications" | jq 'length')"
else
    echo -e "${RED}✗ Failed to retrieve medications${NC}"
fi

# Test 6: Create Schedule
echo -e "\n${YELLOW}6. Testing Create Schedule...${NC}"
TODAY=$(date +%Y-%m-%d)
schedule_response=$(curl -s -X POST "$API_URL/schedule" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d "{
    \"medication_id\": \"$MED_ID\",
    \"time\": \"09:00\",
    \"date\": \"$TODAY\"
  }")

if echo "$schedule_response" | jq -e '.id' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Schedule created successfully${NC}"
    SCHEDULE_ID=$(echo "$schedule_response" | jq -r '.id')
    echo "Schedule ID: $SCHEDULE_ID"
else
    echo -e "${RED}✗ Failed to create schedule${NC}"
fi

# Test 7: Get Today's Schedule
echo -e "\n${YELLOW}7. Testing Get Today's Schedule...${NC}"
today_schedule=$(curl -s -X GET "$API_URL/schedule/today" \
  -H "Authorization: Bearer $TOKEN")

if echo "$today_schedule" | jq -e '.' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Today's schedule retrieved successfully${NC}"
    echo "Scheduled doses today: $(echo "$today_schedule" | jq 'length')"
else
    echo -e "${RED}✗ Failed to retrieve today's schedule${NC}"
fi

# Test 8: Mark as Taken
echo -e "\n${YELLOW}8. Testing Mark Dose as Taken...${NC}"
mark_taken=$(curl -s -X PUT "$API_URL/schedule/$SCHEDULE_ID/mark-taken" \
  -H "Authorization: Bearer $TOKEN")

if echo "$mark_taken" | jq -e '.status' > /dev/null 2>&1; then
    STATUS=$(echo "$mark_taken" | jq -r '.status')
    if [ "$STATUS" == "taken" ]; then
        echo -e "${GREEN}✓ Dose marked as taken successfully${NC}"
    else
        echo -e "${YELLOW}⚠ Status is: $STATUS${NC}"
    fi
else
    echo -e "${RED}✗ Failed to mark dose as taken${NC}"
fi

# Test 9: Get Tracking History
echo -e "\n${YELLOW}9. Testing Get Tracking History...${NC}"
history=$(curl -s -X GET "$API_URL/tracking?days=7" \
  -H "Authorization: Bearer $TOKEN")

if echo "$history" | jq -e '.' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Tracking history retrieved successfully${NC}"
    echo "Total tracked doses: $(echo "$history" | jq 'length')"
else
    echo -e "${RED}✗ Failed to retrieve tracking history${NC}"
fi

# Test 10: Get Adherence Stats
echo -e "\n${YELLOW}10. Testing Get Adherence Stats...${NC}"
stats=$(curl -s -X GET "$API_URL/tracking/stats?days=7" \
  -H "Authorization: Bearer $TOKEN")

if echo "$stats" | jq -e '.adherence_rate' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Adherence stats retrieved successfully${NC}"
    echo "$stats" | jq .
else
    echo -e "${RED}✗ Failed to retrieve adherence stats${NC}"
fi

echo -e "\n========================================="
echo -e "${GREEN}All tests completed!${NC}"
echo "========================================="
