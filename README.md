# MedTracker - Medication Reminder and Tracking System

A comprehensive medication tracking web application built with FastAPI, React, and MongoDB.

## 🚀 Features

### User Management
- User registration and authentication
- JWT-based secure authentication
- Profile management
- Password hashing with bcrypt

### Medication Management
- Add, edit, and delete medications
- Track medication details:
  - Name and dosage
  - Frequency (daily, twice daily, three times daily, weekly, as needed)
  - Instructions
  - Times per day

### Schedule Management
- View today's medication schedule
- View upcoming doses (7, 14, or 30 days)
- Mark doses as taken
- Track pending and completed doses

### Adherence Tracking
- View medication history
- Track adherence statistics
- Calculate adherence rates
- View missed doses

### Modern UI
- Responsive design with Tailwind CSS
- Clean, intuitive interface
- Mobile-friendly navigation
- Real-time updates

## 📁 Project Structure

```
/app/
├── backend/
│   ├── server.py          # FastAPI application with all endpoints
│   ├── requirements.txt   # Python dependencies
│   └── .env              # Environment configuration
│
└── frontend/
    ├── src/
    │   ├── api/          # API integration layer
    │   │   ├── axios.js
    │   │   ├── auth.js
    │   │   ├── medications.js
    │   │   ├── schedule.js
    │   │   └── tracking.js
    │   │
    │   ├── pages/        # Application pages
    │   │   ├── LoginPage.js
    │   │   ├── RegisterPage.js
    │   │   ├── Dashboard.js
    │   │   ├── MedicationsPage.js
    │   │   ├── SchedulePage.js
    │   │   ├── HistoryPage.js
    │   │   └── ProfilePage.js
    │   │
    │   ├── components/   # Reusable components
    │   │   ├── Layout.js
    │   │   └── ui/       # UI component library
    │   │
    │   └── App.js        # Main application component
    │
    ├── package.json      # Node.js dependencies
    └── .env             # Frontend environment variables
```

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern Python web framework
- **MongoDB** - NoSQL database
- **Motor** - Async MongoDB driver
- **JWT** - Secure authentication
- **Bcrypt** - Password hashing
- **Pydantic** - Data validation

### Frontend
- **React 19** - UI library
- **React Router** - Navigation
- **Tailwind CSS** - Styling
- **Radix UI** - Component primitives
- **Axios** - HTTP client
- **Sonner** - Toast notifications
- **Lucide React** - Icons

## 🔧 Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+
- MongoDB

### Backend Setup

1. Navigate to backend directory:
```bash
cd /app/backend
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`:
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="medtracker_db"
CORS_ORIGINS="*"
SECRET_KEY="your-secret-key-change-in-production"
```

4. Start the backend server:
```bash
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd /app/frontend
```

2. Install dependencies:
```bash
yarn install
```

3. Configure environment variables in `.env`:
```
REACT_APP_BACKEND_URL=http://localhost:8001
```

4. Start the development server:
```bash
yarn start
```

The application will be available at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8001
- API Documentation: http://localhost:8001/docs

## 📡 API Endpoints

### Authentication
- `POST /api/users/register` - Register new user
- `POST /api/users/login` - Login user
- `GET /api/users/profile` - Get user profile
- `PUT /api/users/profile` - Update user profile

### Medications
- `POST /api/medications` - Create medication
- `GET /api/medications` - Get all medications
- `GET /api/medications/{id}` - Get specific medication
- `PUT /api/medications/{id}` - Update medication
- `DELETE /api/medications/{id}` - Delete medication

### Schedule
- `POST /api/schedule` - Create schedule entry
- `GET /api/schedule/today` - Get today's schedule
- `GET /api/schedule/upcoming?days=7` - Get upcoming schedule
- `PUT /api/schedule/{id}/mark-taken` - Mark dose as taken

### Tracking
- `POST /api/tracking` - Manually log medication
- `GET /api/tracking?days=30` - Get tracking history
- `GET /api/tracking/stats?days=30` - Get adherence statistics

## 🔐 Authentication

The application uses JWT (JSON Web Tokens) for authentication:

1. Users register or login to receive a JWT token
2. Token is stored in localStorage
3. Token is included in Authorization header for API requests:
   ```
   Authorization: Bearer <token>
   ```
4. Token expires after 7 days

## 💾 Database Schema

### Users Collection
```javascript
{
  id: String (UUID),
  name: String,
  email: String,
  age: Number (optional),
  password: String (hashed),
  created_at: DateTime
}
```

### Medications Collection
```javascript
{
  id: String (UUID),
  user_id: String,
  name: String,
  dosage: String,
  frequency: Enum (daily, twice_daily, three_times_daily, weekly, as_needed),
  instructions: String (optional),
  times_per_day: Number,
  created_at: DateTime
}
```

### Schedules Collection
```javascript
{
  id: String (UUID),
  medication_id: String,
  time: String (HH:MM),
  date: String (YYYY-MM-DD),
  status: Enum (pending, taken, missed),
  created_at: DateTime
}
```

### Tracking Collection
```javascript
{
  id: String (UUID),
  medication_id: String,
  user_id: String,
  taken_at: DateTime,
  schedule_id: String (optional),
}
```

## 🎨 UI Components

The application uses a comprehensive set of UI components from Radix UI:
- Buttons, Inputs, Labels
- Cards, Dialogs, Modals
- Select dropdowns, Textareas
- Alert dialogs, Toasts
- Navigation components

## 🚦 Running with Supervisor

The application is configured to run with supervisor:

```bash
# Restart all services
sudo supervisorctl restart all

# Check status
sudo supervisorctl status

# View logs
tail -f /var/log/supervisor/backend.*.log
tail -f /var/log/supervisor/frontend.*.log
```

## 🧪 Testing the API

Use the included test script or curl commands:

```bash
# Register a user
curl -X POST http://localhost:8001/api/users/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "password": "securepass123"
  }'

# Login
curl -X POST http://localhost:8001/api/users/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "password": "securepass123"
  }'

# Add a medication (use token from login)
curl -X POST http://localhost:8001/api/medications \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Aspirin",
    "dosage": "100mg",
    "frequency": "daily",
    "times_per_day": 2
  }'
```

## 📝 Development Notes

### Backend
- All API endpoints are prefixed with `/api`
- CORS is enabled for frontend access
- Passwords are hashed using bcrypt
- MongoDB ObjectIDs are avoided; UUIDs are used instead
- All timestamps use ISO format for JSON serialization

### Frontend
- Protected routes require authentication
- API client automatically adds auth token to requests
- Responsive design works on mobile, tablet, and desktop
- All forms include validation and error handling
- Loading states provide user feedback

## 🔒 Security Considerations

**⚠️ IMPORTANT: For Production Use**

1. **Change the SECRET_KEY** in `.env` to a secure random string
2. **Use HTTPS** for all API communications
3. **Implement rate limiting** on authentication endpoints
4. **Set proper CORS_ORIGINS** instead of "*"
5. **Use environment-specific configurations**
6. **Enable database authentication**
7. **Implement proper error handling and logging**
8. **Add input sanitization** for user inputs
9. **Set up proper password policies** (minimum length, complexity)
10. **Implement token refresh** mechanism

## 📄 License

This project is provided as-is for educational and development purposes.

## 🤝 Support

For issues or questions, please refer to the application documentation or contact support.

---

**Built with ❤️ using FastAPI, React, and MongoDB**
